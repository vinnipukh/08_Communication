"""
Monster Notebook (monsternotebook.com.tr) scraper.

monsternotebook.com.tr redesigned its storefront (seen 2026-12-27) with server-rendered
``<article class="sf-product-card" data-purchasable="true|false">`` cards on:

    GET /<category>/?page=N        (1-based)

Each card carries an ``input[data-compare-sku]`` with ``data-compare-sku``, ``data-compare-name``,
``data-compare-price`` and ``data-compare-href``; the price sits in ``.mn-price`` and pagination
links live in ``nav.sf-pagination``. Laptop cards can also expand ``<details class="sf-fam">``
with additional configuration rows (``.sf-fam-row[data-sku]``) right in the listing HTML.

The site sells only its own laptops/desktops plus gaming peripherals and accessories (~245
product URLs in sitemap-products.xml, 2026-12-27), so the default top categories already cover
the whole catalogue. ``--all-categories`` additionally walks every category in
sitemap-categories.xml (~100 filter/landing categories, mostly overlapping) as a completeness check.

Output: InflationItems/Datas/08_Communication/MonsterNotebook/monsternotebook_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import os
import re
import sys
import time
from datetime import datetime

from bs4 import BeautifulSoup
from curl_cffi import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tuik08  # noqa: E402  (08_Communication/tuik08.py)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import blockwait  # noqa: E402  (Codes/blockwait.py: gradual wait on 403/429/challenge)

BASE_URL = "https://www.monsternotebook.com.tr"
REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)
DEFAULT_MAX_PAGES = 50

# Top menu categories (home page navigation, 2026-12-18). Together they hold every product.
CATEGORIES = [
    ("laptop", "Laptop"),
    ("masaustu-bilgisayarlar", "Masaüstü Bilgisayarlar"),
    ("oyuncu-ekipmanlari", "Oyuncu Ekipmanları"),
    ("aksesuarlar", "Aksesuarlar"),
]

# data-compare-group -> TÜİK code (the site's own product type). Others are classified by name.
SITE_CODES = {
    "Notebook": tuik08.COMPUTER,
    "Desktop": tuik08.COMPUTER,
    "Monitor": tuik08.PERIPHERALS,
    "Gaming Mouse": tuik08.PERIPHERALS,
    "Gaming Keyboard": tuik08.PERIPHERALS,
    "Gaming Mousepad": tuik08.PERIPHERALS,
    "Gaming Headset": tuik08.AUDIO_VIDEO,
}
OWN_GROUPS = {"Notebook", "Desktop"}
OWN_LINES = re.compile(r"(?i)(monster|abra|tulpar|semruk|huma|markut|aryond)\b")

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FIELDS = tuik08.COLUMNS + [
    "category", "product_group", "brand", "regular_price", "in_stock", "product_id",
    "stock_barcode_id", "url",
]

current_script_path = os.path.abspath(__file__)
base_project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_script_path))))
data_dir = os.path.join(base_project_dir, "Datas", "08_Communication", "MonsterNotebook")
OUTPUT_FILE = os.path.join(data_dir, f"monsternotebook_{datetime.now().strftime('%Y-%m-%d')}.csv")

log = logging.getLogger("monsternotebook")

RE_TL = re.compile(r"([\d\.]+(?:,\d+)?)\s*TL")
RE_PAGE_NUM = re.compile(r"[?&]page=(\d+)")
REQUEST_TIMES = []


def get(session, url, params=None):
    """GET with retries; returns the text or None. Waits on a block (blockwait), stops the run on a 429
    that outlasts the block-wait budget."""
    attempt = 0
    while attempt < RETRY_COUNT:
        attempt += 1
        try:
            t = time.time()
            r = session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            REQUEST_TIMES.append(time.time() - t)
            if blockwait.blocked(r) and blockwait.wait(f"{url}: HTTP {r.status_code}", r.headers.get("Retry-After")):
                attempt -= 1  # a block does not use up an error retry
                continue
            if r.status_code == 429:
                log.error("429 Too Many Requests at %s, stopping", url)
                sys.exit(2)
            if r.status_code == 404:
                log.warning("%s: 404", url)
                return None
            r.raise_for_status()
            blockwait.ok()
            return r.content.decode("utf-8", "replace")
        except SystemExit:
            raise
        except Exception as e:
            log.warning("%s attempt %d/%d failed: %s", url, attempt, RETRY_COUNT, e)
            time.sleep(BACKOFF * attempt)
    return None


def tl(text):
    try:
        return round(float(text.replace(".", "").replace(",", ".")), 2)
    except (AttributeError, ValueError):
        return None


def _infer_group(name, url, label):
    u = (url or "").lower()
    n = (name or "").lower()
    if label == "Laptop" or any(k in u for k in ("/abra/", "/tulpar/", "/semruk/", "/huma/", "/markut/")):
        return "Notebook"
    if label == "Masaüstü Bilgisayarlar" or "/oyun-bilgisayari/" in u or "masaustu" in u:
        if "monitör" in n or "monitor" in n or "aryond" in n:
            return "Monitor"
        return "Desktop"
    if "monitör" in n or "monitor" in n or "aryond" in n:
        return "Monitor"
    if "mousepad" in n or "mouse pad" in n:
        return "Gaming Mousepad"
    if "mouse" in n or "fare" in n:
        return "Gaming Mouse"
    if "klavye" in n or "keyboard" in n:
        return "Gaming Keyboard"
    if "kulaklık" in n or "headset" in n:
        return "Gaming Headset"
    if "gamepad" in n or "oyun kolu" in n or "controller" in n:
        return "Gamepad"
    return ""


def _parse_price_box(el, fallback_text=""):
    """Return (price, regular_price) from a .mn-price / .sf-fam-price element."""
    if el is not None:
        text = el.get_text(" ", strip=True)
        strong = el.select_one("strong")
        nums = [tl(m) for m in RE_TL.findall(text)]
        nums = [n for n in nums if n is not None]
        if strong:
            ms = RE_TL.search(strong.get_text(" ", strip=True))
            price = tl(ms.group(1)) if ms else (nums[-1] if nums else None)
        else:
            price = nums[-1] if nums else None
        regular = max(nums) if len(nums) > 1 else price
        if price is not None:
            return price, regular
    m = RE_TL.search(fallback_text or "")
    p = tl(m.group(1)) if m else None
    return p, p


def _make_row(name, price, regular_price, in_stock, product_id, url, label):
    name = re.sub(r"\s+", " ", name or "").strip()
    url = (BASE_URL + url) if url.startswith("/") else url
    group = _infer_group(name, url, label)
    if group in OWN_GROUPS or OWN_LINES.match(name):
        brand = "Monster"
    else:
        brand = name.split(" ")[0] if name else ""
    hint = f"{group} {label}"
    site = SITE_CODES.get(group)
    code = site if site and tuik08.classify(name, hint) not in {tuik08.ACCESSORIES} \
        else tuik08.classify_any(name, hint)
    return tuik08.with_category(
        name, price, code,
        category=label,
        product_group=group,
        brand=brand,
        regular_price=regular_price if regular_price is not None else price,
        in_stock=in_stock,
        product_id=product_id,
        stock_barcode_id="",
        url=url,
    )


def parse_cards(page_html, label):
    """Parse product cards and any embedded .sf-fam-row variants; also return (rows, last_page, has_next)."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows = []
    for card in soup.select("article.sf-product-card"):
        cmp_el = card.select_one("input[data-compare-sku]")
        link_el = card.select_one("a.sf-product-link")
        if not cmp_el and not link_el:
            continue
        name = (cmp_el.get("data-compare-name") if cmp_el else "") or (
            link_el.get_text(" ", strip=True) if link_el else ""
        )
        url = (cmp_el.get("data-compare-href") if cmp_el else "") or (
            link_el.get("href") if link_el else ""
        )
        product_id = cmp_el.get("data-compare-sku", "") if cmp_el else ""
        price, regular_price = _parse_price_box(
            card.select_one(".mn-price"),
            cmp_el.get("data-compare-price", "") if cmp_el else "",
        )
        in_stock = (
            card.get("data-purchasable") != "false"
            and card.select_one(".sf-product-alert") is None
        )
        if name:
            rows.append(_make_row(name, price, regular_price, in_stock, product_id, url, label))

        for fam in card.select(".sf-fam-row"):
            a = fam.select_one("a.sf-fam-name")
            if not a:
                continue
            f_name = a.get("aria-label") or a.get_text(" ", strip=True)
            f_url = a.get("href", "")
            f_sku = fam.get("data-sku", "")
            f_price, f_regular = _parse_price_box(fam.select_one(".sf-fam-pr"))
            f_in_stock = fam.select_one(".sf-product-alert") is None
            if f_name:
                rows.append(_make_row(f_name, f_price, f_regular, f_in_stock, f_sku, f_url, label))

    nav_pages = [
        int(m.group(1))
        for a in soup.select(".sf-pagination a[href]")
        if (m := RE_PAGE_NUM.search(a["href"]))
    ]
    last_page = max(nav_pages) if nav_pages else 1
    has_next = soup.select_one('.sf-pagination a[rel="next"]') is not None
    return rows, last_page, has_next


def sitemap_categories(session):
    text = get(session, BASE_URL + "/sitemap-categories.xml") or ""
    slugs = []
    for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text):
        path = loc.replace(BASE_URL, "").strip("/")
        if path:
            slugs.append(path)
    return slugs


def main():
    parser = argparse.ArgumentParser(description="Monster Notebook scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages (24 products each) per category, 0 = all (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this category path, e.g. laptop or oyuncu-mouse (repeatable)")
    parser.add_argument("--all-categories", action="store_true",
                        help="Also walk every category listed in sitemap-categories.xml")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    session = requests.Session(impersonate="chrome")
    session.headers.update(HEADERS)
    if get(session, BASE_URL + "/") is None:
        log.warning("home page failed")

    if args.category:
        labels = dict(CATEGORIES)
        categories = [(s.strip("/"), labels.get(s.strip("/"), s.strip("/"))) for s in args.category]
    else:
        categories = list(CATEGORIES)
        if args.all_categories:
            known = {c[0] for c in categories}
            categories += [(s, s) for s in sitemap_categories(session) if s not in known]

    rows, seen, failed = [], set(), []
    for slug, label in categories:
        page, last_page = 1, None
        while True:
            if args.max_pages and page > args.max_pages:
                break
            if last_page is not None and page > last_page:
                break
            blockwait.pause(*PAGE_DELAY)
            text = get(session, f"{BASE_URL}/{slug}/", params={"page": page} if page > 1 else None)
            if text is None:
                failed.append(f"{slug} page {page}")
                break
            products, page_max, has_next = parse_cards(text, label)
            last_page = max(last_page or 1, page_max)
            if not products:
                break
            added = 0
            for row in products:
                key = row["product_id"] or row["url"]
                if key in seen or not row["product_name"] or row["price"] is None:
                    continue
                seen.add(key)
                rows.append(row)
                added += 1
            log.info("%s page %d/%d: %d cards, %d new (total %d)", slug, page, last_page, len(products), added, len(rows))
            page += 1
            if not has_next and page > last_page:
                break
            if args.limit and len(rows) >= args.limit:
                break
        if args.limit and len(rows) >= args.limit:
            log.info("--limit %d reached", args.limit)
            break

    if failed:
        log.warning("failed requests: %s", ", ".join(failed))
    if REQUEST_TIMES:
        log.info("%d requests, avg %.2f s", len(REQUEST_TIMES), sum(REQUEST_TIMES) / len(REQUEST_TIMES))
    if not rows:
        log.error("No products collected.")
        sys.exit(1)

    os.makedirs(data_dir, exist_ok=True)
    rows.sort(key=lambda r: (r["category"], r["product_name"]))
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    log.info("Saved %d products (%d in stock) to %s; %s", len(rows), sum(r["in_stock"] for r in rows), OUTPUT_FILE,
             blockwait.summary())


if __name__ == "__main__":
    main()
