"""
Teknosa (teknosa.com) scraper.

teknosa.com runs SAP Commerce (Hybris). Every category page has a JSON twin:

    GET /<slug>-c-<id>/results?s=%3Arelevance&page=N      (Accept: application/json)

which answers ``{"results": [...20 products...], "pagination": {"numberOfPages": .., "totalNumberOfResults": ..}}``.
Pages are 0-based and fixed at 20 products (a pageSize parameter is ignored). Without
``s=%3Arelevance`` the ``page`` parameter is ignored and page 0 comes back every time.
(checked 2026-12-18 in a browser; see docs/site-analysis/recreation/README.md.)

Teknosa is also a marketplace: ``visiblePrice.shopName`` is the seller shown on the card
(null = Teknosa itself) and ``availablePrices`` lists every seller's offer. ``price`` is the
price shown on the card; ``teknosa_price`` is Teknosa's own offer when it has one, so the
analysis can keep only Teknosa-sold rows if it wants.

Top categories are huge (Telefon & Aksesuar ~93k, Bilgisayar & Tablet ~167k products, mostly
marketplace accessories), so the scraper walks device-level subcategories (``CATEGORIES``)
and stops each one after ``--max-pages`` pages (default 100 = 2000 products, relevance order).
``--max-pages 0`` walks every page.

``--all-categories`` reads the whole catalogue instead: the empty site search
``/search/results?q=%3Arelevance&text=&page=N`` returns every product (369,910 on 2026-12-18,
18,496 pages of 20; deep pages answer normally). ``category`` is then the top level of
``categoryNameStructure``.

The site sits behind Cloudflare (passive ``__cf_bm`` cookie); curl_cffi with a Chrome
fingerprint passes it. The session is warmed like a browser (homepage -> listing/search HTML
-> JSON XHR): the homepage sets JSESSIONID/ROUTE/mnuid/_cfuvid/__cf_bm, the JSON call sends
the ``Sec-Fetch-Dest: empty`` / ``cors`` / same-origin header set a real XHR sends (curl_cffi's
Chrome profile defaults are navigation headers), and the homepage is revisited every 20 min
because ``__cf_bm`` lives 30 min. Cookies are obtained by the scraper itself; no browser
profile or clearance cookie is stored.

Output: InflationItems/Datas/08_Communication/Teknosa/teknosa_YYYY-MM-DD.csv
"""

import argparse
import csv
import logging
import os
import sys
import time
from datetime import datetime

from curl_cffi import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tuik08  # noqa: E402  (08_Communication/tuik08.py)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import blockwait  # noqa: E402  (Codes/blockwait.py: gradual wait on 403/429/challenge)

BASE_URL = "https://www.teknosa.com"
REQUEST_TIMEOUT = 30
RETRY_COUNT = 4
BACKOFF = 4  # seconds, multiplied by the attempt number
PAGE_DELAY = (0.8, 1.6)  # random sleep between requests
COOKIE_REFRESH = 20 * 60  # seconds between session warm-ups (homepage __cf_bm lives 30 min)
DEFAULT_MAX_PAGES = 100

# (slug-c-id, label). Device-level subcategories read from the "Alt Kategoriler" filter of
# telefon-c-100, bilgisayar-tablet-c-116 and televizyon-ses-goruntu-sistemleri-c-101 (2026-12-18).
CATEGORIES = [
    ("cep-telefonu-c-100001", "Cep Telefonu"),
    ("giyilebilir-teknoloji-c-100004", "Giyilebilir Teknoloji"),
    ("kulaklik-c-100006", "Kulaklık"),
    ("masaustu-telsiz-telefon-c-100005", "Masaüstü ve Telsiz Telefon"),
    ("telefon-aksesuar-c-100002", "Telefon Aksesuarı"),
    ("laptop-notebook-c-116004", "Laptop, Notebook"),
    ("oyuncu-bilgisayari-c-116006", "Oyuncu Bilgisayarı"),
    ("masaustu-bilgisayar-c-116011", "Masaüstü Bilgisayar"),
    ("tablet-c-116012", "Tablet"),
    ("e-kitap-okuyucu-c-116002", "E-Kitap Okuyucu"),
    ("cevre-birimleri-c-116010", "Çevre Birimleri"),
    ("yazici-tarayici-c-116008", "Yazıcı, Tarayıcı"),
    ("veri-depolama-c-116013", "Veri Depolama"),
    ("modem-ag-urunu-c-116005", "Modem ve Ağ Ürünü"),
    ("bilgisayar-bilesenleri-c-116001", "Bilgisayar Bileşenleri"),
    ("laptop-bilgisayar-aksesuari-c-116003", "Laptop ve Bilgisayar Aksesuarı"),
    ("tablet-aksesuari-c-116007", "Tablet Aksesuarı"),
    ("televizyon-c-101001", "Televizyon"),
    ("monitor-tv-c-101015", "Monitör TV"),
    ("hoparlor-c-101005", "Hoparlör"),
    ("muzik-ses-sistemi-c-101006", "Müzik ve Ses Sistemi"),
    ("projeksiyon-cihaz-aksesuarlari-c-101004", "Projeksiyon"),
    ("media-player-akilli-tv-kutusu-c-101014", "Media Player, Akıllı TV Kutusu"),
    ("uydu-alicilari-c-101016", "Uydu Alıcıları"),
    ("tv-aksesuari-c-101002", "TV Aksesuarı"),
    ("fotograf-makinesi-kamera-c-107", "Fotoğraf Makinesi ve Kamera"),
]

# Teknosa's own taxonomy for device-level categories (tuik08: "use the site's own taxonomy wherever a
# scraper has one"). The name-based classifier keeps the last word when it says accessory, peripheral or
# not-in-basket (a cable in "Televizyon", a mouse in "Oyuncu Bilgisayarı"); its device guesses lose to the
# site ("Huawei MatePad ... Tablet" is a tablet, not a phone). Categories not listed here (accessories,
# landline phones, cameras, e-readers) are classified by name only.
SITE_CODES = {
    "cep-telefonu-c-100001": tuik08.MOBILE_PHONE,
    "giyilebilir-teknoloji-c-100004": tuik08.OTHER_DEVICES,
    "kulaklik-c-100006": tuik08.AUDIO_VIDEO,
    "laptop-notebook-c-116004": tuik08.COMPUTER,
    "oyuncu-bilgisayari-c-116006": tuik08.COMPUTER,
    "masaustu-bilgisayar-c-116011": tuik08.COMPUTER,
    "tablet-c-116012": tuik08.COMPUTER,
    "cevre-birimleri-c-116010": tuik08.PERIPHERALS,
    "yazici-tarayici-c-116008": tuik08.PERIPHERALS,
    "veri-depolama-c-116013": tuik08.PERIPHERALS,
    "televizyon-c-101001": tuik08.TELEVISION,
    "monitor-tv-c-101015": tuik08.TELEVISION,
    "hoparlor-c-101005": tuik08.AUDIO_VIDEO,
    "muzik-ses-sistemi-c-101006": tuik08.AUDIO_VIDEO,
    "media-player-akilli-tv-kutusu-c-101014": tuik08.AUDIO_VIDEO,
    "uydu-alicilari-c-101016": tuik08.AUDIO_VIDEO,
}
_NAME_WINS = {tuik08.ACCESSORIES, tuik08.PERIPHERALS}

# Header sets per request, in the shape a real Chrome sends them (curl_cffi's Chrome
# impersonation adds the TLS/HTTP2 fingerprint and sec-ch-ua/User-Agent itself).
HTML_ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
HOME_HEADERS = {  # first top-level navigation to the site
    "Accept": HTML_ACCEPT,
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}
LISTING_HEADERS = {  # in-site navigation: homepage -> category / search page
    **HOME_HEADERS,
    "Sec-Fetch-Site": "same-origin",
    "Referer": BASE_URL + "/",
}
XHR_HEADERS = {  # the listing page's jQuery XHR (None removes a curl_cffi navigation default)
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "X-Requested-With": "XMLHttpRequest",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": None,
    "Upgrade-Insecure-Requests": None,
}

FIELDS = tuik08.COLUMNS + [
    "category", "teknosa_category", "brand", "regular_price", "loyalty_price", "seller",
    "teknosa_price", "seller_count", "in_stock", "is_refurbished", "is_used",
    "product_code", "ean", "url",
]

# Klasör yolu (önceki scraper'larla aynı mantık)
current_script_path = os.path.abspath(__file__)
base_project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(current_script_path))))
data_dir = os.path.join(base_project_dir, "Datas", "08_Communication", "Teknosa")
OUTPUT_FILE = os.path.join(data_dir, f"teknosa_{datetime.now().strftime('%Y-%m-%d')}.csv")

log = logging.getLogger("teknosa")


ALL_SLUG = "search"  # --all-categories: the empty site search lists every product


def landing_url(slug):
    """The HTML page whose "load more" XHR the JSON API answers."""
    return f"{BASE_URL}/search?q=" if slug == ALL_SLUG else f"{BASE_URL}/{slug}"


def warm_session(session, slug):
    """Visit homepage -> listing/search page like a visitor (homepage-first navigation).

    The homepage sets JSESSIONID, ROUTE, mnuid, _cfuvid and the passive Cloudflare __cf_bm
    (30 min TTL) that a browser carries into the listing page's JSON calls. This only reads
    normal pages with the browser's headers; if Cloudflare refuses one, the API is still tried
    with the cookies the session already has.
    """
    session.warmed_at = time.monotonic()
    for url, headers in ((BASE_URL + "/", HOME_HEADERS), (landing_url(slug), LISTING_HEADERS)):
        try:
            r = session.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            if r.status_code != 200:
                log.warning("warm %s: HTTP %s", url, r.status_code)
        except Exception as e:
            log.warning("warm %s failed: %s", url, e)


def block_kind(r):
    """Short label for a block response body (Cloudflare block vs bot-check page)."""
    body = (r.text or "")[:4000].lower()
    if "sorry, you have been blocked" in body:
        return " (Cloudflare block page)"
    if "just a moment" in body or "checking your browser" in body:
        return " (bot-check page)"
    return ""


def fetch_page(session, slug, page):
    """Returns the decoded JSON of one results page, or None after all retries fail."""
    referer = landing_url(slug)
    if slug == ALL_SLUG:
        url, params = f"{BASE_URL}/search/results", {"q": ":relevance", "text": "", "page": page}
    else:
        url, params = f"{BASE_URL}/{slug}/results", {"s": ":relevance", "page": page}
    attempt = 0
    while attempt < RETRY_COUNT:
        attempt += 1
        try:
            r = session.get(url, params=params, headers={**XHR_HEADERS, "Referer": referer},
                            timeout=REQUEST_TIMEOUT)
            if blockwait.blocked(r):
                reason = f"{slug} page {page}: HTTP {r.status_code}{block_kind(r)}"
                if blockwait.wait(reason, r.headers.get("Retry-After")):
                    attempt -= 1  # a block does not use up an error retry
                    warm_session(session, slug)  # fresh __cf_bm/JSESSIONID before asking again
                    continue
                return None
            if r.status_code == 404:
                log.warning("%s: 404, category slug may have changed", slug)
                return None
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, dict) or "results" not in data:
                raise ValueError("no 'results' key (HTML or challenge page?)")
            blockwait.ok()
            return data
        except Exception as e:  # curl_cffi errors, JSON errors
            log.warning("%s page %d attempt %d/%d failed: %s", slug, page, attempt, RETRY_COUNT, e)
            time.sleep(BACKOFF * attempt)
    return None


def num(value):
    try:
        return round(float(value), 2) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def dig(obj, *keys):
    for k in keys:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(k)
    return obj


def classify(name, hint, slug):
    site = SITE_CODES.get(slug)
    if site and tuik08.classify(name, hint) not in _NAME_WINS:
        return site
    return tuik08.classify_any(name, hint)


def to_row(p, label, slug=""):
    name = (p.get("name") or "").strip()
    teknosa_category = p.get("categoryNameStructure") or ""
    shown = num(dig(p, "visiblePrice", "priceValue"))
    lowest = num(dig(p, "price", "value"))
    price = shown if shown is not None else lowest
    loyalty = num(dig(p, "loyaltyPrice", "priceValue"))
    regular = num(dig(p, "loyaltyPrice", "generalPrice", "value"))
    offers = p.get("availablePrices") or []
    own = next((o for o in offers if isinstance(o, dict) and not o.get("shopId") and not o.get("shopName")), None)
    teknosa_price = num(own.get("priceValue")) if own and not own.get("isOutOfStock") else None
    stock_code = dig(p, "stock", "stockLevelStatus", "code") or ""
    url = p.get("url") or ""
    if slug == ALL_SLUG:  # "Kategoriler>Bilgisayar & Tablet>Laptop, Notebook" -> "Bilgisayar & Tablet"
        parts = teknosa_category.split(">")
        label = parts[1] if len(parts) > 1 else teknosa_category
    return tuik08.with_category(
        name, price, classify(name, f"{teknosa_category} {label}", slug),
        category=label,
        teknosa_category=teknosa_category,
        brand=p.get("brandCategoryName") or "",
        regular_price=regular if regular is not None else price,
        loyalty_price=loyalty,
        seller=dig(p, "visiblePrice", "shopName") or "Teknosa",
        teknosa_price=teknosa_price,
        seller_count=len(offers),
        in_stock=stock_code != "outOfStock" if stock_code else bool(p.get("inStockFlag")),
        is_refurbished=bool(p.get("isRefurbishedProduct")),
        is_used=bool(p.get("isUsedProduct")),
        product_code=p.get("code") or "",
        ean=p.get("ean") or "",
        url=(BASE_URL + url) if url.startswith("/") else url,
    )


def main():
    parser = argparse.ArgumentParser(description="Teknosa scraper")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help=f"Pages (20 products each) per category, 0 = all (default {DEFAULT_MAX_PAGES})")
    parser.add_argument("--category", action="append", default=[],
                        help="Only this slug, e.g. cep-telefonu-c-100001 (repeatable)")
    parser.add_argument("--all-categories", action="store_true",
                        help="Whole catalogue (every category) through the empty site search")
    parser.add_argument("--max-minutes", type=float, default=0,
                        help="Stop after this many minutes and keep what was collected (0 = no limit)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")

    categories = [c for c in CATEGORIES if not args.category or c[0] in args.category]
    categories += [(s, s) for s in args.category if s not in {c[0] for c in CATEGORIES}]
    if args.all_categories:
        categories = [(ALL_SLUG, "")]
        if "--max-pages" not in sys.argv:
            args.max_pages = 0  # whole site: no per-category page cap

    session = requests.Session(impersonate="chrome")
    # No session-wide headers: every request below carries the header set its browser equivalent
    # sends (navigation for the HTML visits, XHR for the JSON calls). Cookies live in the session.

    # Rows go straight to a .part file (the whole catalogue is ~370k rows, too many to hold in RAM
    # on a 1 GB server); it is renamed to the dated CSV at the end, so a killed run leaves no CSV.
    os.makedirs(data_dir, exist_ok=True)
    part = OUTPUT_FILE + ".part"
    out = open(part, "w", newline="", encoding="utf-8-sig")
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    deadline = time.time() + args.max_minutes * 60 if args.max_minutes else None
    count, in_stock, own = 0, 0, 0
    seen, failed, stopped = set(), [], False
    for slug, label in categories:
        warm_session(session, slug)  # homepage -> listing page, picks up/refreshes the cookies
        page, total_pages = 0, None
        while True:
            if args.max_pages and page >= args.max_pages:
                break
            if deadline and time.time() > deadline:
                log.warning("--max-minutes %g reached at %s page %d, keeping %d products", args.max_minutes, slug, page, count)
                stopped = True
                break
            if total_pages is not None and page >= total_pages:
                break
            if time.monotonic() - session.warmed_at >= COOKIE_REFRESH:
                log.info("refreshing session cookies for %s (%d min warm-up)", slug, COOKIE_REFRESH // 60)
                warm_session(session, slug)
            data = fetch_page(session, slug, page)
            if data is None:
                failed.append(f"{slug} page {page}")
                break
            pag = data.get("pagination") or {}
            if total_pages is None:
                total_pages = int(pag.get("numberOfPages") or 0)
                log.info("%s: %s products, %d pages", slug, pag.get("totalNumberOfResults"), total_pages)
            products = data.get("results") or []
            if not products:
                break
            added = 0
            for p in products:
                row = to_row(p, label, slug)
                key = row["product_code"] or row["url"]
                if key in seen or not row["product_name"] or row["price"] is None:
                    continue
                seen.add(key)
                writer.writerow(row)
                count += 1
                in_stock += bool(row["in_stock"])
                own += row["seller"] == "Teknosa"
                added += 1
            log.info("%s page %d/%d: %d new (total %d)", slug, page + 1, total_pages, added, count)
            page += 1
            if args.limit and count >= args.limit:
                break
            blockwait.pause(*PAGE_DELAY)
        if args.limit and count >= args.limit:
            log.info("--limit %d reached", args.limit)
            break
        if stopped:
            break
    out.close()

    if failed:
        log.warning("failed requests: %s", ", ".join(failed))
    if not count:
        os.remove(part)
        log.error("No products collected.")
        sys.exit(1)

    os.replace(part, OUTPUT_FILE)
    log.info("Saved %d products (%d in stock, %d sold by Teknosa) to %s; %s",
             count, in_stock, own, OUTPUT_FILE, blockwait.summary())


if __name__ == "__main__":
    main()
