#!/usr/bin/env python3
"""n11 (n11.com) electronics scraper — TÜİK 08 (Bilgi ve iletişim).

No browser. n11 renders its listing pages server-side, but everything on them comes from the
mobile app's JSON API, which answers to plain ``curl_cffi`` with Chrome's TLS fingerprint:

    GET https://mobileapi.n11.com/mobileapi/rest/search?categoryUrl=...&pg=2&srt=PRICE_LOW&withProduct=true
    Authorization: api_key=web, api_hash=<32 hex>, api_random=<20 hex>      (from window.model of any page)

How it works
------------
1. **Warm-up.** One GET on ``https://www.n11.com/`` and the embedded ``window.model`` JSON yields the
   ``mwebAuth`` header (``api_key=web, api_hash=…, api_random=…``). It is not bound to the cookie jar:
   the same header works from any session, but it rotates per page load, so it is fetched once per run
   and refreshed on a 401.
2. **Leaves.** The default plan is a curated list of n11 leaf categories covering the TÜİK 08 items
   (phones, computers, peripherals, audio/video, televisions, wearables, accessories). ``--category``
   takes any category URL, ``--full-tree`` walks the whole electronics tree instead: ``categoryUrl`` +
   ``pg=1`` returns the node's children (``categories[].categoryDTO.seoUrl``, ``hasChild``) so the walk
   is API-only.
3. **Pages.** One query exposes **20 products per page and 50 pages** (``pg`` 1-50): 1.000 products per
   query. ``srt`` opens six independent sort axes
   (``NUMARA11`` relevance, ``PRICE_LOW``, ``PRICE_HIGH``, ``NEWEST``, ``SALES_VOLUME``, ``REVIEWS``);
   measured, they return disjoint windows. Page 1 of three axes is the daily budget (cheapest, most
   expensive, relevance — 60 products per leaf spread over the price distribution); ``--max-pages 0``
   switches to the price-band bisection below.
4. **Classification** with ``tuik08.classify(title, leaf label)``; products outside the 08 basket get
   ``0``, like every other 08 scraper.

Rate limits, measured 2026-11-28
--------------------------------
Cloudflare sits in front of ``mobileapi.n11.com`` and answers **HTTP 429 (error 1015)** when it does not
like the request rate, and the ban is *not* per second: after a 400 req/s burst the API stayed blocked for
~90-120 s, while every other request during that window got 429 no matter the pacing. Measured sustained
rates: 2 req/s for 60 s → 118/118 HTTP 200; 4 req/s for 60 s → 30/229 HTTP 429. The default is therefore
``--rate-limit 2`` with four workers, and a 429 stops *all* workers (``--ban-sleep 60``) because the block
is IP-wide. Payload is heavy (180 KB per 20 products, ~9 KB per product), so the daily plan stays small.

Exhaustive mode (``--max-pages 0``): price-band bisection
--------------------------------------------------------
A leaf with 2.4 M products (phone cases) or 630 k (women's garments) cannot be read through one query.
The first version walked a *cursor*: read ``PRICE_LOW`` page 1-50, advance ``minp`` to the last price read,
repeat. That looked fine on electronics and was wrong for clothing: the sort is not monotonic, so page 50
is not the 1.000 cheapest listings and every window silently dropped what sorting noise had pushed behind
the cap. Measured on ``kadin-gomlek`` (15.827 listings): the cursor collected **7.743 rows (49 %) in 10 min
at 1,0 req/s** — sequential pages also cost half the throughput.

``minp`` / ``maxp`` are real filters, so the scraper now bisects on them instead: probe a band
(``categoryUrl`` + bounds, page 1) → if its ``totalCount`` fits 50 pages, read the whole band with its
pages in flight together → otherwise split it at the price of its median listing (one probe, which is
data too) and recurse into ``[low, middle]`` and ``[middle+0.01, high]``. A band that cannot be split (one
price point holds the whole band) is paged under the six sort orders until a whole order adds nothing new.
Same leaf, second measurement: **16.860 rows (106 % of the site's own count, which under-reports) in
9,1 min at 2,0 req/s** — 1.080 requests, 0,064 request per listing. Full parent categories work too
(``--category kadin-giyim-aksesuar/mayo-bikini-pareo/pareo-kimono-kaftan``: 2.185 rows of 2.162 listed in
122 requests / 63 s).

Usage
-----
    python InflationItems/Codes/Marketplace/n11/scraper.py --dry-run
    python InflationItems/Codes/Marketplace/n11/scraper.py
    python InflationItems/Codes/Marketplace/n11/scraper.py --max-pages 0 --category /bilgisayar/dizustu-bilgisayar
    python InflationItems/Codes/Marketplace/n11/scraper.py --full-tree --tech-only --sorts all
    python InflationItems/Codes/Marketplace/n11/scraper.py --limit 3000
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import math
import re
import sys
import time
from datetime import date
from pathlib import Path

from curl_cffi.requests import AsyncSession
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "08_Communication"))
import tuik08  # noqa: E402  (InflationItems/Codes/08_Communication/tuik08.py)

API_URL = "https://mobileapi.n11.com/mobileapi/rest"
SEARCH_PATH = "/search"
HOME_URL = "https://www.n11.com/"

PAGE_SIZE = 20  # fixed by the API; ps/size/itemsPerPage are ignored
MAX_PAGE = 50  # pg=51+ answers 200 with an empty list and totalCount=0
QUERY_CAP = PAGE_SIZE * MAX_PAGE  # 1.000 products per (category, sort, price window)

# key sent as ``srt``  ->  label the site uses
SORTS = {
    "NUMARA11": "Akıllı Sıralama",
    "PRICE_LOW": "Artan Fiyat",
    "PRICE_HIGH": "Azalan Fiyat",
    "NEWEST": "En Yeniler",
    "SALES_VOLUME": "Çok Satanlar",
    "REVIEWS": "Çok Yorum Alan",
}
# Cheapest / most expensive / relevance: three disjoint slices of the price distribution per leaf.
DEFAULT_SORTS = ("NUMARA11", "PRICE_LOW", "PRICE_HIGH")

DEFAULT_WORKERS = 4
DEFAULT_RATE_LIMIT = 2.0  # req/s; 4 req/s starts returning 429 (see module docstring)
DEFAULT_MAX_PAGES = 1
DEFAULT_BAN_SLEEP = 60.0  # seconds to stop everything on a Cloudflare 429/403

PROGRESS_EVERY = 30.0  # seconds between progress lines inside the page phase
FILL_BATCH = 200  # page tasks awaited at a time (keeps memory and Ctrl-C response tight)

OUTPUT_DIR = Path(__file__).resolve().parents[4] / "InflationItems" / "Datas" / "Marketplace" / "n11"

# TÜİK 03 (clothing) preset: n11 leaf -> 7-digit COICOP item code. The leaf slug already names the garment,
# so the code comes from the leaf, not from keywords. Children/infants, big sizes, tesettür, fantasy
# wear and accessories (except socks/belt/scarf) are left out: no 0312 item of theirs is sampled here.
_W = "/kadin-giyim-aksesuar/"
_M = "/erkek-giyim-aksesuar/"
CLOTHING_CODES: dict[str, str] = {
    **{_W + s: "0312213" for s in ("elbise", "abiye-elbise")},
    **{_W + s: "0312222" for s in ("bluz", "kadin-gomlek")},
    **{_W + s: "0312216" for s in ("kadin-pantolon", "kadin-jean", "tayt", "kadin-sort")},
    **{_W + s: "0312219" for s in ("kadin-kazak", "kadin-suveter")},
    _W + "kadin-hirka": "0312217",
    **{_W + s: "0312224" for s in ("kadin-tisort", "crop-top")},
    **{_W + "kadin-etek/" + s: "0312215" for s in ("diz-boyu-etek", "mini-etek", "uzun-etek")},
    _W + "esofman-ve-sweatshirt/sweatshirt": "0312223",
    _W + "esofman-ve-sweatshirt/esofman-alti": "0312230",
    **{_W + "ic-giyim-ve-uyku-giyim/" + s: "0312235" for s in ("kadin-pijama-takimi", "kadin-pijama-alti", "kadin-pijama-ustu")},
    **{_W + "ic-giyim-ve-uyku-giyim/" + s: "0312238" for s in ("kulot-string-tanga", "sutyen", "atlet-fanila-body")},
    _W + "kadin-aksesuar/kadin-corap": "0312243",
    **{_W + "dis-giyim/" + s: "0312214" for s in ("kadin-ceket", "kadin-yelek")},
    **{_W + "dis-giyim/" + s: "0312205" for s in ("mont", "deri-mont-ceket", "kadin-parka", "kadin-panco", "kadin-yagmurluk-ruzgarlik")},
    **{_W + "dis-giyim/" + s: "0312204" for s in ("kaban", "kadin-palto", "trenckot-ve-yagmurluk")},
    _W + "kadin-aksesuar/fular-ve-sal": "0313110",
    _M + "tisort-atlet": "0312117",
    _M + "gomlek": "0312115",
    _M + "takim-elbise": "0312108",
    **{_M + "erkek-dis-giyim/" + s: "0312105" for s in ("erkek-mont", "deri-mont", "yagmurluk")},
    **{_M + "erkek-dis-giyim/" + s: "0312109" for s in ("erkek-ceket", "yelek")},
    _M + "erkek-dis-giyim/erkek-pardesu-trenckot": "0312104",
    _M + "esofman-sweatshirt/sweatshirt": "0312116",
    _M + "esofman-sweatshirt/esofman-alti": "0312120",
    **{_M + "triko/" + s: "0312112" for s in ("kazak", "hirka")},
    **{_M + "pantolon-sort/" + s: "0312110" for s in ("spor-pantolon", "erkek-jean", "erkek-sort")},
    **{_M + "erkek-ic-giyim-ve-uyku-giyim/" + s: "0312126" for s in ("boxer-slip-kulot", "atlet-fanila", "erkek-kulot", "erkek-slip")},
    **{_M + "erkek-ic-giyim-ve-uyku-giyim/" + s: "0312122" for s in ("erkek-pijama-takimi", "erkek-pijama-alti", "erkek-pijama-ustu")},
    _M + "erkek-aksesuar/erkek-corap": "0312131",
    _M + "erkek-aksesuar/erkek-kemer": "0313108",
}
CLOTHING_SORTS = ("NUMARA11", "SALES_VOLUME", "REVIEWS", "PRICE_LOW", "PRICE_HIGH")
CLOTHING_OUTPUT_DIR = Path(__file__).resolve().parents[4] / "InflationItems" / "Datas" / "03_Clothing" / "n11"
PANEL_PATH = Path(__file__).resolve().parent / "clothing_panel.csv"
PANEL_COLUMNS = ["product_id", "sub_category_number", "price_at_entry", "url", "product_name", "entry_date", "status", "retired_date"]
COLUMNS = tuik08.COLUMNS + [
    "site_category",
    "site_category_path",
    "regular_price",
    "discount_rate",
    "product_id",
    "url",
]
BASE_HEADERS = {"Accept": "application/json", "Origin": HOME_URL, "Referer": HOME_URL}

# n11 leaf categories feeding the TÜİK 08 items (2026-11-28 walk of /elektronik).
# (url, label) — the label is the classification hint and the CSV fallback category.
TUIK08_LEAVES: tuple[tuple[str, str], ...] = (
    # 0812002 Mobile phone
    ("/telefon-ve-aksesuarlari/cep-telefonu", "Cep Telefonu"),
    ("/telefon-ve-aksesuarlari/outlet-teshir-cep-telefonu", "Outlet Teşhir Cep Telefonu"),
    ("/telefon-ve-aksesuarlari/tuslu-telefon", "Tuşlu Telefon"),
    ("/telefon-ve-aksesuarlari/ikinci-el-telefonlar", "Yenilenmiş Telefon"),
    # 0813101 Computer (computers, laptops and tablets)
    ("/bilgisayar/dizustu-bilgisayar", "Dizüstü Bilgisayar"),
    ("/bilgisayar/masaustu-bilgisayar", "Masaüstü Bilgisayar"),
    ("/bilgisayar/ipad-ve-tablet", "Tablet"),
    ("/bilgisayar/e-kitap-okuyucu-ve-aksesuarlari/e-kitap-okuyucu", "E-Kitap Okuyucu"),
    (
        "/bilgisayar/yenilenmis-ikinci-el-teshir-cihazlar/yenilenmis-ve-ikinci-el-dizustu-bilgisayar",
        "Yenilenmiş Dizüstü Bilgisayar",
    ),
    ("/bilgisayar/sunucu-ve-aksesuarlari/sunucu", "Sunucu"),
    # 0813209 Computer peripherals (components, printers, storage, network)
    ("/bilgisayar/cevre-birimleri/monitor-ve-ekran", "Monitör"),
    ("/bilgisayar/cevre-birimleri/mouse", "Mouse"),
    ("/bilgisayar/cevre-birimleri/klavye", "Klavye"),
    ("/bilgisayar/cevre-birimleri/klavye-ve-mouse-setleri", "Klavye & Mouse Seti"),
    ("/bilgisayar/cevre-birimleri/webcam", "Webcam"),
    ("/bilgisayar/cevre-birimleri/grafik-tabletler", "Grafik Tablet"),
    ("/bilgisayar/cevre-birimleri/ups-ve-guc-kaynagi", "UPS"),
    ("/bilgisayar/bilgisayar-bilesenleri/islemci", "İşlemci"),
    ("/bilgisayar/bilgisayar-bilesenleri/anakart", "Anakart"),
    ("/bilgisayar/bilgisayar-bilesenleri/ekran-karti", "Ekran Kartı"),
    ("/bilgisayar/bilgisayar-bilesenleri/bellek-ram", "Bellek (RAM)"),
    ("/bilgisayar/bilgisayar-bilesenleri/hard-disk", "Hard Disk"),
    ("/bilgisayar/bilgisayar-bilesenleri/guc-kaynagi", "Güç Kaynağı"),
    ("/bilgisayar/bilgisayar-bilesenleri/bilgisayar-kasasi", "Bilgisayar Kasası"),
    ("/bilgisayar/bilgisayar-bilesenleri/sogutucu-ve-fan", "Soğutucu & Fan"),
    ("/bilgisayar/bilgisayar-bilesenleri/ses-karti", "Ses Kartı"),
    ("/bilgisayar/bilgisayar-bilesenleri/optik-surucu", "Optik Sürücü"),
    ("/bilgisayar/yedekleme-urunleri/usb-flash-bellek", "USB Flash Bellek"),
    ("/bilgisayar/yedekleme-urunleri/tasinabilir-disk", "Taşınabilir Disk"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/cok-fonksiyonlu-yazici", "Çok Fonksiyonlu Yazıcı"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/lazer-yazici", "Lazer Yazıcı"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/murekkep-puskurtmeli-yazici", "Mürekkep Püskürtmeli Yazıcı"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/tarayici", "Tarayıcı"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/toner", "Toner"),
    ("/bilgisayar/yazici-tarayici-ve-aksesuarlari/kartus", "Kartuş"),
    ("/bilgisayar/modem-ve-ag-urunleri/access-point-router", "Access Point & Router"),
    ("/bilgisayar/modem-ve-ag-urunleri/adsl", "ADSL Modem"),
    ("/bilgisayar/modem-ve-ag-urunleri/switch-ve-hub", "Switch & Hub"),
    ("/bilgisayar/modem-ve-ag-urunleri/network-kartlari", "Network Kartı"),
    ("/bilgisayar/modem-ve-ag-urunleri/bluetooth-urunleri", "Bluetooth Ürünleri"),
    ("/bilgisayar/ofis-elektronigi/guvenlik-kamerasi", "Güvenlik Kamerası"),
    # 0814001 Audio-video equipment
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/bluetooth-kulaklik", "Bluetooth Kulaklık"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/cep-telefonu-kulaklik", "Cep Telefonu Kulaklık"),
    ("/bilgisayar/cevre-birimleri/kulaklik", "Kulaklık"),
    ("/bilgisayar/cevre-birimleri/mikrofon", "Mikrofon"),
    ("/bilgisayar/cevre-birimleri/ses-sistemleri", "Ses Sistemleri"),
    ("/televizyon-ve-ses-sistemleri/bluetooth-hoparlorler", "Bluetooth Hoparlör"),
    ("/televizyon-ve-ses-sistemleri/ses-sistemleri/uydu-hoparlor", "Hoparlör"),
    ("/televizyon-ve-ses-sistemleri/ses-sistemleri/soundbar", "Soundbar"),
    ("/televizyon-ve-ses-sistemleri/ses-sistemleri/ev-sinema-sistemleri", "Ev Sinema Sistemi"),
    ("/televizyon-ve-ses-sistemleri/ses-sistemleri/amfi", "Amfi"),
    ("/televizyon-ve-ses-sistemleri/ses-sistemleri/hi-fi-sistemler", "Hi-Fi Sistem"),
    ("/televizyon-ve-ses-sistemleri/muzik-sistemleri/mikro-sistemler", "Müzik Seti"),
    ("/televizyon-ve-ses-sistemleri/dvd-blu-ray-medya-oynatici/medya-oynatici", "Medya Oynatıcı"),
    ("/televizyon-ve-ses-sistemleri/projeksiyon-ve-aksesuarlari/projeksiyon-cihazi", "Projeksiyon Cihazı"),
    ("/fotograf-ve-kamera/fotograf-makinesi/dslr-fotograf-makinesi", "DSLR Fotoğraf Makinesi"),
    ("/fotograf-ve-kamera/fotograf-makinesi/aynasiz-fotograf-makinesi", "Aynasız Fotoğraf Makinesi"),
    ("/fotograf-ve-kamera/fotograf-makinesi/kompakt-fotograf-makinesi", "Kompakt Fotoğraf Makinesi"),
    ("/fotograf-ve-kamera/fotograf-makinesi/sipsak-fotograf-makinesi", "Şipşak Fotoğraf Makinesi"),
    ("/fotograf-ve-kamera/video-kamera", "Video Kamera"),
    ("/fotograf-ve-kamera/lens-objektif-filtre/lens-objektif", "Lens & Objektif"),
    # 0814007 Television
    ("/televizyon-ve-ses-sistemleri/televizyon/led-tv", "LED TV"),
    ("/televizyon-ve-ses-sistemleri/televizyon/monitor-tv", "Monitör TV"),
    # 0819103 Other communication devices
    ("/telefon-ve-aksesuarlari/giyilebilir-teknoloji/akilli-saat", "Akıllı Saat"),
    ("/telefon-ve-aksesuarlari/giyilebilir-teknoloji/akilli-bileklik", "Akıllı Bileklik"),
    ("/telefon-ve-aksesuarlari/giyilebilir-teknoloji/akilli-takip", "Akıllı Takip Cihazı"),
    ("/telefon-ve-aksesuarlari/giyilebilir-teknoloji/akilli-gozluk", "Akıllı Gözlük"),
    ("/telefon-ve-aksesuarlari/telsiz-ve-masaustu-telefon/el-telsizi", "El Telsizi"),
    ("/telefon-ve-aksesuarlari/telsiz-ve-masaustu-telefon/dect-telefon", "DECT Telefon"),
    ("/telefon-ve-aksesuarlari/telsiz-ve-masaustu-telefon/ip-telefon", "IP Telefon"),
    ("/telefon-ve-aksesuarlari/telsiz-ve-masaustu-telefon/masa-ve-duvar-telefonu", "Masaüstü Telefon"),
    # 0819201 Information and communication accessories
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/cep-telefonu-kiliflari", "Cep Telefonu Kılıfı"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/ekran-koruyucu", "Ekran Koruyucu"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/kablo", "Kablo"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/sarj-cihazi", "Şarj Cihazı"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/tasinabilir-sarj-cihazi", "Taşınabilir Şarj (Powerbank)"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/hafiza-karti", "Hafıza Kartı"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/cevirici-ve-donusturucu", "Çevirici & Dönüştürücü"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/telefon-askisi", "Telefon Askısı"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/kalem", "Telefon Kalemi"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/arac-kiti", "Araç Kiti"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/gimbal", "Gimbal"),
    ("/telefon-ve-aksesuarlari/cep-telefonu-aksesuarlari/dock", "Dock"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/kablolar", "Bilgisayar Kabloları"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/adaptor-ve-cevirici", "Adaptör & Çevirici"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/usb-aksesuarlari", "USB Aksesuarları"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/klavye-ve-aksesuarlari", "Klavye Aksesuarları"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/kalem-stylus", "Kalem & Stylus"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/ipad-tablet-ekran-koruyucusu", "Tablet Ekran Koruyucu"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/canta-kilif-aski", "Tablet Kılıf & Çanta"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/monitor-kolu-standlari", "Monitör Kolu & Standı"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/laptop-sogutucu", "Laptop Soğutucu"),
    ("/bilgisayar/aksesuar-ve-yedek-parca/dizustu-bilgisayar-stand", "Dizüstü Bilgisayar Standı"),
    ("/bilgisayar/cevre-birimleri/mouse-pad", "Mouse Pad"),
    ("/televizyon-ve-ses-sistemleri/televizyon-aksesuarlari/uzaktan-kumanda", "Uzaktan Kumanda"),
    ("/televizyon-ve-ses-sistemleri/televizyon-aksesuarlari/tv-kablolari", "TV Kabloları"),
    ("/televizyon-ve-ses-sistemleri/televizyon-aksesuarlari/aski-aparati", "TV Askı Aparatı"),
    ("/televizyon-ve-ses-sistemleri/televizyon-aksesuarlari/coklayici-ve-dagitici", "Çoklayıcı & Dağıtıcı"),
    ("/televizyon-ve-ses-sistemleri/pil/sarj-edilebilen-pil", "Şarj Edilebilen Pil"),
    ("/televizyon-ve-ses-sistemleri/pil/aa-pil", "AA Pil"),
    ("/televizyon-ve-ses-sistemleri/pil/aaa-pil", "AAA Pil"),
)

# Level-2 electronics roots for --full-tree: (url, label).
TECH_ROOTS: tuple[tuple[str, str], ...] = (
    ("/telefon-ve-aksesuarlari", "Telefon & Aksesuarları"),
    ("/bilgisayar", "Bilgisayar"),
    ("/televizyon-ve-ses-sistemleri", "Televizyon & Ses Sistemleri"),
    ("/fotograf-ve-kamera", "Fotoğraf & Kamera"),
)
# Branches that only feed non-08 items (white goods, small appliances, consoles, stationery).
NON_TECH_ROOTS: tuple[tuple[str, str], ...] = (
    ("/elektrikli-ev-aletleri", "Elektrikli Ev Aletleri"),
    ("/beyaz-esya", "Beyaz Eşya"),
    ("/video-oyun-konsol", "Video Oyun & Konsol"),
    ("/kirtasiye-ve-ofis", "Kırtasiye & Ofis"),
)

# Sorts swept inside one flat-price block (all but the cursor's own order).
TIE_SORTS = tuple(key for key in SORTS if key != "PRICE_LOW")

log = logging.getLogger("n11")

_WINDOW_MODEL = re.compile(r"<script>\s*window\.model\s*=\s*")
_NON_NUMERIC = re.compile(r"[^0-9.,]")


def parse_money(value) -> float:
    """``"24.809,50 TL"`` / ``24809.5`` -> ``24809.5``; anything unusable -> ``0.0``."""
    if isinstance(value, (int, float)):
        return float(value)
    if not isinstance(value, str):
        return 0.0
    text = _NON_NUMERIC.sub("", value)
    if not text:
        return 0.0
    if "," in text:  # Turkish: '.' thousands, ',' decimals
        text = text.replace(".", "").replace(",", ".")
    elif text.count(".") > 1 or (text.count(".") == 1 and len(text.split(".")[1]) == 3):
        text = text.replace(".", "")  # "24.809" / "1.234.567" are thousands, not decimals
    try:
        return float(text)
    except ValueError:
        return 0.0


def price_filter(value: float) -> str:
    """Render a ``minp``/``maxp`` bound without scientific notation or a trailing ``.0``."""
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def model_of(html: str) -> dict:
    """The ``window.model`` JSON every n11 page embeds (``mwebAuth`` lives in it)."""
    match = _WINDOW_MODEL.search(html or "")
    if not match:
        raise ValueError("window.model not found — n11 changed its page shell")
    end = html.find("</script>", match.end())
    return json.loads(html[match.end() : end])


class AsyncRateLimiter:
    """Global pacing: one request slot per ``1/rate`` seconds, shared by every worker."""

    def __init__(self, rate: float):
        self.interval = 1.0 / rate if rate and rate > 0 else 0.0
        self._lock = asyncio.Lock()
        self._next_slot = 0.0

    async def wait(self) -> None:
        if not self.interval:
            return
        async with self._lock:
            slot = max(time.monotonic(), self._next_slot)
            self._next_slot = slot + self.interval
        delay = slot - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)


class SessionPool:
    """``workers`` independent AsyncSessions; acquiring one is what limits concurrency."""

    def __init__(self, workers: int):
        self._sessions = [AsyncSession(impersonate="chrome", headers=BASE_HEADERS) for _ in range(workers)]
        self._free: asyncio.Queue[AsyncSession] = asyncio.Queue()
        for session in self._sessions:
            self._free.put_nowait(session)

    async def acquire(self) -> AsyncSession:
        return await self._free.get()

    def release(self, session: AsyncSession) -> None:
        self._free.put_nowait(session)

    async def close(self) -> None:
        for session in self._sessions:
            try:
                await session.close()
            except Exception:  # already closed / loop shutting down
                pass


class AsyncN11Api:
    """JSON client for the n11 mobile API (one AsyncSession per worker)."""

    def __init__(
        self,
        workers: int = DEFAULT_WORKERS,
        rate_limit: float = DEFAULT_RATE_LIMIT,
        timeout: float = 45.0,
        retries: int = 4,
        ban_sleep: float = DEFAULT_BAN_SLEEP,
        auth: str = "",
    ):
        self.timeout = timeout
        self.retries = retries
        self.ban_sleep = ban_sleep
        self.pool = SessionPool(workers)
        self.limiter = AsyncRateLimiter(rate_limit)
        self.auth = auth
        self.requests_made = 0
        self.status_counts: dict[int | str, int] = {}
        self.latencies: list[float] = []
        self._gate_until = 0.0
        self._gate_lock = asyncio.Lock()

    async def close(self) -> None:
        await self.pool.close()

    def snapshot(self) -> dict:
        latencies = sorted(self.latencies[-2000:])
        return {
            "requests": self.requests_made,
            "status": dict(self.status_counts),
            "p95_ms": round(latencies[int(0.95 * (len(latencies) - 1))] * 1000) if latencies else 0,
        }

    def _record(self, status: int | str, elapsed: float) -> None:
        self.requests_made += 1
        self.status_counts[status] = self.status_counts.get(status, 0) + 1
        self.latencies.append(elapsed)

    async def _cool_down(self, seconds: float) -> None:
        """Cloudflare blocks the whole IP, so every worker has to stop, not just the one that saw 429."""
        async with self._gate_lock:
            self._gate_until = max(self._gate_until, time.monotonic() + seconds)
        log.warning("Blocked by n11/Cloudflare — pausing all workers for %.0f s", seconds)

    async def _pass_gate(self) -> None:
        while True:
            delay = self._gate_until - time.monotonic()
            if delay <= 0:
                return
            await asyncio.sleep(min(delay, 5.0))

    async def warmup(self) -> str:
        """Fetch the ``mwebAuth`` header from the homepage's ``window.model``."""
        if self.auth:
            return self.auth
        await self._pass_gate()
        session = await self.pool.acquire()
        started = time.monotonic()
        try:
            response = await session.get(HOME_URL, timeout=self.timeout)
        finally:
            self.pool.release(session)
        self._record(response.status_code, time.monotonic() - started)
        if response.status_code != 200:
            raise RuntimeError(f"warm-up failed: HTTP {response.status_code}")
        self.auth = str(model_of(response.text).get("mwebAuth") or "")
        if not self.auth:
            raise RuntimeError("warm-up found no mwebAuth in window.model")
        log.info("Authorisation header acquired from window.model")
        return self.auth

    async def get(self, params: dict) -> dict | None:
        """One API answer, or ``None`` when n11 refuses (bad filter, unknown node, blocked)."""
        if not self.auth:
            await self.warmup()
        for attempt in range(self.retries):
            await self._pass_gate()
            await self.limiter.wait()
            headers = {"Accept": "application/json", "Authorization": self.auth, "Origin": HOME_URL}
            session = await self.pool.acquire()
            started = time.monotonic()
            try:
                response = await session.get(API_URL + SEARCH_PATH, params=params, headers=headers, timeout=self.timeout)
            except Exception as exc:  # network / TLS / timeout
                self.pool.release(session)
                self._record("error", time.monotonic() - started)
                if attempt == self.retries - 1:
                    log.warning("search %s failed: %s", params.get("categoryUrl"), exc)
                    return None
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            self.pool.release(session)
            self._record(response.status_code, time.monotonic() - started)

            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError:
                    log.warning("search returned non-JSON (%d bytes)", len(response.content))
                    return None
            if response.status_code == 401:
                # The rotating api_random/api_hash expired: fetch a fresh one and retry.
                log.info("HTTP 401 — refreshing the authorisation header")
                self.auth = ""
                await self.warmup()
                continue
            if response.status_code in (429, 403):
                await self._cool_down(min(self.ban_sleep * (attempt + 1), 180.0))
                if attempt == self.retries - 1:
                    log.warning("still blocked (HTTP %d) after %d tries — skipping this page",
                                response.status_code, self.retries)
                continue
            if response.status_code == 400:
                # SEARCH_FILTER_REQUIRED for container categories / bad price bound: not retryable.
                log.warning("HTTP 400 for %s: %s", params.get("categoryUrl"), response.text[:200])
                return None
            if attempt == self.retries - 1:
                log.warning("search %s -> %d after %d tries", params.get("categoryUrl"), response.status_code, self.retries)
                return None
            await asyncio.sleep(2.0 * (attempt + 1))
        return None

    async def search(
        self,
        category_url: str,
        page: int = 1,
        sort: str | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        with_product: bool = True,
    ) -> dict | None:
        params: dict = {"categoryUrl": category_url, "pg": page}
        if with_product:
            params["withProduct"] = "true"
        if sort:
            params["srt"] = sort
        if min_price is not None:
            params["minp"] = price_filter(min_price)
        if max_price is not None:
            params["maxp"] = price_filter(max_price)
        return await self.get(params)


def items_of(payload: dict | None) -> list[dict]:
    return list((payload or {}).get("productListingItems") or [])


def children_of(payload: dict | None) -> list[tuple[str, str, bool, int]]:
    """``(url, label, has_child, count)`` for every child category of one node."""
    out: list[tuple[str, str, bool, int]] = []
    for entry in (payload or {}).get("categories") or []:
        dto = entry.get("categoryDTO") or {}
        url = dto.get("seoUrl") or ""
        if not url:
            continue
        out.append((url, (dto.get("name") or url).strip(), bool(dto.get("hasChild")), int(entry.get("totalCount") or 0)))
    return out


def total_of(payload: dict | None) -> int:
    return int(((payload or {}).get("pagination") or {}).get("totalCount") or 0)


def product_row(item: dict, leaf_label: str) -> dict | None:
    """One CSV row for one API listing, or ``None`` when it carries no usable price."""
    name = (item.get("title") or "").strip()
    price = round(parse_money(item.get("displayPrice")), 2)
    if not name or price <= 0:
        return None
    regular = round(parse_money(item.get("oldPrice")), 2)
    if regular < price:
        regular = price
    discount_rate = round((regular - price) / regular * 100, 1) if regular > price else 0

    path_names = [str(part).strip() for part in item.get("categoryNames") or []]
    path_names = [part for part in path_names if part]
    site_category = (item.get("categoryName") or leaf_label or "").strip()
    url = item.get("url") or ""
    if url.startswith("/"):
        url = HOME_URL.rstrip("/") + url

    return tuik08.with_category(
        name,
        price,
        CLOTHING_CODES.get(leaf_label) or tuik08.classify(name, site_category or leaf_label),
        site_category=site_category,
        site_category_path=" > ".join(path_names) or site_category,
        regular_price=regular,
        discount_rate=discount_rate,
        product_id=item.get("id") or "",
        url=url,
    )


class RowStore:
    """Collected rows: de-duplicated by listing id, kept in memory (then sorted) or streamed."""

    FLUSH_EVERY = 5000

    def __init__(self, path: Path | None, stream: bool = False):
        self.path = path
        self.stream = stream
        self._rows: dict[str, dict] = {}
        self._seen: set[str] = set()
        self._handle = None
        self._writer = None
        self._pending = 0
        self.count = 0
        self.by_item: dict[str, int] = {}

    def __len__(self) -> int:
        return self.count

    def add(self, row: dict) -> bool:
        key = str(row["product_id"] or row["url"])
        if key in self._seen:
            return False
        self._seen.add(key)
        self.count += 1
        code = row["sub_category_number"]
        self.by_item[code] = self.by_item.get(code, 0) + 1
        if not self.stream:
            self._rows[key] = row
            return True
        if self._writer is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._handle = self.path.open("w", encoding="utf-8-sig", newline="")
            self._writer = csv.DictWriter(self._handle, fieldnames=COLUMNS, extrasaction="ignore")
            self._writer.writeheader()
        self._writer.writerow(row)
        self._pending += 1
        if self._pending >= self.FLUSH_EVERY:
            self._handle.flush()
            self._pending = 0
        return True

    def finish(self) -> None:
        if self.stream:
            if self._handle is not None:
                self._handle.close()
                self._handle = None
            return
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = sorted(self._rows.values(), key=lambda row: (row["sub_category_number"], row["product_name"]))
        with self.path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(ordered)
        self._rows.clear()


def collect(payload: dict | None, leaf_label: str, store: RowStore) -> list[dict]:
    """Add one page of listings to ``store``; returns the raw items (the price cursor needs them)."""
    items = items_of(payload)
    for item in items:
        row = product_row(item, leaf_label)
        if row is not None:
            store.add(row)
    return items


async def tagged(meta: dict, coro):
    """Run ``coro`` and return ``(meta, result)`` so async results can be matched to their task."""
    return meta, await coro


async def discover_tree(api: AsyncN11Api, roots: tuple[tuple[str, str], ...]) -> dict[str, dict]:
    """Breadth-first walk of the category tree; returns ``url -> node`` for the whole subtree."""
    nodes: dict[str, dict] = {}
    frontier = [(url, label) for url, label in roots if url]
    while frontier:
        log.info("Discovering %d categor(y/ies) ...", len(frontier))
        payloads = await asyncio.gather(*[api.search(url, page=1, with_product=False) for url, _ in frontier])
        next_frontier: list[tuple[str, str]] = []
        for (url, label), payload in zip(frontier, payloads):
            if payload is None:
                log.warning("Category unreadable, skipped: %s", url)
                continue
            children = children_of(payload)
            nodes[url] = {
                "label": label,
                "count": total_of(payload),
                "children": [child_url for child_url, _, _, _ in children],
            }
            next_frontier.extend((child_url, child_label) for child_url, child_label, _, _ in children)
        frontier = [entry for entry in dict.fromkeys(next_frontier) if entry[0] not in nodes]
    return nodes


def leaves_of(nodes: dict[str, dict]) -> list[tuple[str, str, int]]:
    return [
        (url, node["label"], node["count"])
        for url, node in nodes.items()
        if not node["children"] and node["count"] > 0
    ]


async def fetch_band(
    api: AsyncN11Api,
    leaf_url: str,
    leaf_label: str,
    store: RowStore,
    low: float | None,
    high: float | None,
    total: int,
    stop,
) -> int:
    """Read every page of one band (``total`` <= 1.000), pages in flight together."""
    pages = min(MAX_PAGE, math.ceil(total / PAGE_SIZE))
    for start in range(1, pages + 1, FILL_BATCH):
        if stop():
            break
        numbers = list(range(start, min(start + FILL_BATCH, pages + 1)))
        payloads = await asyncio.gather(
            *[api.search(leaf_url, page=page, min_price=low, max_price=high) for page in numbers]
        )
        for payload in payloads:
            collect(payload, leaf_label, store)
    return pages


async def sweep_flat_price(
    api: AsyncN11Api,
    leaf_url: str,
    leaf_label: str,
    store: RowStore,
    low: float | None,
    high: float | None,
    total: int,
    stop,
) -> int:
    """A band that cannot be split any further: page it under the six sort orders until nothing is new.

    One price point exposes 1.000 listings per sort, so ``ceil(total / 1.000) + 1`` sorts are enough;
    the sweeps stop as soon as a whole sort order adds no new listing.
    """
    collected = 0
    for sort in SORTS:
        added = 0
        for start in range(1, MAX_PAGE + 1, FILL_BATCH):
            if stop():
                return collected
            numbers = list(range(start, min(start + FILL_BATCH, MAX_PAGE + 1)))
            payloads = await asyncio.gather(*[
                api.search(leaf_url, page=page, sort=sort, min_price=low, max_price=high) for page in numbers
            ])
            if not any(items_of(payload) for payload in payloads):
                break
            for payload in payloads:
                for item in items_of(payload):
                    row = product_row(item, leaf_label)
                    if row is not None and store.add(row):
                        added += 1
        collected += added
        if added == 0 or collected >= total:
            break
    return collected


async def crawl_leaf_exhaustive(
    api: AsyncN11Api,
    leaf_url: str,
    leaf_label: str,
    store: RowStore,
    stop,
) -> None:
    """Exact enumeration of one leaf by bisecting it into 1.000-listing price bands.

    The price *cursor* used until 2026-11-28 (advance ``minp`` to the last price read) looked right on
    electronics but lost half of a real clothing leaf (kadın gömlek: 7.743 of 15.827 listings, 49 %),
    because ``srt=PRICE_LOW`` is not monotonic — page 50 is not the 1.000 cheapest items, so every
    window silently dropped the items that sorting noise pushed behind the cap. ``minp``/``maxp`` are
    real filters, so splitting on them is exact: probe a band, read it whole when it fits 50 pages,
    otherwise split it at its median price and recurse. Pages are fetched together, so the run is
    paced by ``--rate-limit`` instead of by latency (the old loop was sequential: 1,0 req/s measured).
    """
    bands: list[tuple[float | None, float | None]] = [(None, None)]
    split_probes = 0
    flat_blocks = 0
    while bands and not stop():
        payloads = await asyncio.gather(*[
            api.search(leaf_url, page=1, min_price=low, max_price=high) for low, high in bands
        ])
        to_read: list[tuple[float | None, float | None, int]] = []
        to_split: list[tuple[float | None, float | None, int]] = []
        for (low, high), payload in zip(bands, payloads):
            if payload is None:
                continue
            total = total_of(payload)
            if total <= 0:
                continue
            (to_read if total <= QUERY_CAP else to_split).append((low, high, total))
        bands = []

        if to_split:
            # The item in the middle of the band gives the split price; that page is data too.
            split_probes += len(to_split)
            middles = await asyncio.gather(*[
                api.search(
                    leaf_url,
                    page=max(1, min(MAX_PAGE, (total // 2) // PAGE_SIZE + 1)),
                    sort="PRICE_LOW",
                    min_price=low,
                    max_price=high,
                )
                for low, high, total in to_split
            ])
            for (low, high, total), payload in zip(to_split, middles):
                items = collect(payload, leaf_label, store)
                prices = [parse_money(item.get("displayPrice")) for item in items]
                prices = [price for price in prices if price > 0]
                if not prices:
                    continue
                middle = round(prices[len(prices) // 2], 2)
                if (low is not None and middle <= low) or (high is not None and middle >= high):
                    flat_blocks += 1
                    log.info("%s: [%s-%s] %d listing(s) at one price, sweeping sorts", leaf_url, low, high, total)
                    await sweep_flat_price(api, leaf_url, leaf_label, store, low, high, total, stop)
                    continue
                bands.append((low, middle))
                bands.append((round(middle + 0.01, 2), high))

        for low, high, total in to_read:
            if stop():
                break
            await fetch_band(api, leaf_url, leaf_label, store, low, high, total, stop)

        if to_read or to_split:
            stats = api.snapshot()
            log.info(
                "%s: %d band(s) read, %d to split, %d queued · %d req · %d rows",
                leaf_url, len(to_read), len(to_split), len(bands), stats["requests"], len(store),
            )
    if split_probes or flat_blocks:
        log.debug("%s: %d split probe(s), %d flat block(s)", leaf_url, split_probes, flat_blocks)



async def crawl(api: AsyncN11Api, leaves: list[tuple[str, str, int]], args: argparse.Namespace, store: RowStore) -> None:
    started = time.monotonic()
    deadline = started + args.max_minutes * 60 if args.max_minutes > 0 else None
    exhaustive = args.max_pages <= 0
    pages_budget = MAX_PAGE if exhaustive else max(1, args.max_pages)

    def stop() -> str | None:
        if args.limit and len(store) >= args.limit:
            return f"row limit {args.limit}"
        if deadline and time.monotonic() > deadline:
            return f"time budget {args.max_minutes} min"
        return None

    def progress(label: str) -> None:
        stats = api.snapshot()
        elapsed = time.monotonic() - started
        log.info(
            "[%s %.1f min] %d req (%.1f/s) %s p95 %d ms · %d rows",
            label,
            elapsed / 60,
            stats["requests"],
            stats["requests"] / elapsed if elapsed else 0,
            " ".join(f"{code}x{n}" for code, n in sorted(stats["status"].items(), key=lambda kv: str(kv[0]))),
            stats["p95_ms"],
            len(store),
        )

    if exhaustive:
        log.info("Exhaustive mode: price cursor (%s) over %d leaf categor(y/ies).", "PRICE_LOW", len(leaves))
        for index, (url, label, count) in enumerate(leaves, start=1):
            reason = stop()
            if reason:
                log.info("Stopping: %s", reason)
                break
            log.info("[%d/%d] %s (%d listed)", index, len(leaves), url, count)
            await crawl_leaf_exhaustive(api, url, label, store, stop)
            if index % 10 == 0:
                progress("cursor")
        progress("done")
        return

    # 1) probe page 1 of every (leaf, sort): it is data and its pagination.totalCount plans the rest
    probe_specs = [
        {"url": url, "label": label, "sort": sort, "page": 1}
        for url, label, _ in leaves
        for sort in args.sorts
    ]
    log.info("Probing %d (leaf, sort) pair(s) with %d worker(s) ...", len(probe_specs), args.workers)
    plan: list[dict] = []
    tasks = [asyncio.create_task(tagged(spec, api.search(spec["url"], page=1, sort=spec["sort"]))) for spec in probe_specs]
    for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="probe", disable=args.quiet):
        spec, payload = await coro
        collect(payload, spec["label"], store)
        if stop():
            for task in tasks:
                task.cancel()
            break
        total = total_of(payload)
        pages = min(pages_budget, math.ceil(total / PAGE_SIZE)) if total else 0
        plan.extend({**spec, "page": page} for page in range(2, pages + 1))
    progress("probe")

    # 2) fill the planned pages in batches so limits and Ctrl-C stay responsive
    if plan and not stop():
        log.info("Fetching %d extra page(s) ...", len(plan))
        next_progress = time.monotonic() + PROGRESS_EVERY
        for start in range(0, len(plan), FILL_BATCH):
            if stop():
                break
            batch = plan[start : start + FILL_BATCH]
            tasks = [
                asyncio.create_task(tagged(task, api.search(task["url"], page=task["page"], sort=task["sort"])))
                for task in batch
            ]
            for coro in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="pages", unit="page", disable=args.quiet):
                task_meta, payload = await coro
                collect(payload, task_meta["label"], store)
                if stop():
                    for task in tasks:
                        task.cancel()
                    break
                if time.monotonic() >= next_progress:
                    progress("pages")
                    next_progress = time.monotonic() + PROGRESS_EVERY
    progress("done")


def plan_leaves(args: argparse.Namespace) -> tuple[list[tuple[str, str, int]], bool]:
    """The leaf plan for this run; the flag says whether the roots still have to be walked."""
    if args.category:
        # A leading slash is optional: Git Bash rewrites "/foo" into a Windows path before Python sees it.
        urls = ["/" + url.strip().lstrip("/") for url in args.category]
        return [(url, args.category_label or url.rsplit("/", 1)[-1], 0) for url in urls], False
    if args.clothing:
        return [(url, url, 0) for url in CLOTHING_CODES], False
    if not args.full_tree:
        return [(url, label, 0) for url, label in TUIK08_LEAVES], False
    roots = TECH_ROOTS if args.tech_only else TECH_ROOTS + NON_TECH_ROOTS
    return [(url, label, 0) for url, label in roots], True


def _pick_spread(group: list[dict], n: int, rng) -> list[dict]:
    """n listings from group: one random pick from each of n equal-count price slices."""
    group = sorted(group, key=lambda r: float(r["price"]))
    n = min(n, len(group))
    return [rng.choice(group[k * len(group) // n : (k + 1) * len(group) // n]) for k in range(n)]


def load_panel() -> list[dict]:
    with PANEL_PATH.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["entry_date"] = row.get("entry_date") or "2026-12-05"
        row["status"] = row.get("status") or "active"
        row["retired_date"] = row.get("retired_date") or ""
    return rows


def save_panel(rows: list[dict]) -> None:
    with PANEL_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PANEL_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_pool(path: Path | None) -> dict[str, list[dict]]:
    """Candidate listings per item code: the newest *_full.csv full crawl (or --pool)."""
    if path is None:
        found = sorted(CLOTHING_OUTPUT_DIR.glob("n11_*_full.csv"))
        if not found:
            return {}
        path = found[-1]
    with path.expanduser().open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    pool: dict[str, list[dict]] = {}
    for row in rows:
        pool.setdefault(row["sub_category_number"], []).append(row)
    log.info("Pool %s: %d listings, %d item codes", path.name, len(rows), len(pool))
    return pool


def _entry(row: dict, today: str) -> dict:
    return {"product_id": row["product_id"], "sub_category_number": row["sub_category_number"],
            "price_at_entry": row["price"], "url": row["url"], "product_name": row["product_name"],
            "entry_date": today, "status": "active", "retired_date": ""}


def build_panel(args: argparse.Namespace) -> int:
    """Pick a fixed clothing panel from a full crawl CSV: --per-code products per item code,
    one per price slice (seeded, so the same CSV gives the same panel). No network.

    Also writes the CSV's day-0 rows of the panel as the dated daily file."""
    import random

    source = args.build_panel.expanduser()
    stamp = re.search(r"\d{4}-\d{2}-\d{2}", source.name)
    day = stamp.group(0) if stamp else date.today().isoformat()
    with source.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    by_code: dict[str, list[dict]] = {}
    for row in rows:
        by_code.setdefault(row["sub_category_number"], []).append(row)
    rng = random.Random(20261205)
    picked: list[dict] = []
    for code, group in sorted(by_code.items()):
        chosen = _pick_spread(group, args.per_code, rng)
        picked.extend(chosen)
        log.info("  %s: %d of %d listings", code, len(chosen), len(group))
    PANEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_panel([_entry(r, day) for r in picked])
    output = CLOTHING_OUTPUT_DIR / f"n11_{day}.csv"
    store = RowStore(output)
    for r in picked:
        store.add({k: r.get(k, "") for k in COLUMNS})
    store.finish()
    log.info("Panel: %d products -> %s ; day-0 rows -> %s", len(picked), PANEL_PATH.name, output)
    return 0


async def run_panel(api: AsyncN11Api, args: argparse.Namespace, store: RowStore) -> tuple[int, list[dict]]:
    """Daily panel run: top up to --per-code products per item, re-fetch every active product by id
    (q=<id>, one request each), retire products n11 no longer lists and replace each with the
    nearest-priced unused listing of the same item. Returns (found, missing/failed)."""
    import random

    today = date.today().isoformat()
    panel = load_panel()
    in_panel = {r["product_id"] for r in panel}
    pool = load_pool(args.pool)
    rng = random.Random(int(today.replace("-", "")))

    # 1) top-up: new members enter today with their price of today as the base
    for code in sorted({r["sub_category_number"] for r in panel}):
        active = sum(1 for r in panel if r["sub_category_number"] == code and r["status"] == "active")
        need = args.per_code - active
        if need <= 0 or code not in pool:
            continue
        free = [r for r in pool[code] if r["product_id"] not in in_panel]
        for row in _pick_spread(free, need, rng):
            panel.append(_entry(row, today))
            in_panel.add(row["product_id"])
        log.info("  top-up %s: %d -> %d active", code, active, min(args.per_code, active + len(free)))

    deadline = time.monotonic() + args.max_minutes * 60 if args.max_minutes > 0 else None
    found = 0
    failed: list[dict] = []

    async def lookup(entry: dict) -> bool | None:
        """True found (row stored), False n11 does not list it, None blocked/failed/out of time."""
        nonlocal found
        if deadline and time.monotonic() > deadline:
            return None
        payload = await api.get({"q": entry["product_id"], "withProduct": "true", "pg": 1})
        if payload is None:
            return None
        for item in items_of(payload):
            if str(item.get("id")) == entry["product_id"]:
                row = product_row(item, "")
                if row is None:
                    return False
                row["sub_category_number"] = entry["sub_category_number"]
                row["category_number"] = tuik08.category_number(entry["sub_category_number"])
                store.add(row)
                found += 1
                if entry["entry_date"] == today:
                    entry["price_at_entry"] = row["price"]
                return True
        return False

    missing: list[dict] = []
    try:
        todo = [r for r in panel if r["status"] == "active"]
        for attempt in (1, 2):
            failed.clear()
            for start in range(0, len(todo), 200):
                results = await asyncio.gather(*[lookup(e) for e in todo[start : start + 200]])
                for entry, ok in zip(todo[start : start + 200], results):
                    if ok is False:
                        missing.append(entry)
                    elif ok is None:
                        failed.append(entry)
                log.info("[panel try %d] %d/%d done · %d found · %d missing · %d failed",
                         attempt, min(start + 200, len(todo)), len(todo), found, len(missing), len(failed))
            if not failed:
                break
            todo = list(failed)

        # 3) retire what n11 no longer lists, replace with the nearest-priced unused listing of the item
        replaced = 0
        for entry in missing:
            entry["status"], entry["retired_date"] = "retired", today
            price = float(entry["price_at_entry"] or 0)
            cands = sorted((r for r in pool.get(entry["sub_category_number"], []) if r["product_id"] not in in_panel),
                           key=lambda r: abs(float(r["price"]) - price))[:5]
            for cand in cands:
                new = _entry(cand, today)
                in_panel.add(cand["product_id"])
                if await lookup(new):
                    panel.append(new)
                    replaced += 1
                    break
        log.info("Retired %d, replaced %d", len(missing), replaced)
    finally:
        save_panel(panel)
    return found, missing + failed


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape n11 electronics products into the daily TÜİK 08 CSV (async curl_cffi).",
    )
    parser.add_argument(
        "--workers", type=int, default=DEFAULT_WORKERS,
        help=f"Concurrent workers = AsyncSessions in flight (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--category", action="append", metavar="URL",
        help="Category URL path to crawl, e.g. bilgisayar/dizustu-bilgisayar (repeatable; the leading "
             "slash is optional and is added back). Default: the curated TÜİK 08 leaf list",
    )
    parser.add_argument(
        "--clothing", action="store_true",
        help="TÜİK 03 preset: the men's/women's garment leaves (CLOTHING_CODES), 5 sorts, output in "
             "Datas/03_Clothing/n11/. Combine with --max-pages N and --max-minutes M",
    )
    parser.add_argument("--panel", action="store_true",
                        help="Daily clothing run: re-fetch the fixed panel (clothing_panel.csv) by product id")
    parser.add_argument("--build-panel", type=Path, default=None, metavar="FULL_CSV",
                        help="Build the clothing panel from a full --clothing crawl CSV (no network)")
    parser.add_argument("--per-code", type=int, default=180, help="Panel products per item code (default: 180)")
    parser.add_argument("--pool", type=Path, default=None, metavar="FULL_CSV",
                        help="Candidate pool for panel top-up/replacement (default: newest Datas/03_Clothing/n11/*_full.csv)")
    parser.add_argument("--category-label", default="", help="Classification hint for --category runs")
    parser.add_argument(
        "--full-tree", action="store_true",
        help="Walk the whole electronics category tree and crawl every leaf instead of the curated list",
    )
    parser.add_argument(
        "--tech-only", action="store_true",
        help="With --full-tree: skip white goods / small appliances / consoles / stationery",
    )
    parser.add_argument(
        "--sorts", default="default",
        help=f"Comma-separated listing orders or 'all' (keys: {', '.join(SORTS)}; default: "
             f"{','.join(DEFAULT_SORTS)})",
    )
    parser.add_argument(
        "--max-pages", type=int, default=DEFAULT_MAX_PAGES,
        help=f"Pages per (leaf, sort); 0 = exhaustive price-cursor crawl (default: {DEFAULT_MAX_PAGES})",
    )
    parser.add_argument(
        "--rate-limit", type=float, default=DEFAULT_RATE_LIMIT, metavar="RPS",
        help=f"Global cap on requests started per second (default: {DEFAULT_RATE_LIMIT:g}, 0 = off)",
    )
    parser.add_argument(
        "--ban-sleep", type=float, default=DEFAULT_BAN_SLEEP, metavar="SEC",
        help=f"Seconds every worker stops after a 429/403 (default: {DEFAULT_BAN_SLEEP:g})",
    )
    parser.add_argument("--auth", default="", help="Reuse a known Authorization header instead of the warm-up")
    parser.add_argument("--limit", type=int, default=0, help="Stop after roughly this many products (0 = no limit)")
    parser.add_argument(
        "--max-minutes", type=float, default=0, metavar="MIN",
        help="Stop cleanly after this many minutes and write what was collected (0 = no limit)",
    )
    parser.add_argument(
        "--stream", action="store_true",
        help="Write rows as they arrive instead of sorting at the end (needed for multi-million-row runs)",
    )
    parser.add_argument("--output", type=Path, default=None, help="CSV path override")
    parser.add_argument("--dry-run", action="store_true", help="Print the crawl plan and exit")
    parser.add_argument("--quiet", action="store_true", help="No progress bars")
    args = parser.parse_args(argv)

    if args.clothing and args.sorts in ("default", ""):
        args.sorts = CLOTHING_SORTS
    elif args.sorts in ("all", "ALL"):
        args.sorts = tuple(SORTS)
    elif args.sorts in ("default", ""):
        args.sorts = DEFAULT_SORTS
    else:
        wanted = [part.strip().upper() for part in args.sorts.split(",") if part.strip()]
        unknown = [key for key in wanted if key not in SORTS]
        if unknown:
            parser.error(f"unknown sort key(s): {', '.join(unknown)}; keys: {', '.join(SORTS)}")
        args.sorts = tuple(dict.fromkeys(wanted))
    if args.max_pages < 0:
        parser.error("--max-pages must be >= 0 (0 = exhaustive)")
    return args


async def run(args: argparse.Namespace) -> int:
    started = time.time()
    if args.build_panel:
        return build_panel(args)
    api = AsyncN11Api(
        workers=args.workers,
        rate_limit=args.rate_limit,
        ban_sleep=args.ban_sleep,
        auth=args.auth,
    )
    try:
        if args.panel:
            await api.warmup()
            output = args.output.expanduser() if args.output else CLOTHING_OUTPUT_DIR / f"n11_{date.today().isoformat()}.csv"
            store = RowStore(output)
            try:
                found, missing = await run_panel(api, args, store)
            finally:
                store.finish()
            stats = api.snapshot()
            log.info("Panel: %d found, %d missing/failed · %d requests · %s",
                     found, len(missing), stats["requests"],
                     " ".join(f"{c}x{n}" for c, n in sorted(stats["status"].items(), key=lambda kv: str(kv[0]))))
            for e in missing[:50]:
                log.info("  missing %s %s %s", e["product_id"], e["sub_category_number"], e["product_name"][:60])
            log.info("Saved %s", output)
            return 0 if found else 1
        leaves, walk = plan_leaves(args)
        if walk:
            roots = tuple((url, label) for url, label, _ in leaves)
            log.info("Walking the category tree from: %s", ", ".join(url for url, _ in roots))
            nodes = await discover_tree(api, roots)
            leaves = leaves_of(nodes)
            if not leaves:
                log.error("No crawlable leaf category found — the API format may have changed.")
                return 1
            log.info(
                "Tree: %d categories, %d leaves, %d products listed by the site.",
                len(nodes), len(leaves), sum(count for _, _, count in leaves),
            )

        if args.dry_run:
            planned = len(leaves) * len(args.sorts)
            pages = MAX_PAGE if args.max_pages <= 0 else args.max_pages
            mode = "price cursor (exhaustive)" if args.max_pages <= 0 else f"{pages} page(s) per sort"
            print(f"{len(leaves)} leaf categor(y/ies), {len(args.sorts)} sort(s), {mode}, {PAGE_SIZE} products per page")
            print(f"Requests in the first wave: {planned} probe(s) + up to {planned * (pages - 1)} page(s)")
            for url, label, count in sorted(leaves, key=lambda entry: -entry[2]):
                print(f"  {count:>9}  {url:<70} {label}")
            return 0

        if not api.auth:
            await api.warmup()

        if args.output is not None:
            output = args.output.expanduser()
        else:
            suffix = "_limit" if args.limit else ""
            output = (CLOTHING_OUTPUT_DIR if args.clothing else OUTPUT_DIR) / f"n11_{date.today().isoformat()}{suffix}.csv"

        store = RowStore(output, stream=args.stream)
        if args.stream:
            log.info("Streaming rows straight into %s (no in-memory sort)", output)
        try:
            await crawl(api, leaves, args, store)
        finally:
            store.finish()

        if not len(store):
            log.error("No product collected.")
            return 1
        in_basket = sum(count for code, count in store.by_item.items() if code != tuik08.NOT_IN_BASKET)
        log.info(
            "Products: %d unique (%d in the 08 basket, %d outside)",
            len(store), in_basket, len(store) - in_basket,
        )
        for code, count in sorted(store.by_item.items(), key=lambda item: -item[1]):
            log.info("  %-8s %6d", code, count)

        stats = api.snapshot()
        elapsed = time.time() - started
        log.info(
            "Requests: %d in %.1fs (%.1f/s avg) · %s · p95 %d ms",
            stats["requests"], elapsed,
            stats["requests"] / elapsed if elapsed else 0,
            " ".join(f"{code}x{n}" for code, n in sorted(stats["status"].items(), key=lambda kv: str(kv[0]))),
            stats["p95_ms"],
        )
        log.info("Saved %s", output)
        return 0
    finally:
        await api.close()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        log.warning("Interrupted.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
