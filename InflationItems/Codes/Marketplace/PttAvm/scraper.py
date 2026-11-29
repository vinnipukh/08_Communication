#!/usr/bin/env python3
"""PTT AVM (pttavm.com) electronics scraper — TÜİK 08 (Bilgi ve iletişim).

Async rewrite of the JSON-only scraper: no browser, no cookie, no Cloudflare, just
``curl_cffi.AsyncSession`` against PTT AVM's own BFF (``https://bff.pttavm.com``).

Concurrency model
-----------------
``--workers`` (4, 8 or 12) is the number of ``AsyncSession`` objects in the pool, i.e. the maximum
number of requests in flight and the number of independent TLS/connection pools. A worker takes a
session, sends one request, and returns it — so the pool is the concurrency limit, there is no
extra semaphore to tune. Measured on this API: 4 workers ≈ 55-85 req/s, 8 ≈ 110-150 req/s,
12 ≈ 160-215 req/s; the endpoint never throttled us (a 30-minute run at 85 req/s: 152.686 requests,
152.686 × HTTP 200).

``--rate-limit`` is a separate global cap (requests/second, default 100) shared by every worker; it
paces requests with an ``asyncio.Lock``-reserved slot so the long-run average never exceeds it.

How it works
------------
1. **Tree.** ``/api/v1/search/facets`` returns one node's label, product count, children and its
   price bands. A breadth-first walk from the electronics roots builds the tree; only leaves are
   crawled.
2. **Budgeted** (``--max-pages`` < 50, the daily run): each leaf is split once into the site's own
   price bands and one page per band is read — cheap, spread over the price distribution.
3. **Exhaustive** (``--max-pages 0``): a query exposes at most ``size × 50`` products, so a leaf is
   walked with a **price cursor** — read the cap sorted ``price_asc``, take the highest price read
   as the next lower bound, repeat. When the cursor cannot advance (a single seller's flat-price
   block) the four remaining sort orders are swept (each returns a disjoint window, 5 × 3.600 =
   18.000 per price point) and the cursor then steps one kuruş above the block and keeps walking.
   Without that step a leaf stopped at its first flat-price block (Kılıflar: 44.576 → 525.393 rows).
4. **Classification** with ``tuik08.classify(name, leaf label)``; products outside the 08 basket
   get ``0``, exactly like the other 08 scrapers.

Known API limits (measured 2026-11-27): ``page`` is **0-based**, ``size`` 1-72, ``page`` 0-49, so one
query exposes at most ``size × 50`` products; facet counts over-report by ~25-35 % (unpublished
listings); the ``price`` facet buckets ignore the ``price`` filter; ``renk`` / ``indirimli_urunler``
/ ``kapida_odeme`` filters are silently ignored. See ``README.md``.

Usage
-----
    python InflationItems/Codes/Marketplace/PttAvm/scraper.py --dry-run
    python InflationItems/Codes/Marketplace/PttAvm/scraper.py --workers 8
    python InflationItems/Codes/Marketplace/PttAvm/scraper.py --workers 12 --max-pages 0 --stream
    python InflationItems/Codes/Marketplace/PttAvm/scraper.py --category telefon-ve-aksesuar-c-20 --workers 4
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import logging
import math
import sys
import time
from collections import deque
from datetime import date
from pathlib import Path

from curl_cffi.requests import AsyncSession
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "08_Communication"))
import tuik08  # noqa: E402  (InflationItems/Codes/08_Communication/tuik08.py)

API_URL = "https://bff.pttavm.com"
SEARCH_PATH = "/api/v1/search"
FACETS_PATH = "/api/v1/search/facets"

MAX_SIZE = 72
MAX_PAGES_PER_QUERY = 50
DEFAULT_SIZE = 24

# One AsyncSession per worker: this is the in-flight request limit.
WORKER_CHOICES = (4, 8, 12)
DEFAULT_WORKERS = 8
DEFAULT_RATE_LIMIT = 100.0
DEFAULT_MAX_PAGES = 1

PROGRESS_EVERY = 30.0  # seconds between progress lines inside the page phase
FILL_BATCH = 2000  # page tasks awaited at a time (keeps memory and Ctrl-C response tight)

DEFAULT_ROOTS = ("elektronik-c-1", "fotograf-ve-kamera-c-7")
TECH_ROOTS = (
    "bilgisayar-ve-tablet-c-17",
    "telefon-ve-aksesuar-c-20",
    "televizyon-ve-ses-sistemi-c-21",
    "fotograf-ve-kamera-c-7",
    "akilli-guvenlik-sistemi-c-23",
)
SORTS = ("relevance", "price_asc", "price_desc", "newest", "best_seller")
TIE_SORTS = SORTS

OUTPUT_DIR = (
    Path(__file__).resolve().parents[4] / "InflationItems" / "Datas" / "Marketplace" / "PttAvm"
)
COLUMNS = tuik08.COLUMNS + [
    "site_category",
    "site_category_path",
    "regular_price",
    "discount_rate",
    "product_id",
    "url",
]
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Origin": "https://www.pttavm.com",
    "Referer": "https://www.pttavm.com/",
}

log = logging.getLogger("pttavm")


class AsyncRateLimiter:
    """Global pacing shared by every worker: one request slot per ``1/rate`` seconds."""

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
        self._sessions = [AsyncSession(impersonate="chrome", headers=HEADERS) for _ in range(workers)]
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


class AsyncApi:
    """JSON client for the PTT AVM BFF (one AsyncSession per worker)."""

    def __init__(
        self,
        size: int = DEFAULT_SIZE,
        workers: int = DEFAULT_WORKERS,
        rate_limit: float = DEFAULT_RATE_LIMIT,
        timeout: float = 30.0,
        retries: int = 3,
    ):
        self.size = size
        self.timeout = timeout
        self.retries = retries
        self.pool = SessionPool(workers)
        self.limiter = AsyncRateLimiter(rate_limit)
        self.requests_made = 0
        self.status_counts: dict[int, int] = {}
        self.latencies: deque[float] = deque(maxlen=2000)

    async def close(self) -> None:
        await self.pool.close()

    def _record(self, status: int, elapsed: float) -> None:
        self.requests_made += 1
        self.status_counts[status] = self.status_counts.get(status, 0) + 1
        self.latencies.append(elapsed)

    def snapshot(self) -> dict:
        latencies = sorted(self.latencies)
        return {
            "requests": self.requests_made,
            "status": dict(self.status_counts),
            "p95_ms": round(latencies[int(0.95 * (len(latencies) - 1))] * 1000) if latencies else 0,
        }

    async def get(self, path: str, params: dict) -> dict | None:
        """Decoded JSON body, or ``None`` when the API refuses (page cap, unknown node, errors)."""
        for attempt in range(self.retries):
            await self.limiter.wait()
            session = await self.pool.acquire()
            started = time.monotonic()
            try:
                response = await session.get(API_URL + path, params=params, timeout=self.timeout)
            except Exception as exc:  # network / TLS / timeout
                self.pool.release(session)
                self._record(0, time.monotonic() - started)
                if attempt == self.retries - 1:
                    log.warning("GET %s failed: %s", path, exc)
                    return None
                await asyncio.sleep(0.4 * (attempt + 1))
                continue
            self.pool.release(session)
            self._record(response.status_code, time.monotonic() - started)

            if response.status_code == 200:
                try:
                    return response.json()
                except ValueError:
                    log.warning("GET %s returned non-JSON (%d bytes)", path, len(response.content))
                    return None
            if response.status_code in (400, 404):
                # Validation error (past page 49, bad price bound) or unknown category: not retryable.
                return None
            if attempt == self.retries - 1:
                log.warning("GET %s -> %d after %d tries", path, response.status_code, self.retries)
                return None
            await asyncio.sleep(1.5 * (attempt + 1))  # 429 / 5xx
        return None

    async def search(self, category: str, price: str, page: int, sort: str) -> dict | None:
        params = {
            "query": "",
            "searchType": "Category",
            "category": category,
            "size": self.size,
            "page": page,
            "sort": sort,
        }
        if price:
            params["price"] = price
        return await self.get(SEARCH_PATH, params)

    async def facets(self, category: str, price: str = "") -> dict | None:
        params = {"query": "", "searchType": "Category", "category": category}
        if price:
            params["price"] = price
        return await self.get(FACETS_PATH, params)


def parse_band(band: str) -> tuple[float, float]:
    """``"700:1000"`` -> ``(700.0, 1000.0)``; an empty side is open-ended."""
    low, _, high = (band or "").partition(":")
    return (float(low) if low.strip() else 0.0, float(high) if high.strip() else math.inf)


def price_text(value: float) -> str:
    """Render a price for a ``price=`` filter without scientific notation.

    ``%g`` turns 1000000.0 into ``1e+06``, which the API rejects with HTTP 400.
    """
    if value == int(value):
        return str(int(value))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def format_band(low: float, high: float) -> str:
    return f"{price_text(low)}:" if high == math.inf else f"{price_text(low)}:{price_text(high)}"


def facet_buckets(payload: dict | None, key: str) -> list[dict]:
    for facet in (payload or {}).get("facets") or []:
        if facet.get("key") == key:
            return facet.get("buckets") or []
    return []


def find_bucket(buckets: list[dict], value: str) -> dict | None:
    for bucket in buckets:
        if str(bucket.get("value")) == str(value):
            return bucket
        found = find_bucket(bucket.get("children") or [], value)
        if found:
            return found
    return None


async def discover_tree(api: AsyncApi, roots: tuple[str, ...]) -> dict[str, dict]:
    """Breadth-first walk of the category facet; returns ``slug -> node`` for the whole subtree."""
    nodes: dict[str, dict] = {}
    frontier = [root for root in roots if root]
    while frontier:
        log.info("Discovering %d categor(y/ies) ...", len(frontier))
        payloads = await asyncio.gather(*[api.facets(slug) for slug in frontier])
        children_to_visit: list[str] = []
        for slug, payload in zip(frontier, payloads):
            if payload is None:
                log.warning("Category facet unavailable, skipped: %s", slug)
                continue
            node = find_bucket(facet_buckets(payload, "category"), slug) or {}
            children = [str(c["value"]) for c in node.get("children") or [] if c.get("value")]
            nodes[slug] = {
                "label": (node.get("label") or slug).strip(),
                "count": int(node.get("count") or 0),
                "children": children,
                "price_bands": [b["value"] for b in facet_buckets(payload, "price") if b.get("value")],
            }
            children_to_visit.extend(children)
        frontier = [slug for slug in dict.fromkeys(children_to_visit) if slug not in nodes]
    return nodes


def leaves_of(nodes: dict[str, dict]) -> dict[str, dict]:
    return {slug: node for slug, node in nodes.items() if not node["children"] and node["count"] > 0}


def product_row(product: dict, leaf_label: str) -> dict | None:
    """One CSV row for one API product, or ``None`` when it carries no usable price."""
    name = (product.get("name") or "").strip()
    info = product.get("priceInfo") or {}
    try:
        price = round(float(info.get("discountedPrice") or info.get("regularPrice") or 0), 2)
    except (TypeError, ValueError):
        return None
    if not name or price <= 0:
        return None

    path_names = [str(entry.get("name") or "").strip() for entry in product.get("category_tree") or []]
    path_names = [part for part in path_names if part]
    site_category = leaf_label or (path_names[-1] if path_names else "")
    try:
        regular = round(float(info.get("regularPrice")), 2)
    except (TypeError, ValueError):
        regular = ""
    # The API's own "discountRate" is always 0 in listings; derive it from the two prices.
    discount_rate = round((regular - price) / regular * 100, 1) if regular and regular > price else 0

    return tuik08.with_category(
        name,
        price,
        tuik08.classify(name, site_category),
        site_category=site_category,
        site_category_path=" > ".join(path_names),
        regular_price=regular,
        discount_rate=discount_rate,
        product_id=product.get("id") or "",
        url=product.get("url") or "",
    )


class RowStore:
    """Collected rows: kept in memory (then sorted) or streamed straight into the CSV.

    A full TÜİK 08 crawl is ~3 M rows; holding those as dicts costs ~3 GB, so ``--stream`` writes
    and flushes each row as it arrives. Deduplication still needs the set of product ids.
    """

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

    def __len__(self) -> int:
        return self.count

    def add(self, row: dict) -> bool:
        key = row["product_id"] or row["url"]
        if key in self._seen:
            return False
        self._seen.add(key)
        self.count += 1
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
        self.path.parent.mkdir(parents=True, exist_ok=True)
        ordered = sorted(self._rows.values(), key=lambda row: (row["sub_category_number"], row["product_name"]))
        with self.path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(ordered)
        self._rows.clear()


def collect_page(
    payload: dict | None,
    leaf_label: str,
    store: RowStore,
    highest_price: dict[tuple[str, str], float] | None = None,
    stratum_key: tuple[str, str] | None = None,
) -> int:
    """Add one page of products to ``store``; returns the query's real product count."""
    if not payload:
        return 0
    for product in payload.get("products") or []:
        row = product_row(product, leaf_label)
        if row is None:
            continue
        store.add(row)
        if highest_price is not None and stratum_key is not None:
            if row["price"] > highest_price.get(stratum_key, 0.0):
                highest_price[stratum_key] = row["price"]
    return int(payload.get("actualTotalCount") or 0)


async def tagged(meta, coro):
    """Run ``coro`` and return ``(meta, result)`` so async results can be matched to their task."""
    return meta, await coro


async def crawl(api: AsyncApi, leaves: dict[str, dict], args: argparse.Namespace, store: RowStore) -> RowStore:
    """Probe, split and page every leaf; returns the store with de-duplicated rows."""
    started = time.monotonic()
    deadline = started + args.max_minutes * 60 if args.max_minutes > 0 else None
    query_cap = args.size * MAX_PAGES_PER_QUERY
    exhaustive = args.max_pages <= 0
    pages_budget = MAX_PAGES_PER_QUERY if exhaustive else max(1, args.max_pages)
    # The cursor walks a stratum cheapest-first, so an exhaustive run must be price sorted.
    sort = "price_asc" if exhaustive else args.sort
    if exhaustive and args.sort != "price_asc":
        log.info("Exhaustive mode sorts by price_asc (not %s) so the price cursor advances.", args.sort)

    def stop_now() -> str | None:
        if args.limit and len(store) >= args.limit:
            return f"row limit {args.limit}"
        if deadline and time.monotonic() > deadline:
            return f"time budget {args.max_minutes} min"
        return None

    def progress(label: str) -> None:
        stats = api.snapshot()
        elapsed = time.monotonic() - started
        log.info(
            "[%s %.1f min] %d req (%.0f/s) %s p95 %d ms · %d rows",
            label,
            elapsed / 60,
            stats["requests"],
            stats["requests"] / elapsed if elapsed else 0,
            " ".join(f"{code}x{n}" for code, n in sorted(stats["status"].items())),
            stats["p95_ms"],
            len(store),
        )

    def label_of(category: str) -> str:
        return (leaves.get(category) or {}).get("label") or category

    pending = [
        {"category": slug, "label": node["label"], "price": "", "bands": node["price_bands"]}
        for slug, node in leaves.items()
    ]
    page_tasks: list[dict] = []
    highest_price: dict[tuple[str, str], float] = {}
    stratum_counts: dict[tuple[str, str], int] = {}
    tie_sweeps = 0

    while not stop_now():
        # 1) probe every pending stratum (page 0 also contributes rows)
        if pending:
            log.info("Probing %d stratum/strata ...", len(pending))
            tasks = [
                asyncio.create_task(tagged(stratum, api.search(stratum["category"], stratum["price"], 0, sort)))
                for stratum in pending
            ]
            answers: list[tuple[dict, dict | None]] = []
            for coro in tqdm(
                asyncio.as_completed(tasks), total=len(tasks), desc="probe", unit="stratum", disable=args.quiet
            ):
                reason = stop_now()
                if reason:
                    log.info("Stopping: %s — cancelling the remaining probes.", reason)
                    for task in tasks:
                        task.cancel()
                    break
                answers.append(await coro)
            pending_after: list[dict] = []
            for stratum, payload in answers:
                count = collect_page(
                    payload, stratum["label"], store, highest_price,
                    (stratum["category"], stratum["price"]),
                )
                if not exhaustive:
                    bands = [band for band in stratum["bands"] if band]
                    if count > query_cap and len(bands) > 1:
                        pending_after.extend(
                            {"category": stratum["category"], "label": stratum["label"], "price": band, "bands": []}
                            for band in bands
                        )
                        continue
                pages = min(pages_budget, -(-count // args.size))
                page_tasks.extend({**stratum, "page": page} for page in range(1, pages))
                if exhaustive and count > query_cap:
                    key = (stratum["category"], stratum["price"])
                    highest_price.setdefault(key, 0.0)
                    stratum_counts[key] = count
            pending = pending_after
            progress("probe")

        if args.plan_only or stop_now():
            break

        # 2) fill the planned pages, in batches so limits and Ctrl-C stay responsive
        if page_tasks:
            log.info("Fetching %d page(s) with %d worker(s) ...", len(page_tasks), args.workers)
            next_progress = time.monotonic() + PROGRESS_EVERY
            for start in range(0, len(page_tasks), FILL_BATCH):
                if stop_now():
                    break
                batch = page_tasks[start : start + FILL_BATCH]
                tasks = [
                    asyncio.create_task(
                        tagged(task, api.search(task["category"], task["price"], task["page"], task.get("sort", sort)))
                    )
                    for task in batch
                ]
                for coro in tqdm(
                    asyncio.as_completed(tasks), total=len(tasks), desc="pages", unit="page", disable=args.quiet
                ):
                    task_meta, payload = await coro
                    collect_page(
                        payload, task_meta["label"], store,
                        None if task_meta.get("sweep") else highest_price,
                        (task_meta["category"], task_meta["price"]),
                    )
                    reason = stop_now()
                    if reason:
                        log.info("Stopping: %s — cancelling the remaining pages.", reason)
                        for task in tasks:
                            task.cancel()
                        break
                    if time.monotonic() >= next_progress:
                        progress("pages")
                        next_progress = time.monotonic() + PROGRESS_EVERY
            page_tasks = []

        # 3) cursor: continue each unfinished stratum above the highest price read; on a stall
        #    (single-price block) sweep the other sort orders, then step one kuruş past it
        if exhaustive and not args.plan_only:
            pending = []
            for (category, price), seen in highest_price.items():
                low, high = parse_band(price)
                if seen > low:
                    pending.append(
                        {"category": category, "label": label_of(category),
                         "price": format_band(seen, high), "bands": []}
                    )
                    continue
                if stratum_counts.get((category, price), 0) > 2 * query_cap:
                    sweep = [s for s in TIE_SORTS if s != sort]
                    log.info(
                        "Tie at %s (%s, %.2f TL): sweeping %d sort orders x %d pages",
                        category, price or "all prices", low, len(sweep), MAX_PAGES_PER_QUERY,
                    )
                    page_tasks.extend(
                        {"category": category, "label": label_of(category), "price": price,
                         "page": page, "sort": sweep_sort, "sweep": True}
                        for sweep_sort in sweep
                        for page in range(MAX_PAGES_PER_QUERY)
                    )
                    tie_sweeps += 1
                step = round(low + 0.01, 2)
                if step < high:
                    pending.append(
                        {"category": category, "label": label_of(category),
                         "price": format_band(step, high), "bands": []}
                    )
            highest_price.clear()

        if not pending and not page_tasks:
            break

    if tie_sweeps:
        log.info("%d single-price tie(s) swept with the four remaining sort orders.", tie_sweeps)
    if args.plan_only:
        log.info(
            "Plan: %d probe request(s), %d page request(s) in the first wave at size %d",
            api.snapshot()["requests"], len(page_tasks), args.size,
        )
    progress("done")
    return store


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scrape PTT AVM electronics products into the daily TÜİK 08 CSV (async curl_cffi).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        choices=WORKER_CHOICES,
        default=DEFAULT_WORKERS,
        help=f"Concurrent workers = AsyncSessions in flight (choices: {WORKER_CHOICES}, default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--category",
        action="append",
        metavar="SLUG",
        help="Category slug to crawl, e.g. telefon-ve-aksesuar-c-20 (repeatable). "
        f"Default: {' + '.join(DEFAULT_ROOTS)}",
    )
    parser.add_argument(
        "--tech-only",
        action="store_true",
        help="Crawl only the branches that feed TÜİK 08 items (no white goods / small appliances).",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=DEFAULT_SIZE,
        help=f"Products per request, 1-{MAX_SIZE} (default: {DEFAULT_SIZE})",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help=f"Pages per (category, price stratum); 0 = every page the API hands out "
        f"({MAX_PAGES_PER_QUERY}) (default: {DEFAULT_MAX_PAGES})",
    )
    parser.add_argument(
        "--sort",
        choices=SORTS,
        default="relevance",
        help="Listing order, i.e. which products of a stratum are sampled (default: relevance)",
    )
    parser.add_argument(
        "--rate-limit",
        type=float,
        default=DEFAULT_RATE_LIMIT,
        metavar="RPS",
        help=f"Global cap on requests started per second (default: {DEFAULT_RATE_LIMIT:.0f}, 0 = off)",
    )
    parser.add_argument(
        "--limit", type=int, default=0,
        help="Stop after roughly this many products and write a *_limit.csv (0 = no limit)",
    )
    parser.add_argument(
        "--max-minutes", type=float, default=0, metavar="MIN",
        help="Stop cleanly after this many minutes and write what was collected (0 = no limit)",
    )
    parser.add_argument(
        "--stream", action="store_true",
        help="Write rows as they arrive instead of sorting at the end (needed for multi-million-row runs)",
    )
    parser.add_argument("--output", type=Path, default=None, help="CSV path override")
    parser.add_argument("--dry-run", action="store_true", help="Print the category plan and exit")
    parser.add_argument(
        "--plan-only", action="store_true",
        help="Probe every stratum (page 0), report the requests a full crawl needs, then exit",
    )
    parser.add_argument("--quiet", action="store_true", help="No progress bars")
    args = parser.parse_args(argv)
    args.size = max(1, min(MAX_SIZE, args.size))
    return args


async def run(args: argparse.Namespace) -> int:
    started = time.time()
    if args.category:
        roots = tuple(args.category)
    elif args.tech_only:
        roots = TECH_ROOTS
    else:
        roots = DEFAULT_ROOTS

    api = AsyncApi(size=args.size, workers=args.workers, rate_limit=args.rate_limit)
    try:
        log.info("Discovering the category tree from: %s (workers=%d)", ", ".join(roots), args.workers)
        nodes = await discover_tree(api, roots)
        leaves = leaves_of(nodes)
        if not leaves:
            log.error("No crawlable leaf category found — the facet format may have changed.")
            return 1
        log.info(
            "Tree: %d categories, %d leaves, %d products listed by the site.",
            len(nodes), len(leaves), sum(node["count"] for node in leaves.values()),
        )

        if args.dry_run:
            query_cap = args.size * MAX_PAGES_PER_QUERY
            pages = args.max_pages if args.max_pages > 0 else MAX_PAGES_PER_QUERY
            strata = sum(
                len(node["price_bands"]) if node["count"] > query_cap and len(node["price_bands"]) > 1 else 1
                for node in leaves.values()
            )
            print(f"{len(leaves)} leaf categories, ~{strata} price strata, up to {pages} page(s) of {args.size} each")
            for slug, node in sorted(leaves.items(), key=lambda item: -item[1]["count"]):
                bands = len(node["price_bands"]) if node["count"] > query_cap and len(node["price_bands"]) > 1 else 1
                print(f"  {node['count']:>8}  {bands:>2} strata  {slug:<45} {node['label']}")
            return 0

        if args.output is not None:
            output = args.output.expanduser()
        else:
            suffix = "_limit" if args.limit else ""
            output = OUTPUT_DIR / f"pttavm_{date.today().isoformat()}{suffix}.csv"

        store = RowStore(output, stream=args.stream)
        if args.stream:
            log.info("Streaming rows straight into %s (no in-memory sort)", output)
        by_item: dict[str, int] = {}
        in_basket = -1
        try:
            await crawl(api, leaves, args, store)
            if args.plan_only:
                # A plan run only measures the work; writing its probe rows would clobber the
                # daily CSV with a 72-row file (it did, 2026-11-27).
                return 0
            # count before finish(): the in-memory path clears the rows once the CSV is written
            if not store.stream:
                for row in store._rows.values():
                    by_item[row["sub_category_number"]] = by_item.get(row["sub_category_number"], 0) + 1
                in_basket = sum(c for code, c in by_item.items() if code != tuik08.NOT_IN_BASKET)
        finally:
            if not args.plan_only:
                store.finish()

        if not len(store):
            log.error("No product collected.")
            return 1
        if in_basket >= 0:
            log.info("Products: %d unique (%d in the 08 basket, %d outside)",
                     len(store), in_basket, len(store) - in_basket)
            for code, count in sorted(by_item.items(), key=lambda item: -item[1]):
                log.info("  %-8s %6d", code, count)
        else:
            log.info("Products: %d unique (streamed, item breakdown not counted)", len(store))

        stats = api.snapshot()
        elapsed = time.time() - started
        log.info(
            "Requests: %d in %.1fs (%.0f/s avg) · %s · p95 %d ms",
            stats["requests"], elapsed,
            stats["requests"] / elapsed if elapsed else 0,
            " ".join(f"{code}x{n}" for code, n in sorted(stats["status"].items())),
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
