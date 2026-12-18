"""
Arçelik (arcelik.com.tr) scraper, also used by Beko (../Beko/beko_scraper.py).

arcelik.com.tr and beko.com.tr run the same Arçelik Global SAP Commerce (Hybris) storefront. Its JSON
API (``/ws/v2/...``, OCC) answers 403 from Akamai to a plain request and robots.txt disallows it;
no other JSON listing endpoint was found (``/<slug>/results`` and ``/<slug>/productList`` give 404).
So this scraper parses the server-rendered category pages (HTML, last resort):

    GET https://www.arcelik.com.tr/<category-slug>?page=N        (N from 0)

Each product card is a ``div.prd-inner`` with ``data-product-code`` / ``data-product-hierarchy``
attributes, the name in ``.prd-name .t``, the shop price in ``.prd-price .prc`` and the Oliz
(financing) price in ``.prc-third``. (Card layout and prices checked 2026-12-18 in a browser on
/televizyon of both sites; class names from an open-source Arçelik price scraper that uses the same
curl_cffi request.) A page with no cards, or two pages in a row with no new product, ends a category.

Only the TÜİK 08 part is scraped: the top menu items in ``Site.roots`` ("televizyon", "elektronik"),
their second- and third-level categories are read from the server-rendered category menu
(``li.lv1-li`` / ``li.lv2-li``) of the home page. White goods, built-in, small home appliances and
heating / cooling are never visited. Cards whose ``data-product-hierarchy`` starts in one of those
(cross-sell) are dropped.

Output: InflationItems/Datas/08_Communication/Arcelik/arcelik_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import os
import random
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from curl_cffi import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tuik08  # noqa: E402  (08_Communication/tuik08.py)

REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)  # random sleep between requests
DEFAULT_MAX_PAGES = 30


@dataclass
class Site:
    store: str                      # folder / file name: Arcelik -> arcelik_YYYY-MM-DD.csv
    base_url: str
    roots: list                     # top-menu slugs to scrape
    fallback_categories: list = field(default_factory=list)  # used when the menu can't be read


ARCELIK = Site(
    store="Arcelik",
    base_url="https://www.arcelik.com.tr",
    roots=["televizyon", "elektronik"],
    fallback_categories=["televizyon", "elektronik", "cep-telefonu", "bilgisayar", "tablet", "laptop",
                         "kulaklik", "akilli-saat", "televizyon-aksesuarlari"],
)

# Top-level menu entries that are not division 08 (cross-sell cards from them are dropped).
SKIP_TOP = {"beyaz esya", "ankastre", "kucuk ev aletleri", "isitma sogutma", "su sebili su aritma",
            "su aritma cihazi", "evcil hayvan urunleri", "yedek parca ve aksesuar", "ek garanti"}
SKIP_SLUG = re.compile(r"garanti|kampanya|blog|hediye")

# The site's own category (hierarchy + slug, normalized) -> TÜİK item. First match wins; no match = name only.
# The name rule still wins when it says accessory / peripheral / not-in-basket (see Teknosa).
SITE_RULES = [(re.compile(p), code) for p, code in [
    (r" aksesuar| kilif| sarj| kablo| powerbank", tuik08.ACCESSORIES),
    (r" sabit telefon| telsiz| dect", tuik08.OTHER_DEVICES),
    (r" monitor| klavye| mouse| yazici| depolama| modem", tuik08.PERIPHERALS),
    (r" telefon| iphone| android", tuik08.MOBILE_PHONE),
    (r" laptop| notebook| bilgisayar| tablet| ipad| macbook", tuik08.COMPUTER),
    (r" akilli saat| giyilebilir| bileklik| watch", tuik08.OTHER_DEVICES),
    (r" kulaklik| hoparlor| ses| soundbar| muzik| projeksiyon| projektor| radyo", tuik08.AUDIO_VIDEO),
    (r" televizyon| tv | oled| qled| led ", tuik08.TELEVISION),
]]
_NAME_WINS = {tuik08.ACCESSORIES, tuik08.PERIPHERALS, tuik08.NOT_IN_BASKET}

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}

FIELDS = tuik08.COLUMNS + [
    "category", "site_category", "regular_price", "oliz_price", "product_code", "url",
]

log = logging.getLogger("arcelik")


def output_file(store):
    # Klasör yolu (önceki scraper'larla aynı mantık): <repo>/InflationItems/Datas/08_Communication/<Store>/
    here = os.path.abspath(__file__)
    base_project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(here))))
    data_dir = os.path.join(base_project_dir, "Datas", "08_Communication", store)
    return data_dir, os.path.join(data_dir, f"{store.lower()}_{datetime.now().strftime('%Y-%m-%d')}.csv")


def fetch(session, url, referer=None):
    """Returns the HTML of one page, '' for a 404, or None after all retries fail."""
    for attempt in range(1, RETRY_COUNT + 1):
        try:
            r = session.get(url, headers={"Referer": referer} if referer else None, timeout=REQUEST_TIMEOUT)
            if r.status_code == 404:
                return ""
            r.raise_for_status()
            return r.text
        except Exception as e:  # curl_cffi errors
            log.warning("%s attempt %d/%d failed: %s", url, attempt, RETRY_COUNT, e)
            time.sleep(BACKOFF * attempt)
    return None


def norm(text):
    return tuik08._norm(text)


def slug_of(href):
    path = urlparse(href or "").path.strip("/")
    return path if path and "/" not in path else ""


def parse_tl(text):
    """'56.399 TL' -> 56399.0, '1.299,90 TL' -> 1299.9"""
    s = re.sub(r"[^0-9.,]", "", text or "")
    if not s:
        return None
    s = s.replace(".", "").replace(",", ".") if "," in s else s.replace(".", "")
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def menu_categories(html, roots):
    """[(slug, label)] of the second- and third-level categories under the given top-menu slugs."""
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for lv1 in soup.select("li.lv1-li"):
        a = lv1.find("a", href=True)
        root = slug_of(a["href"]) if a else ""
        if root not in roots:
            continue
        children = []
        for sub in lv1.select("ul.lv-2 a[href], ul.lv-3 a[href]"):
            slug = slug_of(sub["href"])
            if slug and not SKIP_SLUG.search(slug):
                children.append((slug, sub.get_text(" ", strip=True)))
        out += children or [(root, a.get_text(" ", strip=True))]
    seen, unique = set(), []
    for slug, label in out:
        if slug not in seen:
            seen.add(slug)
            unique.append((slug, label))
    return unique


def parse_cards(html, base_url):
    """Product dicts of one category page."""
    soup = BeautifulSoup(html, "html.parser")
    cards = []
    for card in soup.select("div.prd-inner"):
        code_node = card.select_one("[data-product-code]")
        code = code_node.get("data-product-code", "") if code_node else ""
        hierarchy = ""
        for node in card.select("[data-product-hierarchy]"):
            hierarchy = (node.get("data-product-hierarchy") or "").strip()
            if hierarchy:
                break
        link = card.select_one(".prd-detail a[href]") or card.select_one("a.js-prd-url[href]")
        if link is None:
            link = next((x for x in card.select("a[href]") if not x["href"].lower().endswith(".pdf")), None)
        name_node = card.select_one(".prd-name .t") or card.select_one(".prd-name") or card.select_one("h2")
        name = name_node.get_text(" ", strip=True) if name_node else ""
        if not name and link is not None:
            name = (link.get("aria-label") or "").replace("ürün detaylarını incele", "").strip()
        prices = [p for p in (parse_tl(x.get_text()) for x in card.select(".prd-price .prc")) if p]
        oliz = next((p for p in (parse_tl(x.get_text()) for x in card.select(".prc-third")) if p), None)
        cards.append({
            "name": re.sub(r"\s+", " ", name),
            "code": code,
            "hierarchy": hierarchy,
            "url": urljoin(base_url, link["href"]) if link is not None else "",
            "price": prices[0] if prices else None,
            "regular_price": max(prices) if prices else None,
            "oliz_price": oliz if oliz and (not prices or oliz != prices[0]) else None,
        })
    return cards


def classify(name, hierarchy, slug):
    hint = f"{hierarchy.replace('/', ' ')} {slug.replace('-', ' ')}"
    text = norm(hint)
    site = None
    for rule, code in SITE_RULES:
        if rule.search(text):
            site = code
            break
    if site and tuik08.classify(name, hint) not in _NAME_WINS:
        return site
    return tuik08.classify_any(name, hint)


def off_scope(hierarchy):
    top = re.split(r"\s*/\s*|\s*>\s*", hierarchy or "")[0]
    return norm(top).strip() in SKIP_TOP


def run(site, argv=None):
    parser = argparse.ArgumentParser(description=f"{site.store} scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages per category, 0 = until empty (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this category slug, e.g. televizyon (repeatable)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    session = requests.Session(impersonate="chrome")
    session.headers.update(HEADERS)
    base = site.base_url

    if args.category:
        categories = [(s, s) for s in args.category]
    else:
        home = fetch(session, base + "/")
        categories = menu_categories(home or "", site.roots)
        if not categories:
            log.warning("category menu not found on the home page, using the fallback list")
            categories = [(s, s) for s in site.fallback_categories]
        log.info("%d categories: %s", len(categories), ", ".join(s for s, _ in categories))

    rows, seen, failed, dropped = [], set(), [], 0
    for slug, label in categories:
        cat_seen, idle = set(), 0
        page = 0
        while not args.max_pages or page < args.max_pages:
            url = f"{base}/{slug}" + (f"?page={page}" if page else "")
            html = fetch(session, url, referer=f"{base}/{slug}")
            if html is None:
                failed.append(f"{slug} page {page}")
                break
            cards = parse_cards(html, base)
            if not cards:
                if page == 0:
                    log.info("%s: no product cards", slug)
                break
            new_here = [c for c in cards if (c["code"] or c["url"]) not in cat_seen]
            cat_seen.update(c["code"] or c["url"] for c in cards)
            added = 0
            for c in new_here:
                key = c["code"] or c["url"]
                if key in seen or not c["name"] or c["price"] is None:
                    continue
                if off_scope(c["hierarchy"]):
                    dropped += 1
                    continue
                seen.add(key)
                rows.append(tuik08.with_category(
                    c["name"], c["price"], classify(c["name"], c["hierarchy"], slug),
                    category=label,
                    site_category=c["hierarchy"],
                    regular_price=c["regular_price"],
                    oliz_price=c["oliz_price"],
                    product_code=c["code"],
                    url=c["url"],
                ))
                added += 1
            log.info("%s page %d: %d cards, %d new (total %d)", slug, page, len(cards), added, len(rows))
            idle = idle + 1 if not new_here else 0
            if idle >= 2 or (args.limit and len(rows) >= args.limit):
                break
            page += 1
            time.sleep(random.uniform(*PAGE_DELAY))
        if args.limit and len(rows) >= args.limit:
            log.info("--limit %d reached", args.limit)
            break
        time.sleep(random.uniform(*PAGE_DELAY))

    if failed:
        log.warning("failed requests: %s", ", ".join(failed))
    if dropped:
        log.info("dropped %d cross-sell cards outside division 08", dropped)
    if not rows:
        log.error("No products collected.")
        sys.exit(1)

    data_dir, out = output_file(site.store)
    os.makedirs(data_dir, exist_ok=True)
    rows.sort(key=lambda r: (r["category"], r["product_name"]))
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    log.info("Saved %d products to %s", len(rows), out)


if __name__ == "__main__":
    run(ARCELIK)
