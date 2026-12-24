"""Trust-bundle helper for sites that omit an intermediate certificate from their TLS chain.

Some servers send only the leaf certificate (or an outdated intermediate), so normal
verification fails with "unable to get local issuer certificate". Browsers fetch the
missing intermediate from the leaf certificate's AIA `caIssuers` URL; this module does
the same without ever switching certificate verification off:

1. read the live leaf certificate (no HTTP request),
2. take the issuer URL from its AIA extension (or a known fallback URL),
3. download the intermediate,
4. verify that the intermediate is a currently valid CA signed directly by a root
   already trusted in `certifi`,
5. build a temporary PEM bundle = certifi roots + that intermediate, for the affected
   host only.

Used by the scrapers that hit such hosts (currently Diyanet and Hisar Turizm for
www.tcmb.gov.tr). The temp bundle is removed at process exit.
"""

from __future__ import annotations

import atexit
import ipaddress
import logging
import shutil
import socket
import ssl
import tempfile
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from curl_cffi import requests
from curl_cffi.requests.exceptions import RequestException

import blockwait

log = logging.getLogger("tls_intermediate")

CONNECT_TIMEOUT = 20
MAX_RETRIES = 4
RETRY_BACKOFFS = (2, 5, 15)
MAX_INTERMEDIATE_BYTES = 20_000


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


def _discover_intermediate_url(host, fallback_url):
    """Return (ca_issuers_url, leaf_cert_or_None) from the live leaf's AIA extension."""
    from cryptography import x509
    from cryptography.x509.oid import AuthorityInformationAccessOID, ExtensionOID

    try:
        leaf = _fetch_leaf_certificate(host)
    except Exception as error:
        log.warning("Could not inspect peer certificate for %s (%s); using fallback AIA URL", host, error)
        return fallback_url, None

    try:
        aia = leaf.extensions.get_extension_for_oid(ExtensionOID.AUTHORITY_INFORMATION_ACCESS).value
    except x509.ExtensionNotFound:
        return fallback_url, leaf

    for desc in aia:
        if desc.access_method == AuthorityInformationAccessOID.CA_ISSUERS and isinstance(
            desc.access_location, x509.UniformResourceIdentifier
        ):
            url = desc.access_location.value
            if _is_public_ca_url(url):
                return url, leaf

    return fallback_url, leaf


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
                if blockwait.wait(
                    f"{url}: HTTP {response.status_code}",
                    response.headers.get("Retry-After"),
                ):
                    attempt -= 1  # a block does not use up an error retry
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
            time.sleep(RETRY_BACKOFFS[min(attempt - 1, len(RETRY_BACKOFFS) - 1)])

    raise RuntimeError(f"Unexpected answer for the intermediate certificate ({url}): {last_error}")


def build_trust_bundle(host, fallback_url, prefix="tls_trust_"):
    """Path of a PEM bundle = certifi roots + the authenticated AIA intermediate."""
    import certifi
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization

    ca_url, leaf = _discover_intermediate_url(host, fallback_url)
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

    # The intermediate is only trusted when a root already trusted by certifi signed it;
    # otherwise whoever answered the download could add their own CA.
    verified_root = None
    for root in (item for item in roots if item.subject == intermediate.issuer):
        try:
            intermediate.verify_directly_issued_by(root)
        except Exception:
            continue
        verified_root = root
        break

    if verified_root is None:
        raise RuntimeError("The intermediate certificate is not signed by a certifi root; not trusting it")

    log.info(
        "Intermediate %s verified against root %s",
        intermediate.subject.rfc4514_string(),
        verified_root.subject.rfc4514_string(),
    )

    folder = Path(tempfile.mkdtemp(prefix=prefix))
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    bundle = folder / "bundle.pem"
    bundle.write_bytes(
        roots_pem + b"\n" + intermediate.public_bytes(serialization.Encoding.PEM)
    )
    return str(bundle)
