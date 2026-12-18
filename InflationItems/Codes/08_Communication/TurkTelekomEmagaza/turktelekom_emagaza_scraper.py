"""
Türk Telekom eMağaza (emagaza.turktelekom.com.tr) device scraper.

The device shop is a Drupal Commerce site. No JSON listing path was found: ``/jsonapi`` answers but
lists no resources, and ``?_format=json`` on a product page needs a Drupal permission ("view any
unpublished content"). Category pages are server-rendered HTML, so this scraper parses them
(HTML fallback):

    GET /tr/<category>?page=N        (N is 0-based, 15 products per page)

Card markup (checked 2026-12-18 in a browser on /tr/akilli-telefon, "57" devices, links ?page=1..3):
an ``<a href="/tr/products/<brand>/<slug>?v=<variationId>">`` that holds an ``<h3>`` with the name
(e.g. "APPLE IPHONE 18 PRO MAX 512GB") and the price text, which is one of

    "166.999 TL Kredi Kartı ile Peşin"            -> cash price
    "Faturaya Ek 6.100 TL x6 Ay Taksitli"          -> added to the phone bill, monthly x months

Cash rows get ``price`` = the cash price. Bill-instalment rows get ``price`` = monthly x months, with
``payment_type`` = "faturaya_ek" and the monthly amount and month count in their own columns.

The telecom tariff scraper already writes ``Datas/08_Communication/TurkTelekom/turktelekom_*.csv``, so
this one writes to its own folder:

Output: InflationItems/Datas/08_Communication/TurkTelekomEmagaza/turktelekom_emagaza_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import os
import random
import re
import sys
import time
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from curl_cffi import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tuik08  # noqa: E402  (08_Communication/tuik08.py)

BASE_URL = "https://emagaza.turktelekom.com.tr"
REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)  # random sleep between requests
DEFAULT_MAX_PAGES = 30  # 30 x 15 = 450 products per category

# (path, label). TÜİK 08 scope only: /tr/dijital-servisler (digital service codes) is left out.
CATEGORIES = [
    ("/tr/akilli-telefon", "Akıllı Telefon"),
    ("/tr/tablet", "Tablet"),
    ("/tr/modem", "Modem"),
    ("/tr/aksesuarlar", "Aksesuarlar"),
]

# Site category -> TÜİK code. The name rule wins when it says accessory / peripheral / not-in-basket;
# "Aksesuarlar" holds watches, headphones and chargers alike, so it is classified by name only.
SITE_CODES = {
    "/tr/akilli-telefon": tuik08.MOBILE_PHONE,
    "/tr/tablet": tuik08.COMPUTER,
    "/tr/modem": tuik08.PERIPHERALS,
}
_NAME_WINS = {tuik08.ACCESSORIES, tuik08.PERIPHERALS, tuik08.NOT_IN_BASKET}

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FIELDS = tuik08.COLUMNS + [
    "category", "brand", "payment_type", "monthly_price", "months", "product_code", "url",
]

# Klasör yolu (önceki scraper'larla aynı mantık)
current_script_path = os.path.abspath(__file__)
base_project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_script_path))))
data_dir = os.path.join(base_project_dir, "Datas", "08_Communication", "TurkTelekomEmagaza")
OUTPUT_FILE = os.path.join(data_dir, f"turktelekom_emagaza_{datetime.now().strftime('%Y-%m-%d')}.csv")

log = logging.getLogger("turktelekom_emagaza")

_PRODUCT_HREF = re.compile(r"^(?:https://emagaza\.turktelekom\.com\.tr)?/tr/products/")
_AMOUNT = r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"
_CASH_RX = re.compile(_AMOUNT + r"\s*TL\s*Kredi\s*Kart", re.I)
_INSTALMENT_RX = re.compile(_AMOUNT + r"\s*TL\s*x\s*(\d+)\s*Ay", re.I)
_ANY_TL_RX = re.compile(_AMOUNT + r"\s*TL")


def fetch_page(session, path, page):
    """Returns the HTML of ``<path>?page=N`` or None after all retries fail."""
    url = BASE_URL + path
    for attempt in range(1, RETRY_COUNT + 1):
        try:
            r = session.get(url, params={"page": page} if page else None, timeout=REQUEST_TIMEOUT)
            if r.status_code == 404:
                log.warning("%s: 404, category path may have changed", path)
                return None
            r.raise_for_status()
            return r.text
        except Exception as e:  # curl_cffi errors, 5xx
            log.warning("%s page %d attempt %d/%d failed: %s", path, page, attempt, RETRY_COUNT, e)
            time.sleep(BACKOFF * attempt)
    return None


def tl(text):
    """'166.999' -> 166999.0, '5.916,58' -> 5916.58"""
    try:
        return round(float(text.replace(".", "").replace(",", ".")), 2)
    except (AttributeError, ValueError):
        return None


def card_nodes(html):
    """(href, node) for each product link; node is the largest element that holds only that product."""
    soup = BeautifulSoup(html, "lxml")
    out, seen = [], set()
    for a in soup.find_all("a", href=_PRODUCT_HREF):
        href = a["href"]
        if href in seen:
            continue
        seen.add(href)
        node = a
        while node.parent is not None and node.parent.name not in ("body", "html", "[document]"):
            hrefs = {x["href"] for x in node.parent.find_all("a", href=_PRODUCT_HREF)}
            if len(hrefs) > 1:
                break
            node = node.parent
        out.append((href, node))
    return out


def classify(name, hint, path):
    site = SITE_CODES.get(path)
    if site and tuik08.classify(name, hint) not in _NAME_WINS:
        return site
    return tuik08.classify_any(name, hint)


def to_row(href, node, label, path):
    heading = node.find(["h3", "h2", "h4"])
    name = " ".join((heading.get_text(" ") if heading else "").split())
    if not name:
        return None
    text = " ".join(node.get_text(" ").replace("\xa0", " ").split())
    payment, price, monthly, months = "", None, None, None
    m = _CASH_RX.search(text)
    if m:
        payment, price = "pesin", tl(m.group(1))
    else:
        m = _INSTALMENT_RX.search(text)
        if m:
            monthly, months = tl(m.group(1)), int(m.group(2))
            payment = "faturaya_ek" if "fatura" in text.lower() else "taksit"
            price = round(monthly * months, 2) if monthly is not None and months else None
        else:
            m = _ANY_TL_RX.search(text)
            if m:
                payment, price = "bilinmiyor", tl(m.group(1))
    parts = urlsplit(href)
    segs = [s for s in parts.path.split("/") if s]
    brand = segs[2].upper() if len(segs) > 2 else ""
    variation = (parse_qs(parts.query).get("v") or [""])[0]
    return tuik08.with_category(
        name, price, classify(name, label, path),
        category=label,
        brand=brand,
        payment_type=payment,
        monthly_price=monthly,
        months=months,
        product_code=variation or (segs[-1] if segs else ""),
        url=(BASE_URL + href) if href.startswith("/") else href,
    )


def main():
    parser = argparse.ArgumentParser(description="Türk Telekom eMağaza device scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages (15 products each) per category, 0 = all (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this path, e.g. /tr/akilli-telefon (repeatable)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    categories = [c for c in CATEGORIES if not args.category or c[0] in args.category]
    categories += [(p, p) for p in args.category if p not in {c[0] for c in CATEGORIES}]

    session = requests.Session(impersonate="chrome")
    session.headers.update(HEADERS)

    rows, seen, failed, no_price = [], set(), [], 0
    for path, label in categories:
        page = 0
        while not args.max_pages or page < args.max_pages:
            html = fetch_page(session, path, page)
            if html is None:
                failed.append(f"{path} page {page}")
                break
            cards = card_nodes(html)
            added = 0
            for href, node in cards:
                row = to_row(href, node, label, path)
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
            log.info("%s page %d: %d cards, %d new (total %d)", path, page, len(cards), added, len(rows))
            if not cards or not added:  # past the last page Drupal repeats the last page or shows none
                break
            if args.limit and len(rows) >= args.limit:
                break
            page += 1
            time.sleep(random.uniform(*PAGE_DELAY))
        if args.limit and len(rows) >= args.limit:
            log.info("--limit %d reached", args.limit)
            break
        time.sleep(random.uniform(*PAGE_DELAY))

    if failed:
        log.warning("failed requests: %s", ", ".join(failed))
    if no_price:
        log.warning("%d cards had no price and were skipped", no_price)
    if not rows:
        log.error("No products collected.")
        sys.exit(1)

    os.makedirs(data_dir, exist_ok=True)
    rows.sort(key=lambda r: (r["category"], r["product_name"]))
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    log.info("Saved %d products (%d cash, %d bill instalment) to %s", len(rows),
             sum(r["payment_type"] == "pesin" for r in rows),
             sum(r["payment_type"] == "faturaya_ek" for r in rows), OUTPUT_FILE)


if __name__ == "__main__":
    main()
