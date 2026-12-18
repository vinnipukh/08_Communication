"""
Çiçeksepeti (ciceksepeti.com) electronics scraper, TÜİK 08 (Bilgi ve iletişim).

Çiçeksepeti is a marketplace, so it lives under ``Codes/Marketplace/`` like n11 and PttAvm:
code ``InflationItems/Codes/Marketplace/Ciceksepeti/``, data ``InflationItems/Datas/Marketplace/Ciceksepeti/``.

The site is a Next.js app-router site. No JSON listing path was found that robots.txt allows: RSC
payloads (``/*_rsc=*``), ``*/GetCategoryJson*`` and ``*/Product/*`` are disallowed. Category pages
render the product cards on the server, so this scraper parses them (HTML fallback):

    GET /d/<category>?page=N        (1-based, 30 products per page)

Card markup (checked 2026-12-18 in a browser on /d/cep-telefonu, 30 cards per page, ``?page=2`` gives
other products): an ``<a href="/<slug>-kcm<id>">`` (also ``-kcs<id>``) holding the name and the price
text, e.g.

    "64.999 TL %2 63.999 TL"                       regular, discount %, price
    "43.999 TL 40.976 TL Sepette %7 İndirim"       regular, cart price
    "15.955 TL Sepet Fiyatı"                       cart price only
    "21.369 TL 21.336 TL Sepette 33 TL İndirim"    regular, cart price, discount amount (dropped)

``price`` is the last amount on the card (what the buyer pays, cart discount included),
``regular_price`` the first one, ``basket_price`` the amount right before "Sepet..." when there is one.

Output: InflationItems/Datas/Marketplace/Ciceksepeti/ciceksepeti_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import re
import sys
import time
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup
from curl_cffi import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "08_Communication"))
import tuik08  # noqa: E402  (InflationItems/Codes/08_Communication/tuik08.py)
sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "Codes")))
import blockwait  # noqa: E402  (Codes/blockwait.py: gradual wait on 403/429/challenge)

BASE_URL = "https://www.ciceksepeti.com"
REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)  # random sleep between requests
DEFAULT_MAX_PAGES = 20  # 20 x 30 = 600 products per category

OUTPUT_DIR = Path(__file__).resolve().parents[4] / "InflationItems" / "Datas" / "Marketplace" / "Ciceksepeti"

# (slug, label, TÜİK code or None = by name only). From /d/elektronik-urunler (2026-12-18), TÜİK 08 scope
# only: white goods, small kitchen / home appliances and game consoles are left out.
CATEGORIES = [
    ("cep-telefonu", "Cep Telefonu", tuik08.MOBILE_PHONE),
    ("akilli-saat", "Akıllı Saat", tuik08.OTHER_DEVICES),
    ("akilli-bileklik", "Akıllı Bileklik", tuik08.OTHER_DEVICES),
    ("dizustu-bilgisayar-laptop", "Dizüstü Bilgisayar", tuik08.COMPUTER),
    ("masaustu-desktop-bilgisayar", "Masaüstü Bilgisayar", tuik08.COMPUTER),
    ("oyuncu-bilgisayari", "Oyuncu Bilgisayarı", tuik08.COMPUTER),
    ("ipad-tablet", "Tablet", tuik08.COMPUTER),
    ("televizyon", "Televizyon", tuik08.TELEVISION),
    ("modem", "Modem", tuik08.PERIPHERALS),
    ("yazici-printer-tarayici-aksesuar", "Yazıcı / Tarayıcı", tuik08.PERIPHERALS),
    ("oyuncu-mouse", "Oyuncu Mouse", tuik08.PERIPHERALS),
    ("oyuncu-klavyesi", "Oyuncu Klavyesi", tuik08.PERIPHERALS),
    ("bluetooth-kulaklik", "Bluetooth Kulaklık", tuik08.AUDIO_VIDEO),
    ("kulaklik", "Kulaklık", tuik08.AUDIO_VIDEO),
    ("oyuncu-kulakligi", "Oyuncu Kulaklığı", tuik08.AUDIO_VIDEO),
    ("ses-sistemleri", "Ses Sistemleri", tuik08.AUDIO_VIDEO),
    ("tasinabilir-hoparlor", "Taşınabilir Hoparlör", tuik08.AUDIO_VIDEO),
    ("radyo", "Radyo", tuik08.AUDIO_VIDEO),
    ("foto-kamera", "Fotoğraf / Kamera", tuik08.AUDIO_VIDEO),
    ("mouse-pad", "Mouse Pad", None),
    ("cep-telefonu-aksesuar", "Cep Telefonu Aksesuar", None),
    ("kilif", "Kılıf", None),
    ("extra-telefon-kilif", "Telefon Kılıfı", None),
    ("powerbank-tasinabilir-sarj-aleti", "Powerbank", None),
]
_NAME_WINS = {tuik08.ACCESSORIES, tuik08.PERIPHERALS, tuik08.NOT_IN_BASKET}

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FIELDS = tuik08.COLUMNS + [
    "category", "regular_price", "basket_price", "product_code", "url",
]

log = logging.getLogger("ciceksepeti")

_PRODUCT_HREF = re.compile(r"^(?:https://www\.ciceksepeti\.com)?/[a-z0-9-]+-(kc[a-z]?\d+)(?:[?#].*)?$")
_AMOUNT = r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"
_DISCOUNT_RX = re.compile(r"\d[\d.,]*\s*TL\s*İndirim|%\s*\d+", re.I)
_TL_RX = re.compile(_AMOUNT + r"\s*TL")
_BASKET_RX = re.compile(_AMOUNT + r"\s*TL\s*Sepet", re.I)


def fetch_page(session, slug, page):
    """Returns the HTML of ``/d/<slug>?page=N`` or None after all retries fail."""
    url = f"{BASE_URL}/d/{slug}"
    attempt = 0
    while attempt < RETRY_COUNT:
        attempt += 1
        try:
            r = session.get(url, params={"page": page} if page > 1 else None, timeout=REQUEST_TIMEOUT)
            if blockwait.blocked(r):
                if blockwait.wait(f"{slug} page {page}: HTTP {r.status_code}", r.headers.get("Retry-After")):
                    attempt -= 1  # a block does not use up an error retry
                    continue
                return None
            if r.status_code == 404:
                log.warning("%s: 404, category slug may have changed", slug)
                return None
            r.raise_for_status()
            blockwait.ok()
            return r.text
        except Exception as e:  # curl_cffi errors, 5xx
            log.warning("%s page %d attempt %d/%d failed: %s", slug, page, attempt, RETRY_COUNT, e)
            time.sleep(BACKOFF * attempt)
    return None


def tl(text):
    """'64.999' -> 64999.0, '1.299,90' -> 1299.9"""
    try:
        return round(float(text.replace(".", "").replace(",", ".")), 2)
    except (AttributeError, ValueError):
        return None


def card_nodes(html):
    """(href, node) for each product link; node is the largest element that holds only that product."""
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for a in soup.find_all("a", href=_PRODUCT_HREF):
        href = a["href"].split("#")[0]
        if href in seen:
            continue
        seen.add(href)
        node = a
        while node.parent is not None and node.parent.name not in ("body", "html", "[document]"):
            hrefs = {x["href"].split("#")[0] for x in node.parent.find_all("a", href=_PRODUCT_HREF)}
            if len(hrefs) > 1:
                break
            node = node.parent
        out.append((href, node))
    return out


def card_name(node):
    heading = node.find(["h3", "h2", "h4"])
    if heading is not None and heading.get_text(strip=True):
        return " ".join(heading.get_text(" ").split())
    for a in node.find_all("a", href=_PRODUCT_HREF):
        if a.get("title"):
            return " ".join(a["title"].split())
    img = node.find("img", alt=True)
    if img is not None and len(img["alt"].strip()) >= 8:  # skip placeholder alts like "ürün"
        return " ".join(img["alt"].split())
    text = " ".join(node.get_text(" ").split())
    m = _TL_RX.search(text)
    return text[: m.start()].strip() if m else ""


def classify(name, hint, site_code):
    if site_code and tuik08.classify(name, hint) not in _NAME_WINS:
        return site_code
    return tuik08.classify_any(name, hint)


def to_row(href, node, label, site_code):
    name = card_name(node)
    if not name:
        return None
    text = " ".join(node.get_text(" ").replace("\xa0", " ").split())
    text = text.replace(name, " ", 1)  # a "... 2 TL" in the name is not a price
    basket_m = _BASKET_RX.search(text)
    amounts = [tl(m.group(1)) for m in _TL_RX.finditer(_DISCOUNT_RX.sub(" ", text))]
    amounts = [a for a in amounts if a]
    price = amounts[-1] if amounts else None
    code = _PRODUCT_HREF.match(href)
    return tuik08.with_category(
        name, price, classify(name, label, site_code),
        category=label,
        regular_price=amounts[0] if amounts else None,
        basket_price=tl(basket_m.group(1)) if basket_m else None,
        product_code=code.group(1) if code else "",
        url=(BASE_URL + href) if href.startswith("/") else href,
    )


def main():
    parser = argparse.ArgumentParser(description="Çiçeksepeti electronics scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages (30 products each) per category, 0 = all (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this slug, e.g. cep-telefonu (repeatable)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    categories = [c for c in CATEGORIES if not args.category or c[0] in args.category]
    categories += [(s, s, None) for s in args.category if s not in {c[0] for c in CATEGORIES}]

    session = requests.Session(impersonate="chrome")
    session.headers.update(HEADERS)

    rows, seen, failed, no_price = [], set(), [], 0
    for slug, label, site_code in categories:
        page = 1
        while not args.max_pages or page <= args.max_pages:
            html = fetch_page(session, slug, page)
            if html is None:
                failed.append(f"{slug} page {page}")
                break
            cards = card_nodes(html)
            added = 0
            for href, node in cards:
                row = to_row(href, node, label, site_code)
                if row is None:
                    continue
                key = row["product_code"] or row["url"]
                if key in seen:
                    continue
                if row["price"] is None:
                    no_price += 1
                    continue
                seen.add(key)
                rows.append(row)
                added += 1
            log.info("%s page %d: %d cards, %d new (total %d)", slug, page, len(cards), added, len(rows))
            if not cards or not added:  # past the last page
                break
            if args.limit and len(rows) >= args.limit:
                break
            page += 1
            blockwait.pause(*PAGE_DELAY)
        if args.limit and len(rows) >= args.limit:
            log.info("--limit %d reached", args.limit)
            break
        blockwait.pause(*PAGE_DELAY)

    if failed:
        log.warning("failed requests: %s", ", ".join(failed))
    if no_price:
        log.warning("%d cards had no price and were skipped", no_price)
    if not rows:
        log.error("No products collected.")
        sys.exit(1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output = OUTPUT_DIR / f"ciceksepeti_{date.today().isoformat()}.csv"
    rows.sort(key=lambda r: (r["category"], r["product_name"]))
    with open(output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    log.info("Saved %d products (%d with a cart price) to %s; %s", len(rows),
             sum(r["basket_price"] is not None for r in rows), output, blockwait.summary())


if __name__ == "__main__":
    main()
