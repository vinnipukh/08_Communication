"""Arnavutköy Belediyesi sports facility and course fee scraper for TÜİK group 09.

The municipality's sports portal (spor.arnavutkoy.bel.tr, linked from www.arnavutkoy.bel.tr
"Spor Faaliyetleri") has one page per facility (`/tesis/<slug>`, listed on `/tesisler`).
Fee tables are static server HTML: each row is "<label> | <price> ₺", rows without a price
are group headers ("Yüzme Kursları (10 Seans)", "ÖZEL DERS TARİFELERİ (ALETLİ PİLATES)").
One facility (Vadipark Halı Sahası) gives its price in a sentence instead of a table.

Rows are mapped to two COICOP items:
    0946203 Sports training fee           (kurs eğitim seansı, ders, akademi ...)
    0946201 Payments for sports facilities (abonelik, serbest/tek kullanım seans, paket üyelik ...)
Prices include VAT (stated under each table and in the 2026 council tariff).

TLS: the server sends a new leaf certificate (issued by RapidSSL G5 TLS RSA4096 SHA384 2022
CA1) with the old RapidSSL TLS RSA CA G1 intermediate, so normal verification fails with
"unable to get local issuer certificate". A plain request is tried first; if the certificate
check fails, the missing intermediate is taken from the leaf certificate's AIA caIssuers URL,
verified against a certifi root, and added to a temporary trust bundle for this host only.

Output: InflationItems/Datas/09_Recreation/ArnavutkoyBelediyesi/arnavutkoy_YYYY-MM-DD.csv
"""

import argparse
import atexit
import csv
import ipaddress
import logging
import re
import shutil
import socket
import ssl
import sys
import tempfile
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from curl_cffi import requests
from curl_cffi.requests.exceptions import RequestException

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "Codes")))
import blockwait  # noqa: E402  (Codes/blockwait.py: gradual wait on 403/429/challenge)


HOST = "spor.arnavutkoy.bel.tr"
BASE_URL = f"https://{HOST}"
FACILITY_INDEX = f"{BASE_URL}/tesisler"

OUTPUT_DIR = (
    Path(__file__).resolve().parents[3]
    / "Datas"
    / "09_Recreation"
    / "ArnavutkoyBelediyesi"
)

TODAY = datetime.now().strftime("%Y-%m-%d")

HEADERS = {
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8"
}

# Only the four shared columns are written. Other per-product fields are used inside the run
# (deduplication, naming) but are not saved.
CSV_COLUMNS = ["product_name", "price", "category_number", "sub_category_number"]

CODE_TRAINING = "0946203"
CODE_FACILITY = "0946201"

# Applied to "<group> <item>" in Turkish lower case, in this order. "Serbest Seans Havuz Kurs
# Abonelik" and "Tek Kullanım Kurs Seans" are pool/gym use, not lessons, so the facility words
# are checked before the lesson words.
FACILITY_FIRST = re.compile(r"serbest|abone|tek kullanım")
TRAINING_PATTERN = re.compile(r"eğitim|\bders|\bkurs|akademi|\bokul|antrenör")
FACILITY_PATTERN = re.compile(r"paket|üyeli|seans|kiralama|\bkira|giriş|halı saha")

PRICE_PATTERN = re.compile(r"(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?)\s*(?:₺|TL)")
# Sentence form, e.g. "1 Saatlik Halı saha Abonelik Ücreti: 2.940.00 TL"
SENTENCE_PRICE = re.compile(r"([^.:]{3,80}?Ücreti)\s*:\s*([\d.,]+)\s*(?:₺|TL)")

REQUEST_DELAY = 2
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
CONNECT_TIMEOUT = 20
MAX_INTERMEDIATE_BYTES = 20_000
# Fallback CA-issuers URL if the leaf certificate AIA cannot be read dynamically.
FALLBACK_INTERMEDIATE_URL = "http://cacerts.digicert.com/RapidSSLG5TLSRSA4096SHA3842022CA1.crt"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


def tr_lower(text):
    return text.replace("İ", "i").replace("I", "ı").lower()


def clean(text):
    return " ".join(str(text or "").replace("\xa0", " ").split())


def parse_price(text):
    """'2.500,00 ₺' -> 2500.0, '120,00 TL' -> 120.0, '2.940.00' -> 2940.0"""
    number = clean(text).replace("₺", "").replace("TL", "").strip()
    if not re.fullmatch(r"[\d.,]+", number):
        return None
    # The last separator followed by exactly two digits is the decimal mark.
    match = re.fullmatch(r"([\d.,]*?)[.,](\d{2})", number)
    if match:
        whole, decimals = match.group(1), match.group(2)
    else:
        whole, decimals = number, "00"
    whole = whole.replace(".", "").replace(",", "")
    try:
        return float(f"{whole or 0}.{decimals}")
    except ValueError:
        return None


def classify(group, item):
    text = tr_lower(f"{group} {item}")
    if FACILITY_FIRST.search(text):
        return CODE_FACILITY
    if TRAINING_PATTERN.search(text):
        return CODE_TRAINING
    if FACILITY_PATTERN.search(text):
        return CODE_FACILITY
    return None


def is_certificate_error(error):
    text = str(error).lower()
    return "certificate" in text or "ssl" in text or "(60)" in text


def _is_public_ca_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return False
    if host == "localhost" or host.endswith((".local", ".internal")):
        return False
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return True
    return False


def _fetch_leaf_certificate(host):
    """Read the peer leaf certificate; no HTTP request and no trust decision here."""
    from cryptography import x509

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, 443), timeout=CONNECT_TIMEOUT) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls_sock:
            der = tls_sock.getpeercert(binary_form=True)
    return x509.load_der_x509_certificate(der)


def _discover_intermediate_url(host):
    """Return (ca_issuers_url, leaf_cert_or_None) from the live leaf's AIA extension."""
    from cryptography import x509
    from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID

    try:
        leaf = _fetch_leaf_certificate(host)
    except Exception as error:
        logging.warning(f"Could not inspect peer certificate for {host} ({error}); using fallback AIA URL")
        return FALLBACK_INTERMEDIATE_URL, None

    try:
        aia = leaf.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
    except x509.ExtensionNotFound:
        return FALLBACK_INTERMEDIATE_URL, leaf

    for desc in aia:
        if desc.access_method == AuthorityInformationAccessOID.CA_ISSUERS and isinstance(
            desc.access_location, x509.UniformResourceIdentifier
        ):
            url = desc.access_location.value
            if _is_public_ca_url(url):
                return url, leaf

    return FALLBACK_INTERMEDIATE_URL, leaf


def _download_intermediate_bytes(url):
    """Download the CA intermediate certificate with Chrome TLS impersonation and retries."""
    if not _is_public_ca_url(url):
        raise RuntimeError(f"Refusing to fetch an intermediate certificate from {url}")

    last_error = None
    attempt = 0
    while attempt < MAX_RETRIES:
        attempt += 1
        try:
            response = requests.get(
                url,
                impersonate="chrome",
                timeout=(CONNECT_TIMEOUT, 30),
                allow_redirects=False,
            )
            if blockwait.is_block(response.status_code):
                if blockwait.wait(f"{url}: HTTP {response.status_code}", response.headers.get("Retry-After")):
                    attempt -= 1
                    continue
                raise RuntimeError(
                    f"Unexpected answer for the intermediate certificate ({url}): "
                    f"blocked (HTTP {response.status_code})"
                )
            if response.status_code == 200 and 0 < len(response.content) <= MAX_INTERMEDIATE_BYTES:
                blockwait.ok()
                return response.content
            last_error = f"HTTP {response.status_code}, {len(response.content)} bytes"
        except RequestException as error:
            last_error = str(error)

        if attempt < MAX_RETRIES:
            time.sleep(REQUEST_DELAY * attempt * 2)

    raise RuntimeError(f"Unexpected answer for the intermediate certificate ({url}): {last_error}")


def build_trust_bundle(host=HOST):
    """Path of a PEM bundle = certifi roots + the AIA intermediate, verified against a root."""
    import certifi
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization

    ca_url, leaf = _discover_intermediate_url(host)
    data = _download_intermediate_bytes(ca_url)
    intermediate = (
        x509.load_pem_x509_certificate(data)
        if data.startswith(b"-----")
        else x509.load_der_x509_certificate(data)
    )

    now = datetime.now(timezone.utc)
    if not intermediate.not_valid_before_utc <= now <= intermediate.not_valid_after_utc:
        raise RuntimeError("The intermediate certificate is not currently valid")

    if not intermediate.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
        raise RuntimeError("The downloaded certificate is not a CA certificate")

    if leaf is not None and leaf.issuer != intermediate.subject:
        raise RuntimeError("The downloaded intermediate does not match the server certificate issuer")

    roots_pem = Path(certifi.where()).read_bytes()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # a few roots have a non-positive serial number
        roots = x509.load_pem_x509_certificates(roots_pem)

    # Only trust the intermediate when a root already trusted by certifi signed it.
    for root in (item for item in roots if item.subject == intermediate.issuer):
        try:
            intermediate.verify_directly_issued_by(root)
        except Exception:
            continue
        logging.info(
            "Intermediate %s verified against root %s",
            intermediate.subject.rfc4514_string(),
            root.subject.rfc4514_string(),
        )
        break
    else:
        raise RuntimeError("The intermediate certificate is not signed by a certifi root; not trusting it")

    folder = Path(tempfile.mkdtemp(prefix="arnavutkoy_trust_"))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    bundle = folder / "bundle.pem"
    bundle.write_bytes(roots_pem + b"\n" + intermediate.public_bytes(serialization.Encoding.PEM))
    return str(bundle)


def fetch_html(session, url, referer):
    attempt = 0
    while attempt < MAX_RETRIES:
        attempt += 1
        try:
            response = session.get(
                url,
                headers={"Referer": referer},
                timeout=REQUEST_TIMEOUT,
                verify=session.verify,
            )
            if blockwait.blocked(response):
                if blockwait.wait(f"{url}: HTTP {response.status_code}", response.headers.get("Retry-After")):
                    attempt -= 1  # a block does not use up an error retry
                    continue
                return None
            if response.status_code == 200:
                blockwait.ok()
                return response.text
            logging.warning(f"HTTP {response.status_code} for {url} (attempt {attempt})")

        except RequestException as error:
            if session.verify is True and is_certificate_error(error):
                logging.warning(
                    "Certificate chain of %s is incomplete (%s); adding its authenticated intermediate",
                    HOST,
                    str(error).splitlines()[0][:120],
                )
                try:
                    session.verify = build_trust_bundle(HOST)
                except Exception as bundle_error:
                    logging.error(f"Could not build trust bundle for {HOST}: {bundle_error}")
                else:
                    attempt -= 1  # certificate bootstrap does not use up an error retry
                    time.sleep(REQUEST_DELAY)
                    continue
            logging.warning(f"Request failed for {url} (attempt {attempt}): {error}")

        time.sleep(REQUEST_DELAY * attempt * 2)

    return None


def facility_links(html):
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for anchor in soup.find_all("a", href=True):
        url = urljoin(BASE_URL + "/", anchor["href"]).split("#")[0]
        if re.match(rf"{re.escape(BASE_URL)}/tesis/[\w-]+$", url) and url not in links:
            links.append(url)
    return links


def facility_name(soup, url):
    title = clean(soup.title.get_text()) if soup.title else ""
    if " - " in title:
        return title.rsplit(" - ", 1)[1]
    heading = soup.find(["h1", "h2"])
    if heading and clean(heading.get_text()):
        return clean(heading.get_text())
    return url.rsplit("/", 1)[1].replace("-", " ").title()


def strip_inline_price(label):
    """'Eğitim Seansı 800.00 TL' -> 'Eğitim Seansı' (some tables repeat the price in the label)."""
    return clean(PRICE_PATTERN.sub("", label))


def table_caption(table, content, facility):
    """'Arnavutköy Spor Kompleksi Fıtness Ücret Tarifesi' above a table -> 'Fıtness'."""
    tag = table.find_previous(
        lambda t: t.name in ("p", "span", "strong", "h2", "h3", "h4", "h5")
        and "tarife" in tr_lower(t.get_text())
    )
    if tag is None or content not in tag.parents:
        return ""
    caption = clean(tag.get_text(" "))
    caption = re.sub(re.escape(facility), "", caption, flags=re.IGNORECASE)
    caption = re.sub(r"ücret tarifeleri|ücret tarifesi|Ücret Tarifeleri|Ücret Tarifesi", "", caption)
    return clean(caption)


def parse_facility(html, url):
    soup = BeautifulSoup(html, "html.parser")
    facility = facility_name(soup, url)
    content = soup.select_one(".page-content__description") or soup
    entries = []

    for table in content.find_all("table"):
        caption = table_caption(table, content, facility)
        group = ""
        for tr in table.find_all("tr"):
            cells = [clean(cell.get_text(" ")) for cell in tr.find_all(["td", "th"])]
            cells = [cell for cell in cells if cell]
            if not cells:
                continue

            price = parse_price(cells[-1]) if len(cells) >= 2 else None
            if price is None:
                # Header row of a group (or the table caption / column titles).
                if len(cells) <= 2 and not re.search(r"tarife konusu", tr_lower(cells[0])):
                    group = cells[0]
                continue

            label = strip_inline_price(" ".join(cells[:-1]))
            if price > 0 and label:
                entries.append((group or caption, label, price))

    # Prices given in a sentence outside the tables.
    for table in content.find_all("table"):
        table.decompose()
    text = clean(content.get_text(" "))
    for match in SENTENCE_PRICE.finditer(text):
        price = parse_price(match.group(2))
        if price and price > 0:
            entries.append(("", clean(match.group(1)), price))

    products = []
    for group, label, price in entries:
        code = classify(group, label)
        if code is None:
            logging.info(f"Dropped (no mapping): {facility} | {group} | {label}")
            continue
        products.append({
            "product_name": " - ".join(part for part in [
                "Arnavutköy Belediyesi", facility, group, label] if part),
            "price": f"{price:.2f}",
            "category_number": "9",
            "sub_category_number": code,
            "facility": facility,
            "group": group,
            "item": label,
            "vat_included": "true",
            "source_url": url,
        })
    return facility, products


def save_to_csv(products, output_file):
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(products)

    logging.info(f"Saved {len(products)} rows to {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Arnavutköy Belediyesi training fees (0946203) and facility fees (0946201) scraper"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Fetch only the first N facility pages (default: all); use for a bounded live run.",
    )
    parser.add_argument("--date", default=TODAY, help="Output date (default: today)")
    args = parser.parse_args()

    all_products = []
    seen = set()

    with requests.Session(impersonate="chrome") as session:
        session.headers.update(HEADERS)

        # Homepage first, then the facility list and the facility pages.
        homepage = fetch_html(session, BASE_URL + "/", BASE_URL + "/")
        blockwait.pause(REQUEST_DELAY)

        index = fetch_html(session, FACILITY_INDEX, BASE_URL + "/")
        links = facility_links(index or "") or facility_links(homepage or "")
        if not links:
            logging.error("No facility links found. Existing CSV was not overwritten.")
            sys.exit(1)
        if args.limit > 0:
            links = links[:args.limit]
        logging.info(f"{len(links)} facility pages")

        for url in links:
            blockwait.pause(REQUEST_DELAY)
            html = fetch_html(session, url, FACILITY_INDEX)
            if html is None:
                logging.error(f"Giving up on {url}")
                continue

            facility, products = parse_facility(html, url)
            logging.info(f"{facility}: {len(products)} rows")
            for product in products:
                if product["product_name"] not in seen:
                    seen.add(product["product_name"])
                    all_products.append(product)

    if not all_products:
        logging.error("No rows collected. Existing CSV was not overwritten.")
        sys.exit(1)

    save_to_csv(all_products, OUTPUT_DIR / f"arnavutkoy_{args.date}.csv")

    by_code = {}
    for product in all_products:
        by_code[product["sub_category_number"]] = by_code.get(product["sub_category_number"], 0) + 1
    logging.info(f"Scraping completed. Rows per code: {by_code}; {blockwait.summary()}")


if __name__ == "__main__":
    main()
