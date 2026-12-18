"""
Beko (beko.com.tr) scraper.

beko.com.tr runs the same Arçelik Global SAP Commerce storefront as arcelik.com.tr (same robots.txt,
same card markup and prices, checked 2026-12-18 in a browser on /televizyon: 45 products). The
scraping code is shared: see ../Arcelik/arcelik_scraper.py for how it works (server-rendered
category pages ``/<slug>?page=N``; the ``/ws/v2`` JSON API is Akamai-blocked and robots-disallowed).

Only the "televizyon" and "elektronik" top-menu branches are visited (no white goods, built-in,
small home appliances, heating / cooling).

Output: InflationItems/Datas/08_Communication/Beko/beko_YYYY-MM-DD.csv
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Arcelik"))
import arcelik_scraper  # noqa: E402  (../Arcelik/arcelik_scraper.py)

BEKO = arcelik_scraper.Site(
    store="Beko",
    base_url="https://www.beko.com.tr",
    roots=["televizyon", "elektronik"],
    fallback_categories=["televizyon", "elektronik", "televizyon-aksesuarlari"],
)

if __name__ == "__main__":
    arcelik_scraper.run(BEKO)
