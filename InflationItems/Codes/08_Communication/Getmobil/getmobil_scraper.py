"""
Getmobil (getmobil.com) scraper: refurbished (yenilenmiş) phones, watches, computers and tablets.

Getmobil is a Next.js site whose JSON lives under ``/api/``, which robots.txt disallows, so this
scraper does not call it. Category pages render the model cards on the server, so it parses them
(HTML fallback):

    GET /satin-al/<category>/?pageNumber=N        (1-based, 12 models per page)

Card markup (checked 2026-12-18 in a browser on /satin-al/cep-telefonu/: "287 model", 12 cards per
page): an ``<a href="/satin-al/cep-telefonu/<brand>/<model>/<slug>-<id>/">`` with an ``<h3>`` name
("Yenilenmiş Apple iPhone 15 Pro Max") and two prices: "70.999 TL'den" (the lowest offer for the model,
across sellers, conditions and storage sizes) and "12 x 5.916,58 TL" (instalments).

One row per model card, so ``price`` is the model's lowest offer, not one fixed configuration.
Getmobil is a marketplace (offers come from several vendors).

Output: InflationItems/Datas/08_Communication/Getmobil/getmobil_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import math
import os
import random
import re
import sys
import time
from datetime import datetime

from bs4 import BeautifulSoup
from curl_cffi import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tuik08  # noqa: E402  (08_Communication/tuik08.py)

BASE_URL = "https://getmobil.com"
REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)  # random sleep between requests
PER_PAGE = 12
DEFAULT_MAX_PAGES = 50  # 50 x 12 = 600 models per category

# (path, label). Paths from the site menu (2026-12-18).
CATEGORIES = [
    ("/satin-al/cep-telefonu/", "Cep Telefonu"),
    ("/satin-al/akilli-saat-ve-bileklik/akilli-saat/", "Akıllı Saat"),
    ("/satin-al/bilgisayar-tablet/", "Bilgisayar & Tablet"),
    ("/satin-al/aksesuar/", "Aksesuar"),
]

# Site category -> TÜİK code; the name rule wins when it says accessory / peripheral / not-in-basket.
# "Aksesuar" is classified by name only.
SITE_CODES = {
    "/satin-al/cep-telefonu/": tuik08.MOBILE_PHONE,
    "/satin-al/akilli-saat-ve-bileklik/akilli-saat/": tuik08.OTHER_DEVICES,
    "/satin-al/bilgisayar-tablet/": tuik08.COMPUTER,
}
_NAME_WINS = {tuik08.ACCESSORIES, tuik08.PERIPHERALS, tuik08.NOT_IN_BASKET}

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FIELDS = tuik08.COLUMNS + [
    "category", "brand", "condition", "monthly_price", "months", "product_code", "url",
]

# Klasör yolu (önceki scraper'larla aynı mantık)
current_script_path = os.path.abspath(__file__)
base_project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_script_path))))
data_dir = os.path.join(base_project_dir, "Datas", "08_Communication", "Getmobil")
OUTPUT_FILE = os.path.join(data_dir, f"getmobil_{datetime.now().strftime('%Y-%m-%d')}.csv")

log = logging.getLogger("getmobil")

# product links end in "-<id>/", category and brand links do not
_PRODUCT_HREF = re.compile(r"^(?:https://(?:www\.)?getmobil\.com)?/satin-al/(?:[^/?#]+/)+[^/?#]*-\d+/?$")
_AMOUNT = r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"
_FROM_RX = re.compile(_AMOUNT + r"\s*TL\s*['’`]?\s*den", re.I)
_INSTALMENT_RX = re.compile(r"(\d+)\s*[xX×]\s*" + _AMOUNT + r"\s*TL")
_ANY_TL_RX = re.compile(_AMOUNT + r"\s*TL")
_TOTAL_RX = re.compile(r"(\d[\d.]*)\s*model\b", re.I)


def fetch_page(session, path, page):
    """Returns the HTML of ``<path>?pageNumber=N`` or None after all retries fail."""
    url = BASE_URL + path
    for attempt in range(1, RETRY_COUNT + 1):
        try:
            r = session.get(url, params={"pageNumber": page} if page > 1 else None, timeout=REQUEST_TIMEOUT)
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
    """'70.999' -> 70999.0, '5.916,58' -> 5916.58"""
    try:
        return round(float(text.replace(".", "").replace(",", ".")), 2)
    except (AttributeError, ValueError):
        return None


def parse(html):
    """([(href, node), ...], total models or None); node is the largest element holding only that product."""
    soup = BeautifulSoup(html, "lxml")
    m = _TOTAL_RX.search(soup.get_text(" "))
    total = int(m.group(1).replace(".", "")) if m else None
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
    return out, total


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
    m = _FROM_RX.search(text)
    price = tl(m.group(1)) if m else None
    monthly = months = None
    im = _INSTALMENT_RX.search(text)
    if im:
        months, monthly = int(im.group(1)), tl(im.group(2))
    if price is None:  # no "TL'den": first amount that is not the instalment
        for am in _ANY_TL_RX.finditer(text):
            if im and im.start() <= am.start() < im.end():
                continue
            price = tl(am.group(1))
            break
    rel = re.sub(r"^https://(?:www\.)?getmobil\.com", "", href.split("?")[0])
    rel = rel[len(path):] if rel.startswith(path) else ""
    segs = [s for s in rel.split("/") if s]
    brand = segs[0] if len(segs) > 1 else ""  # <category>/<brand>/<model>/<slug>-<id>/
    code = re.search(r"-(\d+)/?$", href)
    low = name.lower()
    condition = "yenilenmiş" if "yenilenmiş" in low or "yenilenmis" in low else ("sıfır" if "sıfır" in low else "")
    return tuik08.with_category(
        name, price, classify(name, label, path),
        category=label,
        brand=brand.replace("-", " ").title(),
        condition=condition,
        monthly_price=monthly,
        months=months,
        product_code=code.group(1) if code else "",
        url=(BASE_URL + href) if href.startswith("/") else href,
    )


def main():
    parser = argparse.ArgumentParser(description="Getmobil scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages ({PER_PAGE} models each) per category, 0 = all (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this path, e.g. /satin-al/cep-telefonu/ (repeatable)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    categories = [c for c in CATEGORIES if not args.category or c[0] in args.category]
    categories += [(p, p) for p in args.category if p not in {c[0] for c in CATEGORIES}]

    session = requests.Session(impersonate="chrome")
    session.headers.update(HEADERS)

    rows, seen, failed, no_price = [], set(), [], 0
    for path, label in categories:
        page, pages = 1, None
        while pages is None or page <= pages:
            html = fetch_page(session, path, page)
            if html is None:
                failed.append(f"{path} page {page}")
                break
            cards, total = parse(html)
            if pages is None:
                pages = math.ceil(total / PER_PAGE) if total else (args.max_pages or DEFAULT_MAX_PAGES)
                if args.max_pages:
                    pages = min(pages, args.max_pages)
                log.info("%s: %s models, up to %d pages", path, total, pages)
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
            if not cards or not added:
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
    log.info("Saved %d models to %s", len(rows), OUTPUT_FILE)


if __name__ == "__main__":
    main()
