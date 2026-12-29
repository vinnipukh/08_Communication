<!-- maintained-by: agent session (user-requested tech-stack search registry) -->

# Tech Stack Search

Living registry of the **tech-stack search** for building, maintaining, and
modernizing the project's scrapers. Every site the user sends for review is
logged here, and every discovered tool gets a verified entry (metadata pulled
from GitHub API, not vibes). The registry feeds the **skill registry**
section at the bottom, which defines what the coding agent should be able to
do.

Scope: the Emlakjet rental scraper (`InflationItems/Codes/04_Housing/`) and the
technology/telecom scrapers (`InflationItems/Codes/08_Communication/`). Tool
evaluations from 2026-08 mention "sarı site", a rental source that has since
been removed from this repository; they are kept for the tool verdicts.

## Doc map

| Doc | Purpose |
|---|---|
| `docs/TECH-STACK-SEARCH.md` (this file) | Tool/skill catalog with verified metadata + dated status entries |
| `docs/scraping-wiki/` | Tested-technique knowledge base (anti-bot truth) |

---

## 1. Search Log (sites reviewed)

| Date | Site | Type | Verdict | Entry |
|---|---|---|---|---|
| 2026-08-15 | `ScrapeGraphAI/Scrapegraph-ai` @ 27d9d28 | LLM scraping library | No skills; one design pattern worth stealing (self-healing repair loop) | §2.1 |
| 2026-08-15 | `CloakHQ/CloakBrowser` @ main | Stealth Chromium driver | No skills; high-value reference implementation for human-motion emulation + driver candidate | §2.4 |
| 2026-08-15 | `lorien/awesome-web-scraping` @ master (+ linked `HeadlessBrowsers` catalog) | Curated directory | No skills; discovery map → 8 shortlist tools + reference links | §2.2, §2.3 |
| 2026-08-15 | `VoltAgent/awesome-agent-skills` @ main | **Agent-skill list (1,497+ skills)** | ✅ Real SKILL.md skills found — shortlist in §2.6 | §2.6 |
| 2026-08-15 | `ComposioHQ/awesome-claude-skills` @ master | Agent-skill list (★72.5k, 503-line README + in-repo skill dirs) | ✅ Skill finds (incl. 4 novel) — additions in §2.6 | §2.6 |
| 2026-08-15 | Scrapfly (scrapfly.io docs + `github.com/scrapfly` org, 29 repos) | Scraping API platform + OSS repos | ⭐ Open-source gems (scrapfly-scrapers, Antibot-Detector) — skills repo is platform-bound | §2.7 |
| 2026-10-08 | `turkcell.com.tr`, `vodafone.com.tr`, `bireysel.turktelekom.com.tr`, `netgsm.com.tr` | Mobile operator tariff pages | ✅ All plain HTTP (`curl_cffi` chrome124): Turkcell `__NEXT_DATA__`, Vodafone RSC payload + add-on cards, Türk Telekom sitemap→detail JSON-LD (paging XHR is robots-disallowed), NetGSM static cards | `docs/site-analysis/telecom/NOTES.md` |
| 2026-10-22 | `gibir.net.tr`, `gibir.net.tr/on-odeme-formu` | Home internet + prepaid campaign | ✅ Plain HTTP (curl_cffi chrome124). Home cards server-rendered (VDSL/Fiber tabs render the same cards); prepaid per-infrastructure prices are the `packagePrices` prop in the RSC payload. Replaced a Selenium script | `docs/site-analysis/telecom/NOTES.md` |
| 2026-10-08 | `superonline.net`, `vodafone.com.tr/net`, `turksatkablo.com.tr`, `milleni.com.tr`, `turk.net`, `bireysel.turktelekom.com.tr/evde-internet` | Home internet price pages | ✅ Plain HTTP except TurkNet (Cloudflare: curl_cffi 0.15 → 403; one headless undetected-Chrome visit → `__cf_bm` + UA → curl_cffi 200). Kablonet omits its intermediate cert → AIA-completed CA bundle, verify on | `docs/site-analysis/telecom/NOTES.md` |
| 2026-10-09 | Netflix, Disney+, HBO Max, Amazon Prime, Apple TV+, YouTube Premium, Spotify, MUBI, TV+, Tivibu, TOD, GAİN, Exxen, Hepsiburada Premium, tabii, Paramount+ | Streaming subscription price pages | ✅ 12 services plain HTTP (one page each). ❌ Exxen / Hepsiburada Premium (price only after sign-up), tabii Premium (client-side from an authenticated call), Paramount+ (not sold in Türkiye) | `docs/site-analysis/telecom/NOTES.md` |
| 2026-10-30 | 47 Turkish sites for TÜİK 09 (Teknosa, Idefix, Trendyol, Hepsiburada, Akinon shops, ikas/Ticimax/T-Soft shops, Grupanya, Spor İstanbul, Düğün.com, Paribu Cineverse, Biletix, Mobilet, tour operators, vet tariffs …) | Retail, service and ticket price sources | ✅ All 47 pass sustained `curl_cffi` chrome (no browser needed); 21 with JSON/fragment APIs; only the Amazon homepage has an active AWS WAF challenge; passive Akamai/Cloudflare/F5 elsewhere | `docs/site-analysis/recreation/README.md` |
| 2026-10-22 | `mubi.com/tr/tr`, `api.mubi.com/v4/subscription_plans` | Streaming plan API | ✅ Page plans are IP-geolocated (US GitHub runner → USD); the API honours `Client-Country: TR` from any IP → streaming.py switched to it, with a TRY-only guard | `docs/site-analysis/telecom/NOTES.md` |
| 2026-10-09 | `support.apple.com` pricing API, `samsung.com/tr` repair fees, `consumer.huawei.com` spare-part API, `egemek.com.tr`, `gsmiletisim.com` | ICT equipment repair prices | ✅ All plain HTTP: Apple `ols/api/pricing/.../pricing-estimate` JSON (parent tag per device family), Samsung static tables, Huawei `queryNewCommodityList` tree + `cspm/queryMaterialPrice` POST (`timeZone: GMT+03:00`, lv6 SKU), Egemek table, GSM İletişim 112 category pages | `docs/site-analysis/telecom/NOTES.md` |
| 2026-08-17 | `www.emlakjet.com` | Residential rental listing site | ✅ Browser recon: `/kiralik-konut`, 30 cards/page, 50-page geographic-scope cap; province/district/neighborhood routes support coverage without the robots-disallowed page-size filter | §2.9 |
| 2026-08-15 | `ComposioHQ/awesome-claude-skills` @ master | Agent-skill list (★72.5k) | ✅ +8 finds (Chrome Relay, Full-Page Screenshot, article-extractor, TDD, recursive-research, CSV summarizer, Skill Creator/Seekers, LangSmith) | §2.6 |
| 2026-08-15 | `D4Vinci/Scrapling` @ main | Full scraping framework (★74k) | ⭐ Parallel track vs CloakBrowser — adaptive selectors, spiders, official skill | §2.1, §3.1 |
| 2026-08-15 | `autoscrape-labs/pydoll` @ main | CDP browser library (★7k) | ⚠️ Wiki-tested 0% vs strict Turnstile — not in driver benchmark | §2.4 |
| 2026-08-15 | `mcpservers.org/agent-skills/category/web-scraping` | Skill directory | ✅ browser-act (★5.4k) install candidate; antibrow, defuddle, just-scrape, deep-research | §2.6 |
| 2026-08-15 | Ad-hoc evals (jsoup, Buster, ai-captcha-bypass, luminati, Pr0t0ns ×2, NopeCHA, solvecaptcha-python, tjaycodes4you org, OpenAI crawler docs) | Repos/docs | All logged in §2.2–§2.5, §2.8 | — |

---

## 2. Tool Catalog (verified 2026-08-15 via GitHub API)

Legend: ★ = stars · 🪪 = license · ⚙️ = language · 🕒 = last update ·
**verdict** = fit for this project. Skill refs point at §4.

### 2.1 Scraper frameworks & LLM scraping

| Tool | Verdict |
|---|---|
| **crawl4ai** (`unclecode/crawl4ai`) — ★78,227 · Apache-2.0 · Python · 🕒 active | **Not needed** — LLM-friendly crawler framework; huge but browser/JS oriented around content extraction, not protected-site stealth. Monitor only. |
| **Crawlee** (`apify/crawlee-python`) — ★9,432 · Apache-2.0 · Python · 🕒 active | **Pattern source** — production patterns for session pools, per-request retries, resume. Works with Parsel/BS4. Steal concepts for resume-crash-recovery + cookie pool. |
| **Botasaurus** (`omkarcloud/botasaurus`) — ★5,668 · MIT · Python · 🕒 active | **Candidate** — "all-in-one framework to build undefeatable scrapers"; `bypass_cloudflare=True` was **wiki-validated against Indeed's Turnstile**. Evaluate vs rayobrowse flow. |
| **ScrapeGraphAI** (`ScrapeGraphAI/Scrapegraph-ai` @ 27d9d28) — LLM graph pipelines | **Pattern only** — self-healing scraper generation: `generate_scraper_node` + `code_error_correction.py` = 4-stage LLM repair loop (syntax → execution → schema validation → semantic diff vs reference). Use for fragile `#searchResultsTable` selectors. **Never its fetch path** (plain requests + free proxies). |
| **Scrapling** (`D4Vinci/Scrapling`) — ★74,147 · BSD-3-Clause · Python · 🕒 active · ⭐ **major upgrade from wiki candidate status** | **Full framework, now a first-class blueprint candidate.** Components: `StealthyFetcher` (Camoufox-based, **headless Turnstile bypass "through automation, no solvers/APIs"**), `DynamicFetcher` (Playwright), `Fetcher/AsyncFetcher` (static), **adaptive parsing** (`p.css('.product', adaptive=True)` — tracks/relocates elements when the site changes; deterministic alternative to our LLM-self-healing idea), **Spiders** (concurrent multi-session crawls, **pause/resume**, automatic proxy rotation, real-time stats), CLI, Docker, **MCP server**, and an **official installable agent skill** (`agent-skill/Scrapling-Skill/SKILL.md`, v0.4.14, references for fetching/adaptive/spiders) |
| **trafilatura** (`adbar/trafilatura`) — ★6,644 · Apache-2.0 · Python | **Edge utility only** — detail-page description normalization + sitemap discovery. Never its downloader against sarı site. |
| **pipet** (`bjesus/pipet`) — ★4,768 · MIT · Go · 🕒 active | **Agent utility candidate** — curl-pipe + CSS selector CLI (HTML/JSON/JS modes, templates). Quick extraction on non-protected targets; useless on sarı site-class protection. |

### 2.2 Parsing & data normalization

| Tool | Verdict |
|---|---|
| **price-parser** (`scrapinghub/price-parser`) — ★346 · BSD-3-Clause · Python · 🕒 active | ⭐ **Direct fix for the price-drift pain point** (`4.500 TL` vs `16000.0`). Parses amount + currency from raw text. → skill #6. |
| **dateparser** (`scrapinghub/dateparser`) — ★2,851 · BSD-3-Clause · Python · 🕒 active | ⭐ **Parses Turkish dates** (`10 Ağustos 2026`) — i18n human-readable dates. → skill #4/#6. |
| **parsel** (`scrapy/parsel`) — ★1,349 · BSD-3-Clause · Python | XPath + CSS selector layer (Scrapy's engine) — drop-in alternative to hand-rolled BS4 selector code. → skill #4. |
| **selectolax** (`rushter/selectolax`) — ★1,664 · MIT · Cython · 🕒 active | Fast HTML5 parser (Modest/Lexbor engines) — speed class of scrapling's 1735x claim; keep as parsing-speed option. → skill #4. |
| **chompjs** (`Nykakin/chompjs`) — ★222 · MIT · C | Parse JS objects embedded in `<script>` tags — useful when site inlines JSON state. → skill #4. |
| **BeautifulSoup** (current) | Keep for now; consider parsel/selectolax only if parse speed matters (it doesn't at ~1–3k rows/city/day). |
| **jsoup** (`jhy/jsoup`) — ★11,387 · MIT · Java · 🕒 active | **Not adopted — language mismatch** (Java; stack is Python). Reference value only: (1) gold-standard selector-API design to cite in skill #4; (2) WHATWG-spec compliance — parses to browser-grade DOM; lesson: BS4's default `html.parser` is not fully spec-compliant, `html5lib` backend or parsel/selectolax gets closer. ⚠️ Never its built-in `Jsoup.connect()` fetch against sarı site (plain HTTP, no fingerprint/cookies). |

### 2.3 Anti-bot & captcha services

| Tool | Verdict |
|---|---|
| **unicaps** (`sergey-scat/unicaps`) — ★234 · Apache-2.0 · Python | ⚠️ **Corrected 2026-08-16 (research report): NO Turnstile support** — matrix lists image/text, reCAPTCHA v2/v3, FunCaptcha, KeyCAPTCHA, GeeTest v3/v4, hCaptcha, Capy. Fine for those types only; **do not use as the Turnstile abstraction**. → skill #7 (non-Turnstile types only). |
| **captcha_solver** (`lorien/captcha_solver`) — API to solving services | Same category as unicaps; author is the awesome-list maintainer. Pick one (unicaps, Apache, more maintained). |
| **solvecaptcha-python** (`solvercaptcha/solvecaptcha-python`) — ★161 · MIT | ⚠️ **Vendor correction (research report): this is the solvecaptcha.com client — NOT the official 2Captcha client.** Official is `2captcha/2captcha-python`. Does support Turnstile + proxies; correct naming before any integration code |
| **cloudscraper** (`venomous/cloudscraper`) | ⚠️ **Caution — do not adopt.** JS-challenge solver, obsolete against modern Cloudflare (Turnstile/`cf_clearance`). Wiki documents this class of failure. |
| **2captcha.com** (listed in awesome README) | Service, not a tool — budget consideration only. |
| **Buster** (`dessant/buster`) — ★9,256 · GPL-3.0 · JS · 🕒 active (2026-08-14) | **Not applicable.** Solves **reCAPTCHA v2 audio only** via speech recognition; our blockers are Turnstile (explicit-render, login) + PerimeterX (behavioral) — neither has that modality. Human-in-the-loop by design; GPL-3.0 license friction. Keep the *technique* (audio+speech-to-text) as a last-resort note in skill #7's toolbox. |
| **NopeCHA** (`NopeCHALLC/nopecha-extension`) — ★10,960 · MIT (extension) · 🕒 active (0.6.1, 2026-06) | ⭐ **Turnstile + PerimeterX support verified as vendor capability** (free 100 req/day/IP; paid from US$4.99/mo for 2,000 solves/day). ⚠️ **Corrections 2026-08-16**: (1) May 2026 issue #278 — PX stuck after press-and-hold ⇒ "supports PX" ≠ deterministic on every variant; (2) the 90k/$1 + "2captcha lacks Turnstile" comparison table is **stale (Jan 2025)** — do not use for 2026 selection; (3) repo is docs-only. Keep as optional login fallback, not a production dependency |
| **ai-captcha-bypass** (`aydinnyunus/ai-captcha-bypass`) — ★1,187 · license NOASSERTION (custom/unclear) · Python · 🕒 active | **Not applicable directly; technique worth noting.** Multimodal-LLM (GPT-4o/Gemini) vision solving via Selenium+Firefox for text/reCAPTCHA-v2-image/puzzle/audio challenges (tested on 2captcha demo pages). **No Turnstile/PerimeterX support** (our blockers); demo/benchmark-grade (small codebase, GIF recordings), not production; Selenium ≠ our Playwright/CDP stack; license unclear. Skill #7 toolbox note: LLM-vision solving is a legitimate last-resort technique family for image challenges; benchmark-against-2captcha-demo pattern is a good harness idea. |
| **perimeterx-captcha-solver** (`luminati-io/perimeterx-captcha-solver`) — ★4 · no license · no code (README + image only) · 2026-04 | **Marketing-only repo** for Bright Data's paid solver — BUT contains one valuable pattern: the **captcha-detection selector table** (see below). Take the *pattern*, not the *values* (unverified/marketing-grade). |

### 2.4 Browser drivers (driver-lifecycle matrix)

| Driver | Type | License/binary | Verdict |
|---|---|---|---|
| **rayobrowse** (legacy, v0.2.1) | Patched Chromium daemon (Docker, CDP) | **Closed-source beta** | Legacy path — kept for compat; superseded by the selenium engine below |
| **engine_selenium.py** (in-repo, 2026-08-16) | **undetected-chromedriver + persistent `--user-data-dir` profile** + manual solve-retry loop + adaptive pacing — the friend-tactics pattern (urazkagangunes IstanbulAvrupa, 3 months daily, 24.5k rows/day) | OSS deps (selenium, undetected-chromedriver) | ⭐ **New primary driver path.** The profile carries `cf_clearance`/`_px3` across daily runs = cookie-saving trust strategy; day-1 manual solve, then warm sessions. No live test yet (site cooldown — IP flagged after today's tests); offline-verified (parse/extract/URL/split) |
| **CloakBrowser** (`CloakHQ/CloakBrowser`) — ❌ **FAILED G0 TEST 2026-08-16 — NOT ADOPTED** | Stealth Chromium fork (ungoogled base), 71 claimed C++ patches | MIT wrapper, **proprietary binary** (BINARY-LICENSE v1.3) | **G0 result (cold session, sarı site)**: every launch hit the `/cs/tloading` enterprise-Turnstile interstitial; human checkbox click failed with **"Doğrulama Başarısız"** on BOTH the forced-render flow AND the zero-manipulation vanilla flow; listing nav then redirected to login. **Version correction**: the keyless free binary is **Chromium v146** (NOT v150 — corrects the research report); v150 needs a GitHub-sign-in key (1 concurrent session). Vendor claims (71 patches/30/30/0.9 reCAPTCHA) remain unproven and are now suspect. **Verdict: replaced by nothing — keep rayobrowse; next candidate = Scrapling StealthyFetcher. ⚠️ Open question: is the failure browser-identity or IP-reputation? (uncontrolled control test — vanilla Playwright — suggested but not run)** |
| **Camoufox** (wiki) | Firefox-based anti-detect (OSS) | OSS | Best open-source Cloudflare performer per wiki; fallback if rayobrowse dies. |
| **wavexis** (`MathiasPaulenko/wavexis`) — ★2 | CLI wrapper around cdpwave/bidiwave | MIT | **Demoted** — the awesome-list description overstated it ("stealth mode"); reality: 2 stars, thin CLI wrapper, no Chromium download. Not worth pursuing. |
| **Pydoll** (`autoscrape-labs/pydoll`) — ★7,020 · MIT · Python · 🕒 active · single maintainer (bus-factor risk) | CDP-over-WebSocket library, no WebDriver; `apply_fingerprint()` (UA/Client-Hints/navigator/WebGL/canvas/screen/fonts/timezone — survives `toString`, propagates to workers, claims 0 detections on CreepJS/SannySoft/BrowserScan/BrowserLeaks); human Bezier mouse/typing/scroll; network intercept/monitor + **authenticated HTTP requests inheriting the browser session**; closed shadow-DOM + cross-origin iframes; **Pydantic `tab.extract()`** structured extraction | **⚠️ Wiki tested result: 0% against Indeed's strict Turnstile (46 KB block pages, incomplete rendering)** — same tier as JS-patch approaches; NOT in our benchmark shortlist for the driver slot. Features worth stealing: worker-propagating fingerprint injection, session-inheriting HTTP requests (hybrid-scraping idea), Pydantic extract (ties to #6). No agent skill in repo |
| `dhamaniasad/HeadlessBrowsers` catalog | ~50 browsers, PhantomJS-era | — | Historical; confirms Playwright-class CDP drivers are the right category. |

### 2.5 Reference links (for skill authors)

- **OpenAI crawler operations** (openai.com, 2026-08-15) — how the "ultimate scraper company" runs its own bots: (1) UA format = real Chrome UA + `; compatible; OAI-SearchBot/1.4; +https://openai.com/searchbot` (bot token + owner URL); (2) **separate UA marker for robots.txt fetches** (`...; robots.txt; ...`) so logs distinguish robots.txt from content — a log-hygiene trick we can adopt; (3) published IP ranges (searchbot.json); (4) ~24h grace after robots.txt changes; (5) per-use-case bot separation (search vs training vs ads vs user-initiated). Maps to: crawler etiquette for any legit-crawler mode, and per-identity separation (mirrors our per-jar cookie pool).
- **OpenAI community: LLM-extraction economics** (forum thread 869294, 2026-08-15) — consensus pattern for LLM-based extraction: (1) clean/minimize markup in code first (strip header/footer); (2) **HTML→Markdown** to cut tokens; (3) **use the LLM only for small tasks** (category mapping, short summaries) — not bulk extraction; (4) **generate a static scraping script once** with AI instead of per-page LLM calls (validates ScrapeGraphAI script-creator pattern); (5) schema-first output → vector DB (pgvector). Directly informs skill #4 (html-parsing) + the LLM self-healing refinement.

- **High Performance Browser Networking** (hpbn.co): HTTP/1.x, HTTP/2, TCP, **TLS** → cite in tls-impersonation skill.
- **WHATWG specs**: HTML, URL, Encoding, WebSocket.
- **OWASP Web Security Testing Guide** → security-aware scraping.
- **Little Book of Semaphores** → concurrency patterns.
- **scraping-wiki** (`docs/scraping-wiki/`) — local snapshot; the tested-truth source for anti-bot technique.

### 2.6 Agent skills — shortlist from VoltAgent/awesome-agent-skills (2026-08-15)

List verified: 1,497+ skills, hand-picked (official teams + community). SKILL.md files verified to exist for the picks below. **No stealth/captcha skills exist here** (mainstream/legit-focused — that knowledge stays in the scraping-wiki).

| Skill | Repo (verified) | Maps to | Notes |
|---|---|---|---|
| **playwright** | `openai/skills` (★24,965, active) | #1 | Official OpenAI: browser automation for navigation, forms, scraping. `skills/.curated/playwright/SKILL.md` verified |
| **webapp-testing** | `anthropics/skills` (★169,552, active) | #8 | Official Anthropic: **Python** Playwright testing toolkit — decision tree, `with_server.py` lifecycle helper, screenshots/logs. SKILL.md verified |
| **modern-python** | `trailofbits/skills` | #5 | Official ToB: uv/ruff/ty/pytest best practices + reference pack (pyproject, ruff-config, testing, uv-commands). SKILL.md + references verified |
| **mongodb-schema-design** + **mongodb-connection** | `mongodb/agent-skills` (★168, official, active) | #2 | Schema design w/ validation+indexing; connection pool tuning. The exact MongoDB modernization targets |
| **playwright-skill** | `testdino-hq/playwright-skill` | #1, #8 | 70+ production-tested patterns: E2E, POM, CI/CD, migrations, CLI |
| **playwright-skill** | `testmu-ai/playwright-skill` (LambdaTest) | #1, #8 | Multi-language Playwright E2E generation (TS/JS/Python/Java/C#) |
| **pytest-skill** | `testmu-ai/pytest-skill` | #5, testing | pytest with fixtures, parametrize, mocking — fixes the zero-tests pain point |
| **cookie-sync** | `browserbase` (official) | #3 | Export cookies from local Chrome into persistent context — cookie-factory pattern reference |
| **firecrawl-build-*** | `firecrawl` (official) | #4 | Scrape/search/extract integration patterns (SaaS behind it — patterns transfer, service doesn't) |
| **screenshots** | `Shpigford/skills` | #8 | Marketing screenshots via Playwright — simple reusable pattern |
| **superpowers** (brainstorming / writing-plans / executing-plans) | `obra/superpowers` | meta | Plan-execute loop skills — useful for structuring the modernization work |
| **finding-unknowns-skills** | `Neeeophytee/finding-unknowns-skills` | meta | 8 meta-skills (blindspot pass, reference hunt, pre-merge quiz) for coding-agent quality |

**Notable gaps (as expected):** zero anti-detection/stealth/captcha skills in the mainstream lists — that domain is covered by `docs/scraping-wiki/` + our own authoring. Observability options exist (Sentry skills) but plain structured logging fits better.

**Table 2.6a — ComposioHQ/awesome-claude-skills (2026-08-15, ★72.5k):**

| Skill | Source | Maps to | Notes |
|---|---|---|---|
| **Chrome Relay** | `chrome-relay.kushalsm.com` (npx + Chrome extension; **no GitHub repo — unverified**) | #8 | Drives the user's already-open Chrome session (cookies, SSO, extensions, localhost) via local CLI bridge — no Playwright fixtures. Conceptually matches our browser-use/CDP e2e approach |
| **Full-Page Screenshot** | `LewisLiu007/full-page-screenshot` (★12, verified) | #8 | Zero-dependency CDP full-page screenshots — tiny utility for verification evidence |
| **article-extractor** | `michalparkola/tapestry-skills-for-claude-code` | #4 | Extract full article text + metadata from web pages — complements trafilatura for detail-page prose |
| **test-driven-development** | `obra/superpowers` | #5 | TDD-before-implementation discipline — fixes the zero-tests pain point |
| **recursive-research** | `Anjos2/recursive-research` | #10 (concept) | Disk checkpointing to survive context compaction — resume pattern reference |
| **CSV Data Summarizer** | `coffeefuelbump/csv-data-summarizer-claude-skill` | #6 (utility) | Auto-analyzes CSV with visualizations — our current output format; handy for QA of scraped data |
| **Skill Creator / Skill Seekers** | in-repo `./skill-creator/` + `yusufkaraaslan/Skill_Seekers` | meta | Authoring guidance + auto-convert docs→skills — directly useful for the 4 skills we must author |
| **LangSmith Fetch** | in-repo `./langsmith-fetch/` | observability | Fetch/analyze LangChain traces — agent observability reference |

Confirmed-again (already in the main §2.6 table): `lackeyjb/playwright-skill`, anthropics `webapp-testing`. Not relevant from both lists: Composio 78-app automation pack (CRM/comms), postgres skill (we're MongoDB), aws-skills, OKX crypto skills.

**Table 2.6b — mcpservers.org web-scraping category (2026-08-15):**

| Skill | Source (verified) | Maps to | Notes |
|---|---|---|---|
| **browser-act** ⭐ | `browser-act/skills` (★5,385 · MIT · 🕒 active 2026-08-15) | #1, #7, #8, #9 | CLI browser automation with **3 progressive anti-bot layers**: environment (stealth fingerprints + TLS rotation + proxy switching) → execution (`solve-captcha`, `stealth-extract`) → human (`remote-assist` — live URL takeover, agent continues after). **Three modes**: `chrome` (CDP-attach to real Chrome / profile import), `stealth` privacy (fresh fingerprint per session), `stealth` fixed identity (stable fingerprint+IP — = our per-jar model). Install: `uv tool install browser-act-cli` + `npx skills add browser-act/skills`. Cloud mode = paid; local skill mode is MIT. `remote-assist` maps directly onto our manual-solve flow |
| **anti-detect-browser** | `antibrow/anti-detect-browser-skills` (★8, small) | #9 | SDK (Python + Node) launching Chromium with **real-device fingerprints frozen at creation, replayed byte-for-byte** per profile — coherent identity, honest about limits ("not a guaranteed bypass"); explicit acceptable-use policy. Small project — evaluate only if driver benchmark needs a fallback |
| **defuddle** | `kepano/defuddle` (★8,979, TS) | #4 | Extract main page content as clean Markdown — token-saving extraction, complements trafilatura for detail-page prose; also a CLI |
| **just-scrape** | `scrapegraphai/just-scrape` (★48) | patterns | Official ScrapeGraphAI CLI skill — wraps paid API/credits. Patterns only (consistent with §2.1 verdict) |
| **agent-browser** | `inference.sh` skill (3 copies listed: 101-skills/qu-skills/halt-catch-fire) | #8 | Cloud-based browser automation via inference.sh — paid inference; note only |
| **firecrawl-*** (18 skills) | `firecrawl` official | patterns | SaaS skills (company dirs, lead-gen, monitor, SEO audit…) — paid API; patterns only |
| **deep-research** | `samber/deep-research` | meta | Parallel web search + multi-source validation + cited reports — **useful companion for the deep-research agent prompt** (original prompt not retained) |
| **audit-website** | `squirrelscan` | QA | Site audit CLI (SEO/perf/security/accessibility) — not for sarı site; QA-adjacent only |
| **develop-userscripts / use-my-browser** | `xixu-me` | #8 | Tampermonkey userscript dev + drive user's own browser — context |

**Quality standards worth adopting for our own authored skills** (from the VoltAgent list's §Skill Quality Standards): 3rd-person descriptions with match keywords · progressive disclosure (frontmatter <100 tokens, body <500 lines, load refs on demand) · no absolute paths · scoped tool declarations (no blanket `tools: ["*"]`).

**CLI-skill benchmark reference:** `RunMintOn/Agent-Browser-Bench` compares agent-browser / playwright-cli / browser-act — read before picking among these.

**Recommended install set** (into `~/.pi/agent/skills/`, priority order):

| Pri | Skill | Source | Covers |
|---|---|---|---|
| 1 | playwright | `openai/skills` → `skills/.curated/playwright/` | #1 core automation |
| 2 | webapp-testing | `anthropics/skills` → `skills/webapp-testing/` | #8 e2e verification |
| 3 | modern-python | `trailofbits/skills` → `plugins/modern-python/skills/modern-python/` | #5 tooling + testing |
| 4 | mongodb-schema-design, mongodb-connection | `mongodb/agent-skills` | #2 storage migration |
| 5 | pytest | `testmu-ai/agent-skills` → `pytest-skill/` | zero-tests fix |
| 6 | playwright-skill (70+ patterns) | `testdino-hq/playwright-skill` | #1/#8 depth when needed |
| 7 | **scrapling-official** | `D4Vinci/Scrapling` → `agent-skill/Scrapling-Skill/` (**v0.4.8** — corrected 2026-08-16; requires `--ai-targeted` for CLI) | #3/#4/#10 — anti-bot fetch, adaptive selectors, spiders |
| 8 | **browser-act** (candidate) | ~~`browser-act/skills` (★5.4k, MIT)~~ — **SCRAPPED 2026-08-16**: engine is account-gated (API key required even for local chrome-direct); user declined service signups. Skill + CLI uninstalled | ❌ removed |

**Gaps to author ourselves (no existing skills):** anti-detection-stealth (#3), captcha-challenge-handling (#7), browser-driver-lifecycle (#9), resume-crash-recovery (#10) — draw on scraping-wiki + CloakBrowser `human/` + Crawlee patterns. **+ per research report (2026-08-16):** scraper-operations (leases, scheduler, checkpoints, retries, run manifests), inventory/data-quality (snapshots, first/last seen, reconciliation, anomaly thresholds), observability (structured events, metrics, alerts, evidence bundles) — these outrank another stealth skill.

### 2.7 Scrapfly evaluation (2026-08-15)

**Platform** (scrapfly.io — paid SaaS, NOT adopted; project avoids paid scraping APIs): Web Scraping API with `asp` (anti-scraping-protection bypass), Extraction API (rules/templates/LLM extraction), Cloud Browser (CDP, captcha solver, session resume, human-in-the-loop), Crawler API, Screenshot API, MCP server, agentic CLI. **Transferable patterns** (not the service): session-ID reuse + sticky proxy, block-detection/Classify layer, captcha-solver fallback, human-in-the-loop, session resume.

| OSS item | Verdict |
|---|---|
| **scrapfly/skills** (12 SKILL.md: scraper/browser/crawler/extraction/rpa/screenshot/alerting/cli/sdk-*) | **Platform-bound** — every skill wraps the paid API. Not installable for us. Exemplary format though (frontmatter + when-to-use + API reference tables) — matches the adopted quality standards. **Per-skill mining value** (see below) |
| **scrapfly/scrapfly-scrapers** (★1,062, Python, active) | ⭐ **Reference implementation** — 74 open-source scrapers; real-estate cluster (rightmove, zoopla, zillow, realtor, redfin, seloger, leboncoin, immowelt…) is structurally closest to sarı site (listing grid + price filters + pagination). **No sarı site / no Turkish sites.** Mine for pagination, rate-limit, and anti-bot handling patterns |
| **scrapfly/Antibot-Detector** (★362, JS/MV3 Chrome ext) | ⭐ **Detection-layer reference** — identifies CAPTCHAs (reCAPTCHA/hCaptcha/FunCaptcha/GeeTest/**Turnstile**) and anti-bot systems (Cloudflare, Akamai, DataDome, **PerimeterX**, Shape, AWS WAF, Imperva, Kasada) + fingerprint techniques. **Corrected 2026-08-16**: accuracy unverified (no TP/FP benchmark); installs JS hooks at `document_start` → **separate diagnostic profile only**, never in the production path; licence **NPOSL-3.0** — review before any bundling |
| **scrapfly/fingerprint-generator** (★148) | Browser fingerprint data generator — reference for #3 anti-detection (our fingerprint patching) |
| **scrapfly/creepjs** (★1) | Creepy device/browser fingerprinting test site — **diagnostic only** (2026-08-16 correction: not a pass/fail gate; use "fingerprint values internally coherent and stable where intended" instead) |
| **scrapfly/ja3** (Go) | JA3 TLS fingerprint package — reference for the tls-impersonation skill |
| SDKs (python/ts/go/rust), scrapfly-cli, scrapfly-mcp | Platform wrappers — patterns only |

**Per-skill breakdown (all read, 2026-08-15):**

| Skill (lines) | What it contains | Mining value for us |
|---|---|---|
| scrapfly-agent-rules (131) | ⭐ Best content: soft-block recovery flow (`web_scrape` → `check_if_blocked` → retry `asp=true` → escalate `browser_unblock`), stateless-vs-browser decision rules, snapshot-after-DOM-mutation, alert threshold grounding | Directly transferable to our block-recovery logic (`is_login_page` + Turnstile retry ladder); one-tool-per-turn discipline for CDP agents |
| scrapfly-alerting (288) | Threshold alerts on account metrics: discover→preview→create flow, 0–2 fires/day calibration rule | Alert-design principles for our observability gap |
| scrapfly-scraper (327) | ScrapeConfig: `asp`, `session` reuse, `session_sticky_proxy`, country pools, `render_js`, JS scenarios | Session+sticky-proxy pattern for our cookie pool (#3) |
| scrapfly-extraction (387) | 3 extraction methods (prompt/model/template), inline vs saved templates w/ version history + URL scoping | Template-based extraction design for `parse_page()`; versioned template pattern for selector configs |
| scrapfly-browser (387) | Cloud Browser via Python Playwright: session resume, human-in-the-loop, debug mode | Browser lifecycle patterns (#9) |
| scrapfly-crawler (336) / rpa (220) / screenshot (202) / cli (427) / sdk-* (~110 each) | API references for platform products | Low direct value (platform-bound) |

**Captcha-detection pattern extracted (from luminati-io README snippet):** per-provider DOM selector table + success-selector verification:

```js
DataDome: { selector: '#datadome-captcha', success_selector: '#captcha-success' },
reCAPTCHA: { selector: '.g-recaptcha', success_selector: '.recaptcha-success' },
hCaptcha: { selector: '.h-captcha', success_selector: '.hcaptcha-success' },
PerimeterX: { selector: '#px-captcha', success_selector: '#px-success' },
CloudflareTurnstile: { selector: '.cf-turnstile', success_selector: '.cf-success' },
FunCaptcha: { selector: '.funcaptcha', success_selector: '.funcaptcha-success' },
GeeTest: { selector: '.geetest-captcha', success_selector: '.geetest-success' }, ...
```

Apply to our block-detection upgrade: detect via container selector → solve → **poll success selector** (`check_timeout` interval) to confirm. ⚠️ Values are marketing-grade/unverified — for sarı site use the verified recon facts instead: Turnstile = explicit-render (`#cloudflareTurnStileSiteKey`, iframe from challenges.cloudflare.com), PX = `window.PX` API + `_px3` cookie (no `#px-captcha` observed on browse pages).

**Captcha-service ladder (updated 2026-08-15, service-based options):**
1. **NopeCHA** — Turnstile (Token API) + PerimeterX + all majors; free daily tier; works via extension + API
2. **2captcha** — official client `2captcha/2captcha-python` (NOT solvecaptcha-python — that's the solvecaptcha.com vendor). Turnstile supported at **US$1.45/1,000** (2026); standalone widgets + Cloudflare Challenge pages; Challenge flow requires the returned User-Agent |
3. **unicaps** — gateway for 2captcha/anticaptcha; **no Turnstile** (corrected 2026-08-16) |
4. capmonster direct — Turnstile per its docs unverified (NopeCHA table said no) |

**Turnstile token semantics (corrected 2026-08-16):** tokens are **single-use and valid 300 s** (Cloudflare docs). The "UA-bound" claim was **overstated** — no universal UA-binding rule; the narrower rule: 2Captcha's Cloudflare-Challenge flow requires the returned UA, and passing the session's UA is still good practice. Token integration: `sitekey` (read live from `#cloudflareTurnStileSiteKey`) + `pageurl` + optional `action`/`data` → inject into Turnstile hidden input/callback.

**Captcha-solving technique toolbox (skill #7):** prevention (warm session, homepage-first) · **challenge on index page = stop/degrade signal (default stance)** · manual solve (current flow) · service API (2captcha-python / NopeCHA — login-only, optional, permission-dependent) · audio-transcription (Buster technique) · LLM-vision (ai-captcha-bypass technique) · selector-table detection + success-selector polling (luminati pattern) · PX mechanics (Pr0t0ns: `_pxhd` whitelist token, VM-obfuscated challenge, per-profile fingerprint binding).

**PerimeterX reverse-engineering research (Pr0t0ns, 2026-08-15):**

| Repo | What it is | Learnings |
|---|---|---|
| **PerimeterX-Reverse** (`Pr0t0ns/PerimeterX-Reverse`) — ★67 · GPL-3.0 · JS · 🕒 active | Progress log of reversing the PX challenge (up to v8.9.6), request-only goal | ⭐ **Best PX mechanics documentation**: `PxAPPID` = site's PX key; challenge script is **obfuscated + VM-protected** (function/variable names change every load, 9k+ lines) — explains why PX is hard to patch; the solve request **whitelists `_pxhd`** (the captcha token) and `_px3` is the session token; payload is encrypted/base64; device fingerprint hash is unique ~1 in 200,000 (CPU, GPU, WebGL/CanvasFP, screen, UA, extensions, timezone) |
| **PerimeterX-Solver** (`Pr0t0ns/PerimeterX-Solver`) — ★100 · GPL-3.0 · Python · 🕒 active | Working solver for PX **v6.7.9**: `solve.py` + `fingerprint.py` + `key_map.json` generate valid `_px3` cookies | Proof that PX cookie generation is automatable; hardcoded WEBGL fingerprint values (incomplete reverse); newer versions sold via Telegram. **Not for us**: GPL-3.0, ToS-grey, and our warm-browser path already gets `_px3` silently (recon-verified) — solver only matters if PX starts challenging |

**Operational guidance extracted (validates wiki + recon):** (1) residential/high-quality IPs reduce PX prompts; (2) "undetected" webdriver libs (selenium/playwright/puppeteer variants) are ~99% detectable by PX — our rayobrowse/CloakBrowser real-Chromium approach is the right layer; (3) unflagged TLS + consistent device fingerprint across requests (matches cookie-factory + TLS findings); (4) PX binds fingerprint to profile → cookie pools must stay per-profile.

### 2.8 tjaycodes4you (`TJ Oludemi`, Oakville CA, motionlabs.ng) — reverse-engineering goldmine (2026-08-15)

61 public repos, Python/Go/Rust. Background: "billions of requests/week" scale systems. Repo-level finds, most valuable first. **Note: no Google-Maps-bars repo found** — closest is `google-automation` (keyword-result screenshots, unrelated); the bars story may be a different person/tutorial.

| Repo | What it contains | Value for us |
|---|---|---|
| **cookie-api** (Go) | PX + Akamai cookie-generation API (configs dead; docs intact). `doc/PX.md` = ⭐ **PX fingerprint field map**: `bake\|_px3` action format, `_pxde` device-error events, field numbers — PX59–66 (UA parts), PX91–93 (screen res), PX185/186 (window), PX231/232 (outer dims), PX821–823 (jsHeap memory), PX851 (`performance.now`), PX982/983/986/943 (`sts`/`cls`/`wcs`), PX1054/1055 (script start/end timestamps) | Deepens the Pr0t0ns PX mechanics in §2.3 — exact fingerprint inputs PX reads; checklist for our fingerprint patching (#3, #7) |
| **datadome-documented** (Python) | DataDome solver (worked 2023-07) + archived **unobfuscated** DD script + full check list: screen size, exec-time, webdriver/eval-lib checks, timezone, plugins, `eva` length check, audio/video support, browser-specific elements, USB | ⭐ Check list = template for our anti-detection verification matrix; "search the unobfuscated script for the variable" = reverse-engineering method |
| **ghostwire** (Python) — **original: `sofianeelhor/ghostwire` ★89 · MIT · created 2026-06 · active (tjay's repo is a fork)** | Stealth runtime instrumentation: hooks via `Debugger.setBreakpointOnFunctionCall` (invisible to `fn.toString`/monkeypatch checks), CDP over `--remote-debugging-pipe` (no discoverable debug port), `gw_verify` loop — verify your reimplementation against captured ground truth + fresh inputs until diff empty. Full package: `deob` (runtime-rotated string arrays + bytecode VMs), `heap` (search/diff), `dataflow`, `crypto` interception, `origin` tracing, `probes` (network/scripts), **MCP server included** (agent-driven), 13 examples (live_patch, deob_vm, heap_search, oracle_demo…). CLI: `python3 -m ghostwire URL --seconds 5 --grep token --out trace.json`. `evaluateOnCallFrame` reads the actual closure (not an isolated world); flat-mode auto-attach follows workers + OOPIFs; zero-dep core | Research tool for hostile JS (PX/init.js) if we ever need deep reversal; also a pattern for our own detection-hook needs; MCP mode = agent-integratable |
| **rnet** (Rust, fork of wreq-python) | HTTP client with **customizable TLS, JA3/JA4, HTTP/2 fingerprints** (BoringSSL), async+blocking, cookie store, proxies | Alternative to curl_cffi for hybrid-scraping/tls-impersonation; `requestSpeedTest` (★80) proves 20k RPS |
| **ReCaptcha-VM** | reCAPTCHA VM-payload sandbox approach: `/anchor` bytecodes (base64+XOR), VM = value gen + encryption, outside = encoding/ordering/encryption; targets `/reload` + `/userverify` | reCAPTCHA internals — not our blocker; reference depth for skill #7 |
| **Geetest-Analysis** + **geeTestSolver** (Go, ★11) | Geetest challenge flow notes (slide/icon-crusher/gobang), request-based + solver | Not our blocker; pattern reference |
| **awswaf-solver-api** | AWS WAF reverse + FastAPI wrapper | Not our blocker; API-wrapper pattern |
| **aboutYouM** (Python, ★7) | **API-discovery tactic**: found internal aboutyou domain endpoint returning millions of product JSONs in one request (patched next day) | ⭐ Tactic for modernization: hunt sarı site's internal/mobile API before scraping HTML (server-rendered per recon, but app/mobile API may exist) |
| **kasada**, **SlideCaptcha**, **basic-loader** (CF cookie loader), **TLS-Fingerprint-API** (Go, CycleTLS), **utls** fork, **bot-detector**, **powhttp-mcp**, **visiblev8** | Kasada reverse (incomplete), slide solver, headless CF cookie harvester, clienthello spoofing, UaTLS fork, detection playground, HTTP-debug MCP, instrumented V8 | Context/reference; basic-loader ≈ our cookie-pool warmup concept |

**Net impact:** (1) PX field map + DataDome check list → concrete inputs for anti-detection verification matrix in skill #3; (2) ghostwire → the tool to reach for if PX/Turnstile behavior needs ground-truth analysis; (3) aboutYouM API-discovery tactic → check for sarı site internal API during modernization; (4) rnet/wreq → curl_cffi alternative for TLS impersonation.

**Deep-dive: the Rust HTTP client family (upstream = `0x676e67/wreq` ★974 Apache-2.0 + `wreq-python` ★1,424, both active 2026-08-15; tjay's `rnet` is a fork):**
- ⭐ **Modern TLS emulation, not string spoofing**: "JA3/JA4/Akamai cannot be reliably emulated with simple fingerprint strings… wreq provides fine-grained control over TLS and HTTP/2 extensions and settings" — extension-level emulation (the BrowserForge-class approach), with **100+ maintained browser device profiles** (e.g. `Emulation.Chrome149`).
- Full Python feature set: async+blocking clients, cookie store, redirect policy, proxy rotation, pooling, streaming, WebSocket, BoringSSL, mTLS, free-threaded safety.
- **Why it was thought to be the key (hybrid scraping)**: browser does clearance → wreq bulk-fetches with a matching Chrome profile + cookies → correct TLS fingerprint without a browser per request. ⚠️ **Corrected 2026-08-16 (research report)**: predefined profiles are **Chrome146–149 only — no 150/151** ⇒ **no exact match for CloakBrowser v150**; "149 ≈ 150" is unverified and must be measured (full ClientHello/ALPN/H2-settings/headers, not JA3 alone). **wreq is DEMOTED from the default path** — browser-only first; hybrid only after a runtime-SLO miss and a one-request G2b identity experiment. (rayobrowse-Chromium-146 ↔ wreq-Chrome146 remains the one potentially exact match.)
- Cost: Rust toolchain needed to build (sdist installs via rustup); Apache-2.0 permissive. Benchmarked 20k RPS (requestSpeedTest).

---

### 2.9 Emlakjet residential rental recon — live browser (2026-08-17)

- **Emlakjet:** `https://www.emlakjet.com/kiralik-konut` rendered roughly 41k listings, 30 `article[data-listing-id]` cards per page, and a visible 50-page cap per geographic route. The country/province pages expose province and district/neighborhood rental URLs; large scopes must be subdivided to avoid silently collecting only the first 1,500 cards. The robots policy disallows `?filtreler=*`, so the scraper uses only `?sayfa=`.
- **Operational policy:** the adapter uses a normal visible browser, homepage-first navigation, serial pacing, ID deduplication, dated CSV/checkpoint files, and a stop signal for challenge pages. It does not solve/bypass CAPTCHA, open detail pages, or export advertiser/contact/photo fields. Cards marked explicitly `satılık`/`satlik` are rejected defensively even when found on a rental route.

## 4. Skill Registry (what the coding agent should be able to do)

### Top 10 Skills Needed

| # | Skill | Why / tool anchors |
|---|-------|--------------------|
| 1 | **playwright-automation** | Core driver: async API, selectors, waits, CDP-over-WebSocket (rayobrowse) |
| 2 | **mongodb-persistence** | Replace CSVs: upsert on `ilanId`, TTL/indexes, schema |
| 3 | **anti-detection-stealth** | Fingerprint patching, human motion (**CloakBrowser `human/` as template**), cookie factories |
| 4 | **html-parsing-extraction** | Selector hardening (**parsel/selectolax/chompjs**), recover ilan ID/link (**dateparser** for dates) |
| 5 | **python-refactoring** | Split the monolith into modules, type hints |
| 6 | **data-validation-schema** | Pydantic models, **price-parser** (drift fix), dedup |
| 7 | **captcha-challenge-handling** | Turnstile explicit-render solver, manual fallback, **2captcha-python (official) / NopeCHA** service fallback (login-only, permission-dependent; tokens single-use/300 s), selector-table detection |
| 8 | **e2e-browser-testing-computer-use** | Verify scrapers against live site (browser-use / replay) |
| 9 | **browser-driver-lifecycle** | Driver matrix (rayobrowse / CloakBrowser / camoufox), Docker, CDP session mgmt, version pinning |
| 10 | **resume-crash-recovery** | Idempotent checkpoint/resume, per-listing `ilanId` tracking (**Crawlee** patterns) |

### Honorable Mentions
Observability/structured logging · Scheduling (daily runs; celery/RQ/huey) · Async-python · Docker deployment.

### Related Recommendation Set (three-skill skeleton)
1. **`playwright-scraper`** — Playwright + anti-detection + pagination → structured JSON/NDJSON
2. **`mongodb-loader`** — upsert/dedup/schema (pymongo/mongoose)
3. **`browser-use-tester`** / **`computer-use-tester`** — verify scrapers: run flow, screenshot-assert, replay actions

### Search Keywords
Scraping: `playwright`, `puppeteer`, `selenium`, `beautifulsoup`, `scrapy`, `web-scraping`, `anti-bot`, `stealth`, `cloudflare`, `turnstile`
Storage: `mongodb`, `pymongo`, `mongo-upsert`, `deduplication`
Drivers: `webdriver-manager`, `chromedriver`, `selenium-grid`, `docker-selenium`, `standalone-chrome`, `browser-profile`, `headless-browser`, `browser-pool`
Computer use: `computer-use`, `browser-use`, `ui-tars`, `skyvern`, `steel-browser`, `vision-based-automation`, `gui-agent`
Testing: `playwright-test`, `pytest-playwright`, `visual-regression`, `screenshot-testing`, `e2e-testing`, `action-replay`, `llm-e2e`
MCP/skills: `playwright-mcp`, `browser-mcp`, `SKILL.md`, `agent-skills`, `opencode-skills`, `awesome-claude-skills`
GitHub topics: `topic:web-scraping`, `topic:computer-use`, `topic:agent-skills`, `topic:playwright`; search `"SKILL.md" <tool>`.

### Suggested skill refinements from research

| Skill | Refinement |
|---|---|
| **anti-detection-stealth** | Adopt CloakBrowser `human/` parameter catalog (Bézier mouse, mistype keyboard, scroll physics); cookie-factory details (profile binding, DisableCookieTransport) |
| **html-parsing-extraction** | Evaluate parsel/selectolax; LLM self-healing repair loop (ScrapeGraphAI pattern: syntax→exec→schema→semantic) |
| **browser-driver-lifecycle** | Driver risk matrix: rayobrowse (closed-source beta) vs CloakBrowser (proprietary binary) vs camoufox (OSS) |
| **NEW: hybrid-scraping** | Browser-for-clearance + **wreq/curl_cffi** for bulk; TLS fingerprint must match the clearing browser (rayobrowse Chromium 146 → matching wreq profile); cookie handoff from browser session |
| **NEW: tls-impersonation** | **wreq** (extension-level TLS/HTTP2 emulation, 100+ profiles) or curl_cffi; JA3/JA4 basics; cite HPBN TLS chapter |
| **NEW: inventory-tracking** | Listing time-series in MongoDB (requires ilanId extraction) |

---

## 5. Status

- [x] Registry created (2026-08-15) + renamed to TECH-STACK-SEARCH.md (2026-08-15)
- [x] Site 1: ScrapeGraphAI — evaluated, pattern extracted
- [x] Site 2: CloakBrowser — evaluated, human/ template + driver candidate → **G0 FAILED 2026-08-16 (Turnstile "Doğrulama Başarısız" even on vanilla flow; free binary = v146 not v150); NOT ADOPTED**
- [x] Site 3: awesome-web-scraping — evaluated, 8 shortlist tools + reference links
- [x] Site 4: VoltAgent/awesome-agent-skills — evaluated, 12 skill picks verified (SKILL.md confirmed)
- [x] Site 5: ComposioHQ/awesome-claude-skills — evaluated, +8 additions (4 novel: Chrome Relay, Full-Page Screenshot, article-extractor, TDD)
- [x] Site 6: Scrapfly — evaluated (docs + org): skills repo platform-bound; gems = scrapfly-scrapers (74 OSS scrapers) + Antibot-Detector + fingerprint-generator
- [x] Ad-hoc evaluations: jsoup (§2.2, not adopted — Java), Buster (§2.3, not applicable — reCAPTCHA-audio only), CloakBrowser `human/` (driver + anti-detection template)
- [x] Ad-hoc evaluation: ai-captcha-bypass (§2.3 — LLM-vision captcha technique noted; not adopted: no Turnstile/PX support, Selenium, unclear license)
- [x] Ad-hoc evaluation: luminati-io/perimeterx-captcha-solver (§2.3 — marketing-only repo; extracted captcha-detection selector-table pattern)
- [x] Ad-hoc evaluation: Pr0t0ns PerimeterX-Solver + PerimeterX-Reverse (§2.3 — PX mechanics doc: `_pxhd` whitelist token, VM obfuscation, fingerprint uniqueness; solver exists for v6.7.9 but not adopted)
- [x] Ad-hoc evaluation: NopeCHA (§2.3 — top service-based captcha option: Turnstile+PX support; 2captcha/capmonster lack Turnstile; repo is docs-only)
- [x] Reference: OpenAI crawler ops + LLM-extraction economics (§2.5 — UA/robots.txt hygiene patterns; LLM-only-for-small-tasks rule)
- [x] Ad-hoc evaluation: solvecaptcha-python (§2.3 — official 2captcha client, **Turnstile verified in code**, corrects NopeCHA table; token-injection pattern)
- [x] Goldmine deep-dive: tjaycodes4you (§2.8 — PX field map via cookie-api, DataDome check list, ghostwire instrumentation, rnet TLS client, API-discovery tactic)
- [x] Deep-dive: wreq/wreq-python (§2.8 — upstream ★1,424 Apache-2.0; extension-level TLS emulation + 100+ profiles; prime hybrid-scraping client; profile must match rayobrowse Chromium 146)
- [x] Integration blueprint: §3.1 — CloakBrowser + wreq bulk + NopeCHA/solvecaptcha auto-solve + verification matrix (Antibot-Detector/creepjs/DD checklist/PX field map) + ghostwire for deep RE; migration order + risks listed
- [x] Site 7: Scrapling (§2.1 + §3.1 parallel track — ★74k; adaptive selectors, spiders pause/resume, official agent skill; head-to-head benchmark vs CloakBrowser+wreq)
- [x] Site 8: Pydoll (§2.4 — ★7k MIT; wiki-tested 0% vs strict Turnstile; features noted: worker-propagating fingerprints, session HTTP, Pydantic extract; not in driver benchmark)
- [x] Site 9: mcpservers.org web-scraping category (§2.6 — browser-act ★5.4k install candidate w/ 3-layer anti-bot + remote-assist human handoff; antibrow; defuddle; just-scrape; deep-research; Agent-Browser-Bench reference)
- [x] Tool metadata verified via GitHub API (stars/license/lang/activity)
- [ ] More sites from user (search log grows)
- [x] **Beymen tech scraper audit + repair (2026-08-18)** — verdict: **scraper WAS broken (silent truncation)**: `InflationItems/Codes/Technology/scraper.py` hard-capped at `range(1, 201)` (200 pages × 48 = 9,600 rows). Catalog outgrew the cap on ~Jun 17 (rows: 8.5–9.4k in May/early Jun → exactly 9,600 every day since) — API reports `totalPageCount=222`/`totalItemCount=10,614` and the site itself displays “10614 Ürün”; ~1,056 products (~10%) were silently missed daily, incl. e.g. `LOQ 15AHP10 … 24GB` @ 60,209 TL (live site search confirmed present). Fix: (1) **dynamic pagination** — read `data.totalPageCount` from page-1 response, loop until last reported page (hard safety cap 500, empty-page break kept); (2) **in-memory dedup by `productId`** (never by name — distinct variants legitimately share name+price; a fast API pass has 0 repeated productIds, but the ~10-min crawl with 1.5–3.5 s sleeps lets the live catalog shift so one product can reappear on a later page; verified 214+ same-name/same-price pairs in pages 1–200 are *different* productIds). CSV schema unchanged (`product-name,product-price`, utf-8-sig) — `Inflations/Codes/Technology/inflation.py` + downstream readers unaffected. (3) **seleniumbase UC port-9222 collision fix**: seleniumbase's undetected launcher probes `127.0.0.1:9222` and treats non-200 as “port free”, so a user Chrome with remote debugging (e.g. chrome-relay) breaks cookie fetch (“cannot connect to chrome at 127.0.0.1:9222”); `get_stealth_cookies` now detects that case and fakes a 200 probe so seleniumbase picks a random free port (restored in `finally`; 9222-free path untouched). Verified end-to-end twice (full runs): ~10,5xx–10,614 rows, 0 true duplicates, 0 variant loss, previously-missing products present. Verification script: `scripts/verify_beymen_pagination.py` (removed 2026-09-07 in the verify-script cleanup; scraper verification went back to running the scraper. It bypassed the cookie step via empty cookies — API serves cookieless today, may change). NOTE: Aug-13 file has 9,408 rows = 196 pages — early stop (403/error mid-run), by-design partial save.
- [ ] Skills to be installed into `~/.pi/agent/skills/` — install set defined in §2.6 (6 installs + 4 to author)
- [x] Skills installed so far: **playwright, webapp-testing, modern-python, mongodb-schema-design, mongodb-connection, playwright-skill (testdino), full-page-screenshot, test-driven-development + 11 meta-skills** (agent-interface-design, blindspot-pass, brainstorm-prototypes, change-quiz, context-audit, implementation-notes, implementation-plan, interview-me, pitch-packager, progressive-disclosure, reference-hunt) — remaining: pytest (testmu-ai), scrapling-official
- [x] **browser-act SCRAPPED (2026-08-16)**: account-gated engine (API key required even for local chrome-direct) — user declined service signups; skill + CLI uninstalled. ⚠️ cookie-sync similarly requires BROWSERBASE_API_KEY (paid) — dormant unless Browserbase is adopted
- [ ] Skill set validated against a live modernization run
- [x] **Telecom tariff scraper (2026-10-08)** — new `InflationItems/Codes/Telecom/scraper.py` (cron server job `telecom`, `deploy/scraper-server/`) for TÜİK `0832001` (Cep telefonu görüşme ücreti): Turkcell, Vodafone, Türk Telekom, NetGSM; all tariffs + add-ons, commitment price and no-commitment `list_price`. Stateless path only (no browser). Türk Telekom listing pages render 12 cards and page through the robots-disallowed `/_layouts/…/CardFilter` XHR, so its URLs come from `sitemap.xml` and prices from detail-page JSON-LD. Calculator-compatible header (`product_name`, `price`); not yet wired into `turkey_inflation.py`. Recon + selectors: `docs/site-analysis/telecom/NOTES.md`.
- [x] **Repair price scraper (2026-10-09)** — `InflationItems/Codes/Telecom/repair.py` (cron server job `repair`) for TÜİK "Bilgi ve iletişim ekipmanı bakım / onarım ücreti": Apple (official out-of-warranty estimate API, iPhone/iPad/Watch/AirPods), Samsung (official recommended fees), Huawei (official spare-part price API), GSM İletişim (independent shop). Collects everything each source lists until the basket is decided.
- [x] **Streaming subscription scraper (2026-10-09)** — `InflationItems/Codes/Telecom/streaming.py` (cron server job `streaming`) for TÜİK "Dijital içerik / streaming platform aboneliği": 12 services, one public page each, plain HTTP with a Turkish `Accept-Language` (YouTube/MUBI localise plan names and prices). Trial/first-month promos (Spotify "İlk 1 ay ₺0", TOD "İlk Ay 9₺") are skipped in favour of the regular price. tabii Premium is read from the rendered page with one headless Chrome visit (its price is filled client-side). Not collected: Exxen, Hepsiburada Premium, Paramount+. 2026-10-22: MUBI moved from the IP-geolocated page JSON to `api.mubi.com/v4/subscription_plans` with `Client-Country: TR` after the US GitHub runner wrote USD prices; non-TRY plans now fail the service instead of being written.
- [x] **Home internet scraper (2026-10-08)** — `InflationItems/Codes/Telecom/internet.py` (cron server job `internet`) for TÜİK `0833001`: Superonline (sitemap → `GetCampaignDetail.offers[]`), Vodafone Net cards, Kablonet tables (turksatkablo.com.tr; AIA intermediate added to the certifi bundle because the server sends only its leaf cert), Milleni card data-attributes, TurkNet `/tarifelerimiz` via cookie factory (headless undetected-Chrome → `__cf_bm` + UA → curl_cffi; the TLS fingerprint decides: every curl_cffi 0.15 profile gets 403, the 0.16 newest `chrome` profile passes cookieless), Türk Telekom `evde-internet` sitemap detail pages. Closed TT offers ("müşteri alımına kapatılmıştır") and expired Superonline campaigns are skipped. **GIBIRNet added 2026-10-22** as a seventh provider (no browser: server-rendered cards + RSC `packagePrices`; the prepaid campaign is skipped after its stated end date).
- [x] **08_Communication layout (2026-10-11)** — tech + telecom scrapers follow the upstream TÜİK 01-13 layout: code `InflationItems/Codes/08_Communication/<Retailer>/` (telecom code `08_Communication/Telecom/`), data flat `InflationItems/Datas/08_Communication/<Retailer>/*.csv` (no Internet/Streaming/Repair sub-folders). Home internet and repair files carry a kind suffix (`vodafone_internet_*`, `huawei_repair_*`) because they share retailer folders with mobile tariffs / tech products. `turkey_inflation.py` reads the sector as `08_Communication` and keeps telecom CSVs (`operator` column) out of the pool.
- [x] **Marketplace grouping (2026-11-28)** — multi-seller marketplaces (pazaryeri) sit outside the TÜİK sector folders, because one platform covers many item codes and does not belong to 08 alone: code `InflationItems/Codes/Marketplace/<Pazaryeri>/`, data `InflationItems/Datas/Marketplace/<Pazaryeri>/*.csv`. Members: PTT AVM (moved out of `08_Communication/PttAvm`) and n11 (2026-11-28); Hepsiburada belongs here when it is added. Own-stock retailers (Vatan, Beymen, Samsung, …) stay inside their sector folder.

---

## 2.10 Agent-environment browser/search evaluation (2026-09-02)

Evaluation for the *agent's own* web workflow (Exa + browser routing), not the scraper stack — logged per AGENTS.md convention.

| Tool | Verdict (agent use) | Evidence |
|---|---|---|
| **Exa API** (`api.exa.ai/search`, Bearer auth) | ⭐ Primary search — semantic, structured, cheapest | Verified live; ~$0.007/search; highlights/text modes; free $20 + $10/mo credits |
| **Obscura** (`h4ckf0r0day/obscura`, Rust, Apache-2.0, ★24k) | ⭐ Primary browser for page reads — zero-dep binary, markdown dumps, built-in stealth | Installed `~/.local/bin` v0.2.1; stealth fingerprint verified (webdriver=false, Chrome/143 UA); **emlakjet.com/kiralik-konut passed with stealth (real listings, 42k ads)**; sahibinden.com still Cloudflare-walled; young engine (2026-04), long-tail CSS risk |
| **camoufox-cli** (`Bin-Huang/camoufox-cli`, MIT, ★340) | Candidate specialist for hard anti-bot walls (sahibinden-class) | Camoufox engine proven (wiki + DEV article: Turnstile green check ~7s); Firefox-class runs in WSL with local-lib fix; not yet installed |
| **playwright-cli** (chromium/firefox) | Backup browser | Works from WSL; vanilla = detectable on protected sites |

**Routing:** Exa → search · Obscura(--stealth) → pages · camoufox-cli → hard walls (pending) · playwright-cli → backup · curl → plain fetches.


---

## 3.1 Emlakjet CI hardening (2026-09-02)

Fix for the Emlakjet rental scraper failing on GitHub Actions (`ReadTimeoutError` on
the Selenium wire at `localhost:<port>` after ~4 min, i.e. Chrome stopped answering).

Root causes observed:
- Brute symptom: browser hang → Selenium's default **120 s wire read timeout** kills
  the job; no recovery path existed.
- Container/chromedriver flags missing on the runner: no `--disable-dev-shm-usage`
  (tiny `/dev/shm` crashes Chrome) and no `--no-sandbox`.
- `pageLoadStrategy=normal` lets `driver.get()` block indefinitely on slow
  trackers/subresources.
- Checkpoints lived under `InflationItems/Codes/HousesRent/Emlakjet/checkpoints/` = gitignored and
  the workflow never passed `--resume` → every run crawled from scratch, and any
  mid-run session death wasted the whole crawl.

Applied (files):
- `InflationItems/Codes/HousesRent/browser.py`:
  - stability args (`--disable-dev-shm-usage`, `--no-sandbox`, `--disable-gpu`,
    background/extension/sync off) for launched drivers;
  - `pageLoadStrategy=eager` for launched (non-attach) sessions;
  - wire command timeout lowered to 90 s (`_configure_driver`), script timeout 45 s;
  - `_run_bounded()` watchdog (daemon thread + deadline, raises `DriverStall`);
  - `BrowserSession` — owns the driver, runs each page under the watchdog, discards
    the dead session, starts a fresh driver via factory, retries the page up to
    `max_retries` (default 3); `ChallengeDetected` is never retried.
- `InflationItems/Codes/HousesRent/Emlakjet/scraper.py`:
  - `scrape()` now takes `driver_factory`/`max_page_retries`/`page_timeout` and uses
    `BrowserSession`; legacy `driver`+`load_page` injection still supported (tests);
  - CLI: `--max-page-retries`, `--page-timeout`; launched drivers use a fresh temp
    profile (`fresh_profile=True`) so restarts never hit profile locks;
  - default checkpoint moved to `InflationItems/Datas/HousesRent/Emlakjet/state/checkpoint.json`
    (tracked; `checkpoints/` dir name stays gitignored), stamped with
    `checkpoint_date`; `--resume` ignores stale (previous-day) checkpoints and the
    file is deleted after a completed crawl.
- `.github/workflows/emlakjet_scraper.yml`: runs `--resume`; commits the whole
  `InflationItems/Datas/HousesRent/Emlakjet/` dir (CSV + state).
- Per project principle (AGENTS.md), scraper code carries NO unit/smoke tests;
  verification is by running it: headless bounded run 2026-09-02
  (`--start-url /kiralik-konut/isparta --max-pages-per-scope 8`) crawled 8 live
  pages with page-load retries + checkpoint resume intact.

ETL note: emlakjet listing grid is server-rendered (31 `article[data-listing-id]`
cards in raw HTML) — parser checked against live pages 2026-09-02 (30 rows/page,
Isparta total 225 → 8 pages).

---

## 3.2 Shared TÜİK 08 columns + Windows checkpoint rename (2026-10-18)

- Every 08_Communication scraper now writes `product_name, price, category_number,
  sub_category_number` as its first four columns. `category_number` is `8`.
  `sub_category_number` is the 7-digit TÜİK item code from "CPI methodological notes",
  Appendix 1, or `0` for products outside the 08 basket.
- `InflationItems/Codes/08_Communication/tuik08.py` holds the codes and `classify(name, hint)`.
  It uses ordered keyword rules: out-of-basket first, then accessories, then devices.
  Samsung and Huawei map their own site categories instead. Telecom scrapers pass one fixed code
  per scraper through `run(..., sub_category)`. Vatan moved from headerless `name;price` text
  prices to a comma CSV with a header and numeric prices.
- Rules were tuned against the 2026-10-18 Beymen, D&R, Pozitif and Vatan CSVs. Per-bucket random
  samples were checked by hand, for example camera "VR" lenses, the colour "Koyu Kahve", SteelSeries
  "Nova" headsets, and OLED monitors/laptops vs TVs. Expect a few hundred misclassified products per
  day.
- Verified by live runs: full Samsung, Huawei, Pozitif, D&R, streaming, Beymen and BeymenTech runs,
  plus `--limit` runs of mobile, internet and repair, and a Vatan run limited to the TV category.
- `04_Housing/common.py save_checkpoint` retries `os.replace` on `PermissionError`. On Windows the
  rename failed twice mid-crawl (WinError 5) while another process briefly held the checkpoint.
- Emlakjet `--workers N` (default 1): N BrowserSessions run in threads. They share the scope
  queue, `CsvSink` and checkpoint under one `threading.Condition`. A worker with an empty queue
  waits while another worker may still split a scope into children. Each worker visits the
  homepage first and keeps `--delay`, so the per-IP request rate scales with N. The checkpoint now
  records `active_scopes` (list); the old `active_scope` key is still read on `--resume`. Fixed in
  the same change: a province `--start-url` above the page cap was split using the country-level
  province list, which returned only the province itself, so bounded runs collected 0 rows.
  Verified with `--start-url .../isparta --max-pages-per-scope 3 --workers 2`: 13 districts plus
  65 Merkez neighbourhoods, 243 rows / 243 unique ilanIds (site count 243), checkpoint removed on
  completion. The full 2026-10-18 crawl was then resumed with `--workers 2`.

## 3.3 Emlakjet removed (2026-10-18)

The Emlakjet rental scraper (`InflationItems/Codes/04_Housing/`: `Emlakjet/scraper.py`, `browser.py`,
`common.py`) and `.github/workflows/emlakjet_scraper.yml` were removed from the repository on request.
§3.1 and the `--workers` note in §3.2 describe code that no longer exists here. Collected data stays
under `InflationItems/Datas/04_Housing/Emlakjet/`.

## 3.3.1 Emlakjet rewritten (2026-10-23)

The original source was lost (the old repository was deleted; only the CSVs, a run log and doc notes
survived), so the scraper was rewritten from §3.1/§3.2 and the old CSV schema:
`InflationItems/Codes/04_Housing/Emlakjet/scraper.py`.
- No browser: `curl_cffi` with Chrome TLS impersonation gets the server-rendered grid
  (30 `article[data-listing-id]` cards/page) after a homepage warm-up. The old Selenium
  `BrowserSession`, watchdog and `--workers` are gone; one jittered request stream (`--delay`, default 1.5 s).
- Scope splitting as before: a route above 50 pages (1,500 cards) is split by the links on its own
  page (country → provinces, province → districts, district → neighbourhoods). Only `?sayfa=`
  is used (robots disallows `?filtreler=`). `kktc`, `emlakcidan` and `sahibinden` links are not provinces.
- CSV starts with the shared first four columns like the 08 scrapers: `product_name` (= `ilanId` for
  now), numeric `price`, `category_number` 4, `sub_category_number` `0411001` ("Actual rentals paid
  by tenants", CPI methodological notes, Appendix 1). Then `ilanId, District, Rooms, ListingURL,
  Province, Neighborhood, PropertyType, AreaM2, Currency, ListingDate, CollectedAt`; the old text
  `Price` column ("18.000 TL") is gone. `product_name` is "District / Neighborhood - Rooms" like the
  other 04_Housing province scrapers ("Mahallesi" dropped, "Stüdyo" → "Stüdyo (1+0)"). All 40 CSVs
  (2026-08-17 .. 2026-10-23) were converted to this schema on 2026-10-23, row counts unchanged.
  `Neighborhood` is filled when the crawl reaches district scope. `ilanId` de-duplicates across scopes.
- Checkpoint = completed scope URLs, in gitignored `Codes/04_Housing/Emlakjet/checkpoints/`;
  `--resume` also re-reads today's CSV for seen ids.
- 2026-10-28, upstream file rule (`<store>_YYYY-MM-DD.csv`, one file per store and day): the output is now
  `Datas/04_Housing/Emlakjet/emlakjet_YYYY-MM-DD.csv` (scraper and `scraper_emlakjet.yml`); the 44 existing CSVs
  were renamed with content unchanged, and the old scraper's leftover `Datas/04_Housing/Emlakjet/state/` (an
  untracked checkpoint of 2026-10-18) was moved out of Datas.
- Verified live on 2026-10-23: Isparta (253 listings, `--max-pages-per-scope 2`: 60 rows) and Ankara
  (4,019 listings split into 25 district scopes; bounded run, 157 unique rows, correct district and
  neighbourhood fields). Full single-worker crawl 2026-10-23: 51,122 unique listings in 63 min, no
  blocks. `--workers 3` on Ankara (3 pages/scope): 1,002 unique rows in 32 s, no blocks.
- `.github/workflows/scraper_emlakjet.yml` runs daily at 16:00 Istanbul (13:00 UTC) with 3 workers,
  after every other scraper has finished (last one is Beymen Tech at 13:00) and with a 4 h limit, since a
  runner may need ~2 h. The CSV (~11 MB/day) is committed (`04_Housing` is no longer gitignored); a run
  that collected fewer than 10,000 rows is not committed. Not yet run on a GitHub runner: datacenter IPs
  may be blocked, check the first `workflow_dispatch` run.

## 3.4 Old 08 CSVs converted to the shared columns (2026-10-18)

All 552 older 08_Communication CSVs (13 legacy layouts, 2026-05-02 to 2026-10-18) were rewritten in
place to the `product_name, price, category_number, sub_category_number` layout. Item codes came from
the same `tuik08.classify` and Samsung/Huawei category maps the scrapers use, so converted and freshly
scraped files agree. Old name/price columns were renamed (`UrunAdi`/`FiyatFloat`, `product-name`/
`product-price`, `Product Name`/`Price`, `name`). Other columns were kept in their original order after
the four. Vatan's headerless `name;59.999 TL` files got a header, commas and numeric prices. A row-by-row
check against the pre-conversion backup confirmed identical row counts, names and prices in all 570
finished files. The backup is `export/datas_08_before_tuik_columns_2026-10-18.tar.gz` (gitignored, local
only). The one-off conversion script was not added to the repository.

## 3.4 Hepsiemlak rental scraper (2026-10-23)

`InflationItems/Codes/04_Housing/Hepsiemlak/scraper.py`, output
`InflationItems/Datas/04_Housing/Hepsiemlak/<Province>/YYYY-MM-DD.csv` (one folder per province, since
2026-11-28).
- Source: `/kiralik?page=N` (all residential rentals, ~68k listings, 24 `li.listingCard`/page, 2,832 pages,
  no page cap, server-rendered). The sitemap (`/sitemap/index.xml` → `ilanDetay-*.xml`) lists the same
  listings as detail URLs (~69k residential rentals) but needs one request each (~57 h at 3 s).
- The JSON behind the page, `/api/realty-list/kiralik?page=N` (24 items, `price`, `sqm`, `roomAndLivingRoom`,
  `createDate`; `Accept-Language: tr` for Turkish names), is fast but Cloudflare answered `429` after ~10
  requests at 3 s spacing, and stayed `429` for 50+ min. The block was IP-level: `curl_cffi` Chrome,
  Scrapling `Fetcher`, Camoufox and `invisible_playwright` (in-page `fetch`) all got `429`, with or without
  the browser cookies (`__cf_bm` only). The HTML listing pages stayed reachable.
- The HTML pages are rate-limited too, more loosely. In a browser the `429` body is Cloudflare's managed
  challenge ("Just a moment…", `challenge-platform`/`cf_chl`); `curl_cffi` got the site's own HTML with `429`.
  One invisible_playwright session (3 s pause, ~10-24 s/page with scrolling) ran 103 pages, with a `429`
  near page 31 that cleared on retry, then stayed blocked at page 104 for 20 min. A single challenge is
  solvable in place (CloakBrowser passed one in ~5 s); once the IP is over the limit the challenges no
  longer clear. Five CloakBrowser sessions on one IP (4-6 s pause each, ~27 pages/min together) were
  all blocked after ~1.5 min (İstanbul run, 736 of 11,669 listings).
- Browsers tried on the site (2026-10-23, all from one residential IP): Camoufox, invisible_playwright
  (patched Firefox 151, ~240 MB engine, not tested by TWSC) and CloakBrowser (`pip install cloakbrowser`,
  closed-source Chromium 146, ~200 MB, free build; newer builds need a licence). All three load the listing
  pages and all three get the same `429` once the IP is over the limit; browser choice did not matter, the
  per-IP request rate did. Scrapling `Fetcher` (= curl_cffi) behaved like curl_cffi.
- Current scraper: CloakBrowser via `launch_async`. Work units are routes: `--route istanbul-kiralik`, several
  routes, or `all` (every province from `sitemap/iller-*.xml`, as `<province>-kiralik`). A province above 60
  pages is split into the district links on its first page (`/<district>-kiralik`; İstanbul: 39, the
  largest ~40 pages). `--workers N` sessions share the queue (one browser each; one per proxy with
  `--proxies-file`, `geoip=True`). Homepage first, scroll per page, pause drawn from N(mid, range/4)
  clipped to `--delay-min`/`--delay-max` (default 2-4 s). A challenge page is waited on (45 s) instead of
  restarting the browser, so `cf_clearance` is kept; a session still blocked after its backoffs
  (35 s, 1 min 25 s, 2 min 20 s, 5 min 25 s, then 10, 20 and 4 x 30 min, each times N(1, 0.1) clipped to +-20 %, with the browser closed, ~2.6 h in all; 30-600 s / ~18 min until 2026-10-28, too
  short for the dormitory blocks, which outlasted all six attempts) is retired and its route (with progress) goes back to the queue. Checkpoint = done routes, per-route page
  progress, queue (gitignored `checkpoints/`, also the first block page as `blocked-<status>.html`).
  Without proxies use one session: parallel sessions on one IP only reach the limit sooner.
- Four-person split (2026-10-24): `shards.json` gives each of zelal / dani / neslihan / ekin a quarter of the
  81 provinces (17,142 listings each by the 2026-10-23 sitemap count; İstanbul, Ankara, İzmir and Antalya
  each lead a different shard; `kibris` is excluded as not Türkiye). Each person presses Run on
  `hepsiemlak_<name>.py` in their IDE; `launcher.py` starts `scraper.py --shard <name>` headless in the
  background with the same interpreter and returns at once (installs `cloakbrowser==0.6.3` if missing;
  refuses a second run while the pid in `checkpoints/hepsiemlak_<name>.pid` is alive; log in
  `checkpoints/`). On Windows the child gets `CREATE_NO_WINDOW` (a hidden console the browser driver
  inherits): `DETACHED_PROCESS` made Windows open a visible console for the driver, and closing that window
  killed the crawl. Output `YYYY-MM-DD_<name>.csv` (now `<Province>/YYYY-MM-DD_<name>.csv`, see below).
  `--max-listings N` bounds a test run. Each person must
  be on their own internet connection, since the rate limit is per IP. Verified 2026-10-24 by launching each
  file from another working directory with `--max-listings 100`, one after another: 100 rows each
  (İstanbul, Ankara, İzmir, Antalya), ~1 min each, one Cloudflare challenge passed in place (Serik).
  No cover for a person who does not run: their provinces are missing that day.
  Pressing Run again the same day resumes an interrupted crawl (launcher adds `--resume` when today's
  checkpoint exists; verified: 30 + 30 rows, no duplicate `ilanId`) and refuses to redo a finished one
  (CSV with rows but no checkpoint). User guide: `Hepsiemlak/README.md` (Turkish); agent rules:
  `Hepsiemlak/AGENTS.md`, linked from the root `AGENTS.md`.
- CSV schema is the Emlakjet one (§3.3.1); `AreaM2` is the card's gross m² (no net on cards), `ListingDate`
  the card date, `ilanId` the card id (de-duplicates pages shifted by new listings).
- Resume fix (2026-10-28): past a route's last page the site does not return an empty page, it repeats
  listings (Üsküdar, 22 pages, resumed at page 20: pages 21-48 gave 24 cards with 0 new until 429). A resumed
  route stopped only at an empty page, so it ran on until blocked, and every later Run repeated it. The
  checkpoint now stores each unfinished route's page count (`pages`); a checkpoint without it stops at the
  first page with no new `ilanId`. The saved queue (highest priority first) was also loaded unsorted, so a
  resumed run took the smallest provinces first and the interrupted route last; it is sorted on load.
  Verified live on `sile-kiralik` (3 pages): capped at 30 rows, then `--resume` fetched only page 3; with
  `pages` removed from the checkpoint it fetched pages 3-4 and stopped at page 4 (0 new).
- Same-day comparison (2026-10-28, zelal's shard, same code and 2-4 s pause): from a home connection one
  session ran ~600 pages in 96 min with no 429 (16,824 rows, 24 challenges passed); from dormitory
  connections the first long 429 came after ~26 and ~90 pages. The difference is the IP, not the code.

- Unattended server runs (2026-11-08, under test): `deploy/hepsiemlak-server/` runs each shard on its own server
  (one IP per shard, one session, same delays) through `run_shard.sh` (flock, `--resume` retry loop, status line
  in `log.txt` with the row count against the sitemap count). No cron and no push yet; first step is a bounded
  live test per server IP, since all earlier runs were from residential/dormitory IPs and datacenter IPs may be
  treated differently by Cloudflare. `scraper.py`: a route that raised an unexpected error used to drop out of
  the queue silently (the run still ended "complete"); it is now retried up to `MAX_ROUTE_FAILURES` (3) with a
  fresh browser, then kept as `lost` in the checkpoint, the run exits 1 and `--resume` retries it.
- Province folders (2026-11-28): all four people's data is one folder per province,
  `04_Housing/Hepsiemlak/<Province>/YYYY-MM-DD_<shard>.csv`, named with the province as the site spells it
  (`İstanbul/`, `Şanlıurfa/`, `Ağrı/` — the `Province` field of the card, like the upstream Sahibinden
  layout), so a row from a district route of a split province still lands in its province folder and the
  whole day of one province is in one file per shard. `Crawler` keeps one append-only writer per province
  folder, opening it on that province's first row (header on creation), and `--resume` rebuilds `seen` from
  every `*/<file>` of the run (plus a pre-change single file, which is left untouched and never appended to).
  `launcher.py` counts a day complete when those files have rows, `deploy/hepsiemlak-server/run_shard.sh`
  sums rows over them for its `log.txt` verdict. No province folders are pre-created: each appears with its
  first row, and a Turkish province with no listing that day has none. Verified live 2026-11-28:
  `--route igdir-kiralik sile-kiralik --limit 1 --output test_province_folders.csv` wrote 7 rows to
  `Iğdır/` and 24 to `İstanbul/` (district route -> province folder); `--max-listings 10` then `--resume`
  gave 10 + 40 rows in `İstanbul/test_province_folders.csv`, 50 unique `ilanId`, one header. Test files and
  the folders they created were deleted afterwards.
- 50-page cap & recursive split (2026-12-26): Hepsiemlak started returning HTTP 403 (`"Siteye erişiminiz
  engellenmiştir"`, not a Cloudflare challenge) for `page > 50` on all listing routes (observed on
  `yenimahalle-kiralik?page=51` — 58 pages — and `istanbul-kiralik?page=51`; `cankaya-kiralik` at 178 pages
  and `kecioren-kiralik` at 71 pages are also above 50). `SPLIT_PAGES` was lowered from 60 to `MAX_PAGES = 50`,
  `SCOPE_JS` now reads child routes from `.he-footer-links__group` by level (`İlçeleri` → `Semtleri` →
  `Mahalleleri`, skipping `Komşu ...` sibling groups), and `crawl_route` splits any route > 50 pages
  recursively (provinces → districts → semts → neighborhoods), capping any unsplittable leaf route at 50 pages
  and recovering pre-fix checkpoints stuck at `page=50` by re-fetching page 1 to split. Verified live
  2026-12-26 (`--route ankara-kiralik --max-listings 50 --output test_yenimahalle_fix.csv`): `ankara-kiralik`
  (513 pages) split into 21 districts, `yenimahalle-kiralik` (58 pages) split into 31 semts, wrote 50 unique
  rows to `Ankara/test_yenimahalle_fix.csv` with 0 errors/challenges; test files deleted afterwards.

## 3.5 EPDK electricity tariff scraper (2026-10-28)

`InflationItems/Codes/04_Housing/Electricity/scraper.py` (TÜİK 0451001), output
`InflationItems/Datas/04_Housing/EPDK/epdk_YYYY-MM-DD.csv` (store layout, §3.13).
- Source: the tariff page's list comes from `POST /Detay/GetFastAccessList` (`{"fId":"1327"}`, answers
  `{"Type", "model": [...]}`); the newest decision's XLSX is `GET /Detay/DownloadDocument?id=<ContentId>`
  (`+`/`=` URL-encoded). `curl_cffi` (Chrome impersonation), page first for the F5 "TS" cookies; no
  challenge seen. 3 requests, ~4 s.
- Parsing: `openpyxl` (new dependency), header cells located by text, tariff class column forward-filled
  across merged cells; all `Mesken` rows × time bands. A layout change (the 2025 table differs) raises
  instead of writing a CSV.
- Verified 2026-10-28 by a live run: decision 14461 (effective 2026-04-04), 16 rows, AG tek terim mesken
  tek zamanlı 291.8965 kr/kWh (≤8 kWh/gün) and 432.0708 kr/kWh (>8 kWh/gün), matching the sheet.

## 3.6 Natural gas price + connection fee scraper (2026-10-28)

`InflationItems/Codes/04_Housing/NaturalGas/scraper.py` (TÜİK 0452101, 0452102), output
`InflationItems/Datas/04_Housing/{IGDAS,Baskentgaz,Izmirgaz}/<store>_YYYY-MM-DD.csv` (store layout, §3.13; fee
rows in the İzmirgaz file).
- Sources, one per city: İGDAŞ JSON API (`POST api.igdas.istanbul/Sap/Sap/PerakendeSatisFiyati`,
  `{"AYYIL":"MMYYYY"}`), Başkentgaz monthly tariff PDF (list from `bskapiv1.baskentdogalgaz.com.tr/api/menus/31/
  sections`, text read with `pypdf`, new dependency), İzmirgaz HTML fragment (`pages/musteri_hizmetleri/konut.php`).
  Fees (EPDK caps) from İzmirgaz's decision-text fragments, cross-checked against İGDAŞ and Başkentgaz.
  `curl_cffi` (Chrome impersonation) throughout, no browser; ~11 requests, ~7 s.
- `www.igdas.istanbul` drops curl_cffi connections (all impersonation profiles); the bare `igdas.istanbul` works.
- İzmirgaz serves no intermediate certificate. Instead of `verify=False`, the client fetches the issuer from
  the certificate's AIA URL (Sectigo DV R36), appends it to the `certifi` bundle (explicit dependency now) in a
  temporary file and keeps verification on; it only does this after a normal verification fails.
- Turkish month names: `"EKİM".lower()` is `"eki̇m"` (dotted İ → i + U+0307), so month lookups go through
  `tr_month()`, which maps İ/I before lowercasing.
- A failed source does not block the others: the CSV gets the rest and the run exits 1.
- Verified 2026-10-28 by a live run: 15 rows; Kademe-1/Kademe-2 TL/m³ İstanbul 13.807908/21.182908,
  Ankara 14.468019/21.843019 (TL/Sm³), İzmir 15.650179/23.025179; abone bağlantı bedeli 8,066 TL in all three.

## 3.7 Municipal water tariff scraper (2026-10-28)

`InflationItems/Codes/04_Housing/Water/scraper.py` (TÜİK 0441101), output
`InflationItems/Datas/04_Housing/{ISKI,ASKI,IZSU}/<store>_YYYY-MM-DD.csv` (store layout, §3.13).
- Sources, one per city: İSKİ page + yearly monthly-tariff PDF, ASKİ tariff PDF (`/Yukle/Dosya/SuTarifesi.pdf`,
  link taken from `tr/ucretler.aspx`), İZSU Next.js page. `curl_cffi` (Chrome impersonation), `pypdf`, no
  browser, no new dependency; 5 requests, ~3 s.
- İSKİ's table is HTML-escaped inside a `<vue-markdown source='...'>` attribute, so the attribute is parsed as
  its own document. The page has no month, but prices change monthly: the yearly PDF's Konut 1.Kademe columns
  are paired with its (sorted) date headers and the column equal to the page's tier 1 gives `effective_date`.
  The page lists two "<year> Yılı" link sets (water, then KSUB); the first per year is the water PDF.
- İZSU's tariff is an HTML string in a `self.__next_f.push([1, "..."])` RSC chunk: JSON-decode the chunk,
  then parse it with BeautifulSoup.
- Every row is checked: water + wastewater must equal the total (±0.02), and each city's tier count is fixed;
  a mismatch fails that source instead of writing partial rows.
- Verified 2026-10-28 by a live run: 14 rows; first konut tier TL/m³ (VAT excluded) İstanbul 65.52
  (effective 2026-10-05), Ankara 58.13 (2026-10-05), İzmir 60.00 (2026-06-01).

## 3.8 LPG cylinder price scraper (2026-10-28)

`InflationItems/Codes/04_Housing/LPG/scraper.py` (TÜİK 0452201), output
`InflationItems/Datas/04_Housing/{Aygaz,Milangaz,Mogaz,Ipragaz}/<store>_YYYY-MM-DD.csv` (store layout, §3.13).
- Brands: Aygaz (Next.js `__NEXT_DATA__` city list + session-token JSON proxy with base64 `X-PARAMS`),
  Milangaz (WordPress `admin-ajax.php`), Mogaz (`/processor/GetTupGazPrice` form POST), İpragaz
  (server-rendered result page per city name). `curl_cffi`
  (Chrome impersonation), BeautifulSoup, no browser, no new dependency.
- Every province each brand lists (81, İstanbul split Anadolu/Avrupa, İpragaz also Adalar and
  Bozcaada-Gökçeada), mapped to a plate code via a fixed table; `--provinces 34 6 35` bounds a run.
- ~336 requests, 1 s apart per host. The four brands (four hosts) run in parallel threads, one `Client` each:
  207 s (~3.5 min) measured, bounded by Milangaz (~2.5 s per request); 559 s when run sequentially.
- Mogaz İstanbul Avrupa is not requested (always an empty price, its own form too). A price outside
  300–20 000 TL fails that province; a failed province or brand exits 1 but the rest is written.
- Verified 2026-10-28 by a full live run: 411 rows, all 81 provinces per brand; 12 kg TL (VAT incl.)
  İstanbul Anadolu / Ankara / İzmir: Aygaz 1700/1645/1645 (deposit 320), Milangaz 1660/1650/1660,
  Mogaz 1700/1645/1643, İpragaz 1680 everywhere.
- History: only Aygaz serves past prices (validity dates back to 2013-01-04). `--backfill-from YYYY-MM-DD`
  runs Aygaz only and writes `logs/backfill/aygaz_<from>_<today>.csv` (gitignored) plus one
  `Aygaz/aygaz_YYYY-MM-DD.csv` per day up to yesterday
  (prices in force that day, existing day files kept), like items 1–3; `--days-from` rebuilds the day files
  from a saved history CSV without requests. 665 day files 2025-01-01 .. 2026-10-27 written (82 Aygaz rows each). Backfill from 2025-01-01: 1 804 rows
  (22 dates × 82 cities), 2 278 s; Ankara 12 kg went 867 TL (2025-01-01) → 1645 TL (2026-10-02).
  Mogaz answers empty prices for past dates; Milangaz and İpragaz take no date.

## 3.9 Armut home repair labour price scraper (2026-10-28)

`InflationItems/Codes/04_Housing/RepairLabor/scraper.py` (TÜİK 0432015), output
`InflationItems/Datas/04_Housing/Armut/armut_YYYY-MM-DD.csv` (store layout, §3.13).
- Source: Armut.com city price pages `https://armut.com/fiyatlari/{city}-{slug}_{serviceId}_{plate}`; page URLs
  come from the `sitemap/price-arealevel1-*.xml` sitemaps (one ~45k-URL file on 2026-10-28), data from the
  Next.js `__NEXT_DATA__` JSON (`pricePageData`: shown min–max range, quote/pro counts, rating, and
  `monthlyPrices` = 12 complete months of quote avg/min/max/count per city). `curl_cffi` (Chrome
  impersonation), no browser, no new dependency. CloudFront, no challenge.
- 23 curated home repair services in `services.json` (painting, plumbing, electrician, combi boiler service,
  tiling, parquet, drywall, plaster, roof, waterproofing, carpentry, PVC windows, glass, locks, kitchen cabinet
  fitting, general repair, renovation) × İstanbul/Ankara/İzmir; `--provinces all` for every province.
- `price` = newest month's quote mean (midpoint of the shown range when there is no monthly data). Means are
  outlier-heavy (single quotes up to 9,999,999 TL); min/max, the month's min/max and quote counts are stored.
- ~71 requests (sitemap index + 1 sitemap + 69 pages), 1 s apart: 83 s measured.
- Verified 2026-10-28 by a live run: 69 rows, no failures; e.g. Su tesisatçısı mean (Sep 2026) İstanbul
  5,312 / Ankara 9,307 / İzmir 6,446 TL, shown ranges 1,000–5,500 / 1,000–15,000 / 1,110–8,000 TL.
- `--backfill` (2026-10-28): the same page fetches also write one CSV per past day from `monthlyPrices`. Every day
  of a month repeats that month's quote mean, `notes` = "backfill: ..." and the today-only fields are empty.
  Existing day files are kept. The first run wrote 365 files (2025-10-01 .. 2026-09-30, 65–69 rows each, ~7 MB)
  and took 83.5 s.

## 3.10 Price-history backfill for electricity, natural gas and water (2026-10-28)

`backfill.py` next to the Electricity, NaturalGas and Water scrapers, run once from 2025-01-01. Each reuses its
scraper's parsers and writes a versions file `logs/backfill/{epdk,natural_gas,water}_<start>_<today>.csv`
(gitignored since §3.13; first written to the data folders) in the daily schema, one row per tier and tariff version, including the version in force on the start date.
- Electricity (48 rows): every EPDK decision stays in the tariff list; the 01.07.2024 and 05.04.2025 XLSX
  tables use an older layout, now read by `parse_table_2024()`.
- Natural gas (89 rows): İGDAŞ's API answers past months; Başkentgaz lists every monthly PDF since 2018, with
  several period-line and split-month variants. İzmir and the fees were added later (§3.13).
- Water (132 rows): İSKİ's yearly PDFs (every month); ASKİ only through the Wayback Machine
  (`web.archive.org/cdx`, `id_` raw snapshots, 2 s apart), which misses its 2025 changes; İZSU through Wayback
  copies of its page plus two image-only tariffs transcribed by hand into `izsu_transcribed.csv` (now in
  `Codes/04_Housing/Water/`).
- Day files: each backfill then writes one day file per store from the start date to yesterday (665 per
  store), holding the version in force that day, in the daily schema. `collected_at` (the backfill run time) and
  `effective_date`/`valid_from` mark them; existing day files are never overwritten, and water/gas write day
  files only when every source succeeded. Ankara water carries the 03.12.2024 tariff through Nov 2025 (gap).
- Daily scrapers changed along the way, outputs re-checked identical on 2026-10-28: İGDAŞ now takes the row in
  force today when a month lists a mid-month change (it used to fail on such months); Başkentgaz parses the ÖTV
  amount and accepts the older period lines; ASKİ accepts the older date wordings.

## 3.11 TKİ coal price list scraper, semi-manual (2026-10-28)

`InflationItems/Codes/04_Housing/Coal/scraper.py` (TÜİK 0454101), output
`InflationItems/Datas/04_Housing/TKI/tki_YYYY-MM-DD.csv` (store layout, §3.13).
- Source: `https://www.tki.gov.tr/komur-fiyatlarips`; the price table is one webp image (`webim.tki.gov.tr/file/<uuid>`),
  found as the `Image` component outside a `Link` in `__NEXT_DATA__`. `curl_cffi` (Chrome impersonation), 2 requests,
  ~3 s measured. Mine-gate (FOB) prices of GLİ Tunçbilek, ELİ Soma and ÇLİ Çan, not city retail prices.
- Semi-manual: each distinct image (SHA-256; `Last-Modified` changes on every fetch, no ETag) is transcribed once
  into `transcribed.csv` (in the code folder) and reviewed; runs re-emit the reviewed list with today's date while the hash is unchanged.
  A new hash saves the image under `images/` and OCRs it; `auto_transcription()` accepts the result without a person
  (`entry_method` = ocr-auto) when it maps one to one onto the newest reviewed product list, otherwise the run writes a
  `pending_<sha12>.csv` draft and exits 2 without a daily CSV.
- OCR: RapidOCR (`rapidocr-onnxruntime`, ONNX PP-OCR models, pip-only, no system Tesseract), a project dependency since
  2026-10-28 (automatic transcription; before that only `uv run --with`). Rows are paired by splitting the amounts into
  the three price columns (line grouping by y lost rows on 6 of 8 historical images). On the 2026-10-28 image it read all
  42 amounts correctly (separators mixed up, fixed by parsing digits / 100) and dropped Turkish letters from names.
  Each OCR line must pass price × VAT rate = VAT and price + VAT = incl. VAT, otherwise its numbers stay empty;
  transcribed rows are checked the same way on every run. Replay over the 2024–2026 lists: 5 of 7 auto-accepted, all
  equal to the hand-checked transcription; 2 sent to review (products dropped / renamed).
- Verified 2026-10-28 by live runs: 14 rows valid from 2026-09-15, e.g. Tunçbilek yıkanmış +18 mm 6,000 TL/ton
  (7,200 incl. VAT), Çan 0-18 mm (toz) 4,600 (5,520).

## 3.12 Odunal.com firewood price scraper (2026-10-28)

`InflationItems/Codes/04_Housing/Firewood/scraper.py` (TÜİK 0454201), output
`InflationItems/Datas/04_Housing/Odunal/odunal_YYYY-MM-DD.csv` (store layout, §3.13).
- Source: the Shopify public catalogue `https://www.odunal.com/products.json?limit=250` (Cloudflare in front, plain
  HTTP 200 to `curl_cffi` Chrome impersonation). 1 request, 0.7 s in-script / ~3 s wall measured. One seller in
  Ağva/Şile (İstanbul) shipping nationwide; no per-city prices.
- Filter: `product_type` "Yakacak Odun" / "Şömine Odunu", kindling ("çıra" in the title) skipped; unknown
  firewood-like types are logged. All prices include VAT (`vat_included` always "true"); shipping and the 500 TL İstanbul delivery fee are parsed from `body_html`.
  Shopify's `updated_at` equals the response time on every product, so `published_at` is written instead.
- Verified 2026-10-28 by a live run: 14 rows, main series Kuru Meşe Yakacak Odun 1 Ton 7,500 TL (7.5 TL/kg) + 500 TL
  delivery; range 7.5–120 TL/kg (10 kg şömine box).

## 3.13 04 utilities: upstream store layout (2026-10-28)

The seven TÜİK 04 scrapers above (§3.5–3.12) now follow the upstream rule "one CSV per store and day in
`InflationItems/Datas/<Category>/<Store>/`, named `<store>_YYYY-MM-DD.csv`". Code folders keep their item names
(like `Codes/08_Communication/Telecom`, which writes several store folders).
- Stores: Electricity → `EPDK`; NaturalGas → `IGDAS`, `Baskentgaz`, `Izmirgaz` (fee rows); Water → `ISKI`,
  `ASKI`, `IZSU`; LPG → `Aygaz`, `Milangaz`, `Mogaz`, `Ipragaz`; RepairLabor → `Armut`; Coal → `TKI`;
  Firewood → `Odunal` (plus five sellers since §3.15). Existing day files were moved and renamed.
- Backfill version-history files moved out of Datas to gitignored `logs/backfill/<name>_<start>_<today>.csv`
  (`epdk_`, `natural_gas_`, `water_`, `aygaz_`); the old `Datas/04_Housing/LPG/backfill/` folder is gone.
- `--output <path>` on every scraper writes all rows to that CSV instead of the store day files (test runs).
- Hand-made inputs moved from Datas to the code folders: `Coal/transcribed.csv`, `Coal/images/`,
  `Coal/pending_<sha12>.csv`; `Water/izsu_transcribed.csv`; new `NaturalGas/fees_transcribed.csv`.
- New backfills (2025-01-01 .. 2026-10-27, one file per store and day):
  - İzmirgaz: archive fragments `tarifeler_arsiv_konut.php` / `tarifeler_arsiv_konut_kwh.php` list monthly
    versions back to 2021; the K1 band is written as Kademe-1. Kademe-2 (since 04.04.2026) has no archive.
  - Gas fees (0452102): 2026 caps from İzmirgaz's live fee pages (valid from 2026-01-01); the three 2025
    connection caps (6,154 / 5,353 per 100 m² / 3,471 first 100 m) from `fees_transcribed.csv` (Bloomberg HT
    31.12.2024, same in YatırımX). The 2025 deposit caps are not written (no second source).
  - TKİ coal: new `Coal/backfill.py` walks the Wayback CDX copies of `www.tki.gov.tr/komur-fiyatlarips`, takes
    each copy's price image (`price_image_url()`), downloads it from `webim.tki.gov.tr` (Wayback fallback) and
    reuses the transcription / VAT-check flow. Lists valid from 2024-05-31, 2025-01-01, 2025-05-15 (a same-date
    image without the ara ürün / şist rows, from its first Wayback copy), 2025-07-01, 2025-10-01, 2026-01-01,
    2026-06-02, 2026-09-15; 665 day files. OCR'd with RapidOCR and checked against each image by eye.
- No history possible (checked): Milangaz (no Wayback copies), Mogaz (Wayback copies have no prices, which load by
  XHR; its API answers empty prices for past dates), İpragaz (scattered Wayback copies, not the three cities),
  Odunal (no Wayback copies), Armut beyond its 12 months.
- No schedule (cron or Actions) exists yet for these scrapers.

## 3.14 04 utilities: one price unit per item (2026-10-28)

`price` now has one unit per TÜİK item across all stores, and `unit` names it:
- Natural gas (IGDAS, Baskentgaz, Izmirgaz): TL/kWh (was TL/m³, and TL/Sm³ for Başkentgaz). Bills are in kWh and
  every source gives a kWh price; the volume price stays in `price_per_m3`. Fee rows stay TL.
- Electricity (EPDK): `energy_charge`, `distribution_charge`, `total` converted from EPDK's kuruş/kWh to TL/kWh, so
  `unit` = TL/kWh describes `price` and the charge columns alike.
- Firewood (Odunal): TL/kg (`price` = package price / weight); new columns `package_price` and `unit`. A package
  without a weight is skipped.
- Unchanged: water TL/m³ (İSKİ, ASKİ, İZSU), LPG TL per 12 kg cylinder (four brands), coal TL/ton (TKİ),
  repair labour TL per job (Armut).
- All history files (2025-01-01 ..) were rewritten in place with the same columns. TÜİK's older electricity and
  gas bulletins quote households per kWh (electricity) and per m³ (gas); the kWh gas unit is a project decision.

## 3.15 Five more firewood sellers (2026-10-28)

`InflationItems/Codes/04_Housing/Firewood/scraper.py` now has one fetch function per seller (`--store`, default
all) and writes six store folders. All are plain HTTP via `curl_cffi` (no browser), 1 s jittered delay, ~13 s wall
for all six:
- `Ulusoy` (Bornova, İzmir) and `Komurdeposu` (Bolu): WordPress HTML price tables, parsed by one function
  (`price_table_rows`). Only the "1 ton" column is written; çuval/torba columns have no weight.
- `Odunmarket` (Ticimax, nationwide free cargo): category page `/odun` + `var productDetailModel = {...}` JSON on
  each product page (variants with option type "Kilogram"; `indirimliFiyatiStr` = sale price incl. VAT). All
  variants out of stock since at least 2025-08.
- `Tetik` (Bornova, İzmir; WooCommerce): `wp-json/wc/store/v1/products?search=odun` + product page JSON-LD. Only
  the 1 ton product states a weight. WooCommerce stopped emitting `valueAddedTaxIncluded` after 2026-06.
- `Yakgelsin` (Ödemiş, İzmir; Next.js): server-rendered table with KDV hariç / dahil per option; the VAT-included
  price is written.
- New column `province` (last, also for Odunal): the province the price applies to, "Türkiye" for nationwide
  sellers. `--output <path>` writes all chosen stores to one CSV, as in §3.13.
- Unit: TL/kg everywhere (§3.14). A package with no single stated weight is left out (çuval without weight,
  "20-25kg" ranges). No seller sells by ster or çeki.
- History: new `Firewood/backfill.py` parses Wayback copies (CDX `collapse=digest`, from 2025) with the daily
  parsers; every day from the first copy to yesterday holds the newest copy on or before it (filled daily like the
  other 04 backfills; `collected_at` = the copy's timestamp). Copies: Komurdeposu 3 days, Odunmarket 3, Tetik 6
  (meşe 1 ton 8,000 → 9,500 → 13,000 TL). Ulusoy and Yak Gelsin have no copies.
- Verified 2026-10-28 by live runs: Ulusoy 2 rows, Komurdeposu 4, Odunmarket 5, Tetik 1, Yakgelsin 11, Odunal 14;
  1 ton meşe 6.6–13.2 TL/kg across sellers.

## 3.16 Data health check fixes: Aygaz, Vatan names, Pozitif bundles (2026-10-30)

A pandas pass over every 04_Housing / 08_Communication series (row-count ratio vs. the 7-file median, schema
and required columns, unparsable / non-positive prices, duplicate keys, day-over-day product retention and
>50 % price moves, robust-z outliers in the newest file, missing days) found three scraper defects:
- LPG / Aygaz: the price page was served once with empty `expiryDates`, and the error message itself
  (`dates[-1]`) raised `list index out of range`, so the 2026-10-30 Actions run wrote no `aygaz_` file. The page
  is now fetched again (2 / 5 / 10 s) until it lists dates and cities. A bounded and a full live run gave 82 rows.
- Vatan: `product_name` was cut from the whole card text, so badges, the score and the product code leaked into
  it (`YENİ ÜRÜN 0,0 …`, `… outlet 47664 MSI …`, `… Sepette`; ~25 % of names) and changed from day to day, which made
  35–40 % of products look new on some days. The name now comes from `.product-list__product-name h3`;
  new columns `product_code` and `product_url` (the stable key). The price logic did not change.
- Pozitif Teknoloji: WooCommerce Store API answers `prices.price = 0` for `type: "bundle"` sets (~130 rows,
  ~10 %); their price is read from `price_html`. Names are HTML-unescaped (`&#8211;`). A full live run: 0 zero
  prices (was 130), 1 191 of 1 192 other prices unchanged vs. the day before.
Checked and left alone: Turkcell / Vodafone `price = 0` rows are genuinely free or points-priced packages
(Telecom README); Egemek (404, dropped 2026-10-17), TOD (CloudFront 403, removed 2026-10-28), Armut's October
gap (not in the monthly history yet) and BeymenTech (removed 2026-10-27) are known stops; GSM İletişim
Xiaomi repairs (700 → 1 200 / 1 500 TL) and D&R campaign prices (399 ↔ 1 299 TL) are real site changes.

## 3.17 09 Recreation scrapers made browser-free (2026-10-31)

Before scheduling group 09, every Playwright path was replaced by `curl_cffi` (Chrome impersonation,
homepage first) plus the site's own JSON calls, found by watching the page's XHR in a browser:
- Toyzzshop: the storefront is a JS app with no products in its HTML; listings come from
  `core.toyzzshop.com/api/categories/<id>/products` (ids from `/api/categories/menu`).
- Biletinial: the 50 theatre cards are server-rendered; further cards come from `/List/GetMoreItems`
  (empty today). The scroll loop was unnecessary.
- Hisar Turizm: the site was rebuilt in 2026-11 (the WordPress `tourFrontend` JSON and `admin-ajax.php`
  `filter_tours` were removed). The scraper now parses the server-rendered `article.tl-card` listing cards with
  BeautifulSoup, following `?sayfa=N` pagination (umrah: ~22 pages / ~440 tours; culture: one page).
`requests` was also blocked on two sites (Milli Piyango: read timeouts, so all rows came from a hard-coded
fallback; Decathlon: Cloudflare 403 for a custom UA); both now use `curl_cffi`, and the Milli Piyango
fallback was removed. Upstream updates (category_number columns, Korayspor) were copied, Nezih and Zuhal
item codes fixed, and an Akinon JSON scraper for SPX added. Details and the per-scraper method table:
`docs/site-analysis/recreation/README.md` §11.

Later the same day: Diyanet got OCR (`pypdfium2` page render + `rapidocr-onnxruntime`, checked against
the PDF text layer), all 09 CSVs moved to the upstream column order with `category_number` 9, and nine
scrapers were added for the five uncovered basket items (Spor İstanbul, Arnavutköy, Grupanya, İstanbul
Akvaryum, KidZania, Ankara VHO with OCR, Düğün.com, DüğünBuketi, Biletinial cinema). sitemap.xml was
checked on every 09 site: none carries prices, so per-product sitemap crawling would need 10–1000× more
requests than the listing pages and APIs; no scraper uses it. Two sites disallow the endpoint with prices
in robots.txt (Düğün.com `/api`, worked around via listing pages; Paribu Cineverse `/biletleme/`, scraper
dropped and its folder moved to the Recycle Bin).

TÜİK 09 CSVs are four columns only (2026-10-31, later the same day): every 09 scraper writes `product_name, price,
category_number, sub_category_number` and nothing else; the 183 history CSVs were rewritten the same way (old files
without the columns were completed or re-coded, details in `docs/site-analysis/recreation/README.md` §11).

TÜİK 09 on the cron server (2026-10-31): four jobs in the idle 12:30–23:47 window (`rec_small`, `rec_medium`,
`rec_shops` via `InflationItems/Codes/09_Recreation/run_group.py`, and `rec_dr`), no browser; `setup.sh` now also
installs `libgl1`/`libglib2.0-0`, `pypdfium2`, `rapidocr-onnxruntime` and `cryptography`; `push_data.sh` and
`export_data.sh` include `Datas/09_Recreation`; `daily_report.sh recreation` (also `REPORT_DRY_RUN=1`).
Details: `deploy/scraper-server/README.md`.

Round two: Petzzshop (ikas API), Petchef and TemizMama (product sitemap + product pages, because pagination/API
are disallowed by robots.txt — the only 09 scrapers where a sitemap is the fastest allowed route), VetArt and
Decathlon sports clothing (0922107) were added. İVHO (0945001, İstanbul chamber tariff PDF, text layer, 695 rows)
was added with a TLS workaround: the server omits its Sectigo intermediate certificate, so the scraper discovers the
intermediate URL from the live server certificate's AIA extension (falling back to the known Sectigo DV R36 URL,
fetched via Chrome TLS impersonation with retries), verifies its signature against a `certifi` root with
`cryptography`, and trusts the resulting bundle for ivho.org.tr only; certificate verification stays on. Because the
host throttles and intermittently stalls 13+ MB PDF transfers around ~2 MB and temporarily drops IPs on rapid retries,
the scraper streams with `stream=True` (low-speed inactivity timeout + 420s deadline), resumes with HTTP `Range` +
`If-Range`, and caches the last verified PDF and validators in gitignored `checkpoints/` for `304 Not Modified` checks.

## 3.18 Xiaomi scraper imported and moved to the store API (2026-11-02)

The Xiaomi scraper came from upstream (`Codes/08_Communication/Xiomi/xiaomi_scraper.py`): Selenium, headless
Chrome with a machine-specific chromedriver path, scrolling five category pages and regex-parsing "TL" strings
out of the DOM. The product-list page turned out to read everything from the store's own JSON:
`go.buy.mi.com/tr/search/product-list` (page size capped at 20, `page_index` from 0, optional `category_tag`)
and `go.buy.mi.com/tr/v2/item/category/nav` (category tree). A `curl_cffi` Chrome session that opens the
homepage first (cookies `xm_geo`, `xm_user_bucket`) gets both with HTTP 200; no browser and no anti-bot cookie
are needed. One full run: ~120 requests, ~2.5 min, 298 products / 535 variant rows with numeric prices,
TÜİK codes from the leaf category. Details: `InflationItems/Codes/08_Communication/Xiaomi/README.md`.

## 3.19 PTT AVM scraper, parallel JSON API instead of a browser (2026-11-27)

PTT AVM (`www.pttavm.com`) serves a React Router + TanStack Query app, but the listing pages are only a
view: two `curl_cffi` JSON endpoints on `https://bff.pttavm.com` carry everything and answer without a
cookie, a token, Cloudflare or even a homepage visit.

| Endpoint | What it returns |
|---|---|
| `GET /api/v1/search?query=&searchType=Category&category=<slug>&size=&page=&sort=&price=` | one page of products with `priceInfo` (regular / discounted, numbers), `category_tree`, `url`, rating, shop |
| `GET /api/v1/search/facets?query=&searchType=Category&category=<slug>&price=` | the category facet (label, `count`, children as `<slug>-c-<id>`) and the node's price bands (`:700`, `700:1000`, …) |

Findings that shaped the scraper:

- **`page` is 0-based.** `page=0` is the first page; `page=1` is already the second one. Assuming 1-based
  pagination (the usual case, and what the first version did) silently drops the first `size` products of
  every query and returns an empty list for any query with `total <= size` — which looks like "small
  categories have no products".
- **`size` is capped at 72 and `page` at 49** (`size=76`, `page=50` → HTTP 400 `ERR1001`). One query
  therefore exposes at most `size * 50` products: 1.200 at the default `size=24`, 3.600 at 72. A leaf
  category such as `cep-telefonu-kilifi-c-175` (722k products) can only be crawled through price strata.
- **`price=min:max`** (`:700`, `700:1000`, `8500:`) filters a query, and the facets endpoint recomputes the
  bands *for the filtered range* — so a too-large stratum can be split recursively until its parts fit
  under the 50-page cap. The facets' own `price` bucket counts are 0, the band boundaries are real.
- **Facet counts are approximate**: they include unpublished products (a category listed as 767 gave 554
  unique products) and offset pagination shifts between requests, so pages overlap. De-duplicating by
  product id is mandatory, not cosmetic.
- `priceInfo.discountRate` is always 0 in listings; `discount_rate` in the CSV is derived from
  `regularPrice` vs `discountedPrice`.
- No throttling at 16 parallel workers (~0.1-0.35 s per answer, CDN-cached), so the scraper runs a thread
  pool of 12 with one `curl_cffi` session per thread. A 30-minute endurance run (2026-11-27, 4 workers,
  `--rate-limit 100`, `--size 1` to keep the data bounded) sent **152.686 requests at 85 req/s and received
  152.686 × HTTP 200** — zero 429/403/5xx, p95 flat at 45-65 ms the whole time, no queueing as the rate
  climbed from 66 to 85 req/s. The only real limit is the 50-page query cap, not a rate limit.
- The site is a marketplace: sellers put pear saplings under "Dizüstü Bilgisayarlar" and sewing-machine
  bags under phone cases. The API's own `category_tree` is still the best hint available, and it is what
  the CSV's `site_category` / `site_category_path` columns record.

Design: breadth-first walk of the category facet (leaves only) → per-leaf price strata → parallel page
probes whose `actualTotalCount` decides how many further pages each stratum has. One measured default run
(Elektronik + Foto & Kamera, one page per stratum): 1.503 requests, ~7 s, 22.542 unique products (14.874 in
the 08 basket), 6,5 MB; `--tech-only` 17.489 rows; `--max-pages 0` reads every page the API hands out.
Details: `InflationItems/Codes/Marketplace/PttAvm/README.md`.

No browser was needed or added: the whole source is two JSON endpoints, so the expensive part (a keyed
stealth Chromium) buys nothing here. CloakBrowser was suggested again on 2026-11-27; the repo now advertises
87 source-level patches, `humanize=True` and a free-trial key, but the G0 verdict in the driver table above
(2026-08-16: every launch hit the enterprise-Turnstile interstitial, proprietary binary, key required) still
stands, and its cost would only make sense for the sources that really are blocked — Vatan's Cloudflare 1015
and TOD's CloudFront 403 — not for this one.

Full-crawl ceiling (measured 2026-11-27, `--max-pages 0 --size 72 --workers 4 --rate-limit 85`):
58.191 requests in 19,9 min, **2.965.992 unique rows (75,1 % of the 3.949.799 listings the site
advertises)**, 58.191 × HTTP 200 and no throttling. What stops it at 75 % is the API, not blocking:
50 pages × 72 = 3.600 products per (category, price-range, sort), five disjoint sort orders → 18.000
per price point, and no further axis works (`renk` / `indirimli_urunler` / `kapida_odeme` are ignored
by the API; the brand facet is truncated at 50 values and covers only the ~14 % of products that carry
a brand). Two cursor bugs had to be fixed to get there: with `relevance` sorting the first page holds
the priciest items (the cursor stalled after one wave), and a leaf used to stop at its first flat-price
block instead of stepping one kuruş past it (Kılıflar: 44.576 → 525.393 rows).

The scraper was rewritten on `curl_cffi.AsyncSession` (2026-11-28): `--workers 4|8|12` is the number of
sessions in flight (one per worker, no extra semaphore) and `--rate-limit` is an independent global cap.
Measured on the same 1.161-request tech sweep: 4 workers 21,0 s (55 req/s), 8 → 12,7 s (92 req/s), 12 → 12,7 s
(91 req/s) — at the default 100 req/s cap the worker count stops mattering between 8 and 12; with the cap off,
8 → 7,0 s (165 req/s) and 12 → 5,4 s (216 req/s). All three produce identical row counts, and a single leaf gains
little from more workers because the price-cursor waves are sequentially dependent.

## 3.20 n11 scraper, mobile JSON API behind Cloudflare rate limiting (2026-11-28)

n11 (`www.n11.com`) server-renders its listing pages, but the products on them come from the app's own
endpoint, `GET https://mobileapi.n11.com/mobileapi/rest/search`. Plain `curl_cffi` (Chrome TLS) is enough —
no browser, no cookie — provided each request carries the `Authorization` header that every n11 page
embeds in its `window.model` JSON: `api_key=web, api_hash=<32 hex>, api_random=<20 hex>`. The header is not
bound to the cookie jar (it works from a bare session) but it rotates per page load, so it is fetched once
per run and refreshed on 401.

| Parameter | Effect |
|---|---|
| `categoryUrl=/telefon-ve-aksesuarlari/cep-telefonu` | category listing; the response's `categories[].categoryDTO.seoUrl` + `hasChild` is the whole category tree (container roots such as `/elektronik` answer HTTP 400 `SEARCH_FILTER_REQUIRED`) |
| `pg=1..50` | 1-based; **20 products per page, fixed** (`ps`/`size`/`itemsPerPage` are ignored) → 1.000 products per query, `pg=51` answers 200 with an empty list and `totalCount=0` |
| `withProduct=true` | without it the answer carries filters only (60 KB) and no `productListingItems` (180 KB with) |
| `srt` | `NUMARA11` (smart relevance), `PRICE_LOW`, `PRICE_HIGH`, `NEWEST`, `SALES_VOLUME`, `REVIEWS`; the six windows are disjoint |
| `minp` / `maxp` | price bounds, **inclusive**; `totalCount` recomputes for the filtered range |

Findings that shaped the scraper:

- **Cloudflare 429 (error 1015) is the real limit, and it is a ban, not a pace.** 2 req/s sustained for
  60 s → 118/118 HTTP 200; 4 req/s for 60 s → 30/229 HTTP 429; a 400 req/s burst kept the API closed for
  ~90-120 s, during which every request at any pacing got 429. So the default is `--rate-limit 2` with four
  workers, and a 429 stops *all* workers (`--ban-sleep`, escalating 60 → 120 → 180 s) because the block is
  IP-wide. The daily run (303 requests) never saw one.
- **`PRICE_LOW` is only approximately ascending** (it sorts on the cart price): pages show 400,05 → 447,18 →
  380,11. A price *cursor* on it is therefore unsound: on a real clothing leaf (`kadin-gomlek`, 15.827
  listings) reading page 1-50 and advancing `minp` to the last price read collected **7.743 rows (49 %)**
  in 10 min — page 50 is not the 1.000 cheapest listings, so each window loses whatever sorting noise
  pushed behind the cap. Exhaustive mode now **bisects on the `minp`/`maxp` filters** (real filters) at each
  band's median price and reads every band's pages concurrently: same leaf **16.860 rows (106 % of the
  site's own count) in 9,1 min at 2 req/s, 1.080 requests (0,064 per listing)**. Flat price points that
  cannot be split are swept under the six sort orders until an order adds nothing new.
- **`totalCount` is approximate** (unpublished listings included, pagination drift): the keyboard leaf claims
  3.396 and yields 3.519 unique listings.
- **Price fields**: `displayPrice` is the shelf price (the CSV's `price`), `oldPrice` is the struck-through
  list price (formatted "24.809 TL" → `regular_price`), `price` is the *cart* price behind the "SEPETTE"
  badge and is deliberately not used; `discountRate` is `%0`/null in listings, so `discount_rate` is derived.

Design: a curated list of 101 n11 leaf categories covering the TÜİK 08 items (`--full-tree` walks the whole
electronics tree instead, `--tech-only` drops white goods / small appliances / consoles / stationery) →
page 1 of three sort axes per leaf (cheapest / most expensive / relevance = 60 products spread over the
price distribution) → de-duplicate by listing id → `tuik08.classify(title, leaf label)`. `--max-pages 0`
switches to the price cursor for inventory work; `--max-pages N` reads N pages per sort. Measured default
run: 304 requests, 152 s at 2 req/s, 5.821 unique rows (5.425 in the 08 basket), 1,8 MB.
Details: `InflationItems/Codes/Marketplace/n11/README.md`.

## 3.21 Gradual waiting on blocks, shared by all scrapers (2026-12-19)

The first nightly whole-catalogue Teknosa run (2026-12-19) got HTTP 403 from the server's IP after ~25 pages
at ~2 s per page; four retries 4-16 s apart all failed and the run stopped with 540 of ~370k products.
Retrying within seconds only repeats the request the site has just refused. All scrapers now share
`InflationItems/Codes/blockwait.py`:

- a **block** is HTTP 403 / 429 / 503, or a bot-check page served with 200 ("Checking your browser",
  "Just a moment...", `cf_chl_opt`, PerimeterX / Incapsula / DataDome markers; Cloudflare's
  `/cdn-cgi/challenge-platform` script alone is not one, it is injected into normal pages too);
- on a block the scraper **waits and repeats the same request**: 30 s, 1, 2, 5, 10, 15, 15 … min (longer if
  the site's `Retry-After` asks), and a block does not use up one of the normal error retries;
- while a block is recent the normal pause between requests is stretched by (1 + level); 20 good responses
  in a row lower the level by one, so the scraper slows down instead of walking back into the limit;
- each process has a **waiting budget** (`BLOCK_WAIT_BUDGET_MIN`, default 45 min). When it is used up the
  request fails as before, so a site that stays closed cannot hold the server queue (the job timeouts in
  `run_scraper.sh` still apply on top). The whole-catalogue Teknosa server sets a larger budget in its `.env`.
  `BLOCK_WAIT_STEPS` and `BLOCK_WAIT_DECAY_OK` override the steps and the decay;
- the final "Saved …" line ends with `blocks: N, waited M min`.

Nothing here works around a block (no proxies, no IP / user-agent / fingerprint rotation, no challenge
solving): it only waits and slows down. Not converted: Hepsiemlak (its own 35 s → 30 min backoff, run by four
people from their machines) and PTT AVM / n11 (uncommitted work in progress at the time).

## 3.22 Teknosa: browser-like session cookies + XHR headers for the JSON API (2026-12-19)

After the 403s in the first whole-catalogue run (§3.21), the Teknosa scraper was rewritten to present the API
call the way the listing page itself does:

- **Session warm-up (homepage-first).** A `curl_cffi` Session (Chrome impersonation) GETs the homepage with
  navigation headers (`Accept: text/html...`, `Sec-Fetch-Dest: document`, `Mode: navigate`, `Site: none`,
  `Sec-Fetch-User: ?1`, `Upgrade-Insecure-Requests: 1`), then the category page — or `/search?q=` in
  `--all-categories` — with same-origin navigation headers and `Referer: /`. The homepage sets
  `JSESSIONID`, `ROUTE`, `mnuid`, `_cfuvid` and the passive Cloudflare `__cf_bm` (30-minute expiry). No
  browser, browser profile, clearance cookie or challenge solving is involved.
- **XHR header coherence.** curl_cffi's Chrome profile defaults carry navigation `Sec-Fetch-*` headers. The
  `/results` call now sends the listing page's own XHR set: `X-Requested-With: XMLHttpRequest`,
  `Accept: application/json, text/javascript, */*; q=0.01`, `Sec-Fetch-Dest: empty`, `Sec-Fetch-Mode: cors`,
  `Sec-Fetch-Site: same-origin`, and drops `Sec-Fetch-User` / `Upgrade-Insecure-Requests` (curl_cffi `None`
  header values). `Referer` is the category / search page URL.
- **Cookie refresh.** Re-visiting the homepage every 20 min keeps `__cf_bm` fresh on the 23-hour run; the
  homepage is also revisited after a `blockwait` pause before repeating the blocked request.
- **Block log detail.** `block_kind()` labels a 403 body (Cloudflare block page vs bot-check page) in the
  `blockwait` warning.

Live check on the Teknosa server IP (2026-12-19): `--all-categories --limit 1200` → 60 pages, 1200 rows,
~3 min, 0 blocks. Homepage HTML is 460 kB and category HTML 1.15 MB, re-fetched every 20 min.
Details: `InflationItems/Codes/08_Communication/Teknosa/README.md`.

## 3.23 Teknosa: OCC search API with a facet-partitioned catalogue scan (2026-12-19)

The `/results?s=` JSON path is replaced by the SAP Commerce OCC product search, found while probing the
storefront backend:

    GET /occ/v2/teknosa/products/search?query=<filters>&pageSize=N&currentPage=N&fields=products(...),pagination

- XML response; `pageSize` is capped at 15000 (20000 returns 15000); `fields=products(code,name,price(value),
  visiblePrice(priceValue),loyaltyPrice(priceValue,generalPrice(value)),categoryHierarchy),pagination`.
- It worked with a fresh curl_cffi session without cookies/homepage warm-up; still Cloudflare-fronted
  (`cf-ray`), same domain as the storefront.
- `query` chains filters with `:`: `:relevance:category:116`, `:relevance:category:116:category:116004`,
  `:relevance:price:0 - 500 TL arası`, `:relevance:brand:2328`, `:relevance:seller:teknosa`. Every facet
  value's `<query><query><value>` is already the next query; it is URL-encoded (spaces as `+`, Turkish
  chars as `%xx`) and must be decoded with `unquote_plus` before passing it back.
- **Deep pagination is unstable.** With the live index re-ranking between requests, a 25-page sweep of
  15000/page returned 370,351 rows but only 302,715 unique codes (59k duplicate codes / 67k duplicate
  rows); the same with `sort=newProduct-desc` returned 286,249 unique codes. `sort=price-asc` also
  overlapped on price ties. Page 0 alone had 15,000 unique codes, so the overlap is between pages.
- **Partition instead of paging.** Walk the facet tree: a node with > 15000 results is split by its
  `Alt Kategoriler` (category, chainable) / `Fiyat Aralığı` (price bucket) / `Marka` / generic attribute /
  last-resort `Satıcı` facet values; the children carry their own next-query strings. A leaf with
  ≤ 15000 results is fetched in ONE request (`currentPage=0`), so no page-slice drift. The split facet's
  counts cover the parent total (small shortfalls logged); BFS walk, dedupe by `product_code`, paged
  fallback only if no facet splits a node.
- **Rate limit:** concurrent tiny facet requests (3 workers, hundreds of requests in ~20 s) triggered
  HTTP 429. Strictly sequential requests with the usual `blockwait.pause(0.8, 1.6)` completed the whole
  catalogue with 0 blocks. No changes to `blockwait.py` were needed.
- **Measured 2026-12-19 (local IP, `--all-categories`):** 370,327 site total at start → 370,193 unique
  products in 15 min 57 s (357 leaf requests, 26 splits, ~383 requests, 40.3 MB CSV, 0 blocks). Shortfall
  134 (0.04 %): facet-count gaps (largest 38 in one `Marka` split) plus live count drift. A 40,125-product
  category (`laptop-notebook-c-116004`) finished 40,125/40,125 in 87 s.
- **Output columns changed as requested:** `product_name, price, category_number, sub_category_number,
  product_code` (first four names unchanged). `price` is the regular (non-member) price:
  `loyaltyPrice.generalPrice.value` when present, otherwise `visiblePrice.priceValue` / `price.value`.
  `category`, `teknosa_category`, brand, loyalty, seller, stock, ean, url columns were dropped.
  Classification still uses `tuik08` (`classify_any(name, categoryHierarchy)` in full mode, `SITE_CODES`
  for device categories); OCC has no `isUsedProduct` field and `categoryHierarchy` is an unordered set
  that sometimes includes promo categories, but neither is in the new CSV schema.

Details: `InflationItems/Codes/08_Communication/Teknosa/README.md`.

## 3.24 All server-run scrapers on one server: Teknosa moved to the main cron box (2026-12-19)

After the OCC rewrite (§3.23) the whole-catalogue Teknosa job dropped from ~22 h to ~17 min, so it moved from
its own server (`87.248.157.138`) onto the main cron server `85.235.74.205`, which already runs every other
server-side scraper (the `.146`/`.147`/`.207` boxes are idle, `.194` was never installed). Capacity on the
main box (2 vCPU, 1.9 GB RAM, 12 GB free disk): the 2026-12-19 queue ran 00:30-08:04 (454 min, 32 items),
leaving 16 h 26 min to the next 00:30; Teknosa adds ~17 min and 40 MB (queue ends ~08:21). The OCC endpoint
answered the .205 IP (HTTP 200, 0.14 s). Jobs stay sequential behind `run_scraper.sh`'s lock.

Changes:

- `run_queue.sh`: `teknosa_full` appended to `DEFAULT_QUEUE` after `itopya`.
- `run_scraper.sh`: `teknosa_full` timeout 1420m -> 60m and `--max-minutes 1380` -> 45 (a stall cannot hold
  the queue lock into the next day); new `HF_THIS=1` per-job flag so only the Teknosa run calls
  `hf_upload.sh` (global `HF_UPLOAD=1` would upload every job's CSVs to Hugging Face too).
- `push_data.sh`: excludes `InflationItems/Datas/08_Communication/Teknosa/*` from git pushes (40 MB/day
  would add ~1.2 GB/month to the repository); the file is uploaded to the Hugging Face dataset instead.
- `requirements.txt`: `huggingface_hub==2.8.0` (same version as the old server's venv); the main server's
  `.env` gets the same `HF_TOKEN`.
- The `.138` systemd timer is disabled; that server is idle.
- Disk: ~40 MB/day on .205 -> 12 GB free lasts ~300 days without export/prune.

Live check after the move (`.205`, 2026-12-19 16:14-16:34 Istanbul): `run_scraper.sh teknosa_full` -> OK in
19 min, 370,318 unique of 370,414 live products (shortfall 96, 0.03 %), 0 blocks; push_data: "no new CSVs"
(Teknosa excluded); hf: 1 file -> `InflationResearchStudy/InflationResearchStudy` `8aa5f1a`; peak Python RSS
~95 MB, box memory 343 MB used of 1.9 GB. `.138` timer disabled.

The two remaining GitHub Actions workflows (`scraper_04_utilities`, `scraper_emlakjet`) stay on GitHub
runners; they are not server-run. If ever moved, they would fit the same 16 h window (~6 min and ~1-2 h).

## 3.25 Biletinial row-drop warning: rotating 50-event theatre list, not a scraper failure (2026-12-19)

The 2026-12-19 recreation Telegram report was `⚠️ Recreation (09) 2026-12-19: 3/4 OK`, with
`⚠️ Biletinial: 1205 rows (yesterday 2171)`. Investigation:

- The job itself was OK (`[group] biletinial: OK in 7.8 min`, 0 blocks); all 50/50 `/tr-tr/tiyatro` events
  were processed. Cinema was stable (626 rows vs 613, +2 %; 33 films / 30 cinema pages). The whole drop is
  theatre: 579 rows vs 1558.
- The `/tr-tr/tiyatro` landing list always has 50 events and rotates during the day: only **4/50** slugs
  were shared with the previous day (same evening 34/50 matched again). `GetMoreItems` with empty
  `cityId` returns `hasMore: false`; 4 of the 50 events had 0 rows on the 19th because their sessions
  showed no ticket price (`TÜKENDİ` / sold out — confirmed on the live pages).
- The previous 12 days' totals were 1557-2523 rows; 1205 is the low end of the same sample-size variation.
  City pages like `/tr-tr/tiyatro/istanbul` expose more via `GetMoreItems` with `cityId=147&cityUrl=istanbul`
  (Istanbul has 678 theatre events alone); scraping every city would be thousands of detail pages, far
  beyond the 50-event daily panel the scraper deliberately samples.
- Fix in `daily_report.sh`: `dropped()` takes an optional threshold and `drop_pct_for Biletinial` returns
  60 % instead of the default 20 %. Routine sample swings no longer mark the recreation report ⚠️; missing/
  empty CSVs and >= 60 % collapses still warn. Checked on the server:
  `REPORT_DRY_RUN=1 bin/daily_report.sh recreation 2026-12-19` → `✅ Recreation (09) 2026-12-19: 4/4 OK`.

## 3.26 Disk cleanup on the main server + GitHub data push check (2026-12-19)

- **GitHub:** the 2026-12-19 queue pushed every job's CSVs (`push: … -> main …` lines, 36 commits on
  origin since 00:00, including the GitHub Actions 04 utilities / Emlakjet auto-updates).
  `find InflationItems/Datas -name '*.csv' -newer .last_push` (excluding Teknosa) = 0. Comparing local CSVs
  with `git ls-tree -r origin/main InflationItems/Datas` (13,132 tracked data files) left only two local-only
  files: `Teknosa/teknosa_2026-12-19.csv` (HF upload only) and `Marketplace/PttAvm/pttavm_2026-11-30.csv`
  (paused scraper).
- **Freed ~1.4 GB** (df 61 % → 56 %, 12 → 13 GB avail):
  - 3,237 local CSV copies older than 7 days whose `git hash-object --path` matched the `origin/main` blob
    exactly (706.5 MB; 31 skipped — 1 not on origin, 30 hash-different; last 7 days kept for `daily_report`'s
    previous-day / 7-day expected checks). Data dir 918 MB -> 188 MB.
  - `~/08_Communication/tmp`: 750 MB -> 5 MB. The `.env` sets `TMPDIR=$ROOT/tmp`, so telecom Chrome
    profiles landed there while cleanup.sh only looked in `/tmp`. Fixed `cleanup.sh` to clean `$ROOT/tmp`
    too, include `com.google.Chrome.*` / `natural_gas_ca_*`, and test `pgrep -x chrome` (the old
    `pgrep -f chrome` also matched Claude process args containing `claude_for_chrome`).
- Not user-writable, left alone: `/var/log/journal` 3.1 GB (root: `sudo journalctl --vacuum-size=200M` ->
  ~2.9 GB), `/var/lib/apt/lists` 327 MB + `/var/cache/apt` 138 MB (root: `sudo apt-get clean`), snapd 777 MB,
  `/srv/previous-work` 1 GB (not ours), active Claude session data `~/.claude/remote` 1.2 GB and
  `/tmp/claude-1006` 240 MB (do not delete while those sessions run).

## 3.27 Teknosa CSV now also pushed to GitHub (2026-12-19)

With the OCC rewrite the Teknosa daily CSV is ~40 MB (5 columns), under GitHub's 100 MB file limit, so the
`push_data.sh` exclusion of `InflationItems/Datas/08_Communication/Teknosa/*` was removed: `teknosa_full` now
pushes its CSV to `main` like the other 08 stores (`chore(data): teknosa_full scrape YYYY-MM-DD (server)`) and
still mirrors it to Hugging Face (`HF_THIS=1`). The 2026-12-19 file (40.3 MB) was pushed manually right after
the change. Growth note: 40 MB/day is ~1.2 GB/month in git history.

## 3.28 Ankara VHO GWS check and Arnavutköy TLS chain (2026-12-23)

The 2026-12-23 `rec_small` run failed after `ankara_vho` spent 15 min in the new `blockwait` loop, and
`arnavutkoy` reported OK without writing `arnavutkoy_2026-12-23.csv`. Causes and fixes:

- **Ankara VHO (`avho.org.tr`):** the LiteSpeed front end now answers HTML requests from the server IP
  with a 200 **GWS** proof-of-work check page (`<title>Checking your browser</title>`, `P="/.gws-verify"`).
  `blockwait` correctly classified it as a bot-check page and waited 31 s / 58 s / 112 s / 311 s / 622 s
  until the 15 min group limit, but waiting can never clear a JS check. Static files are not challenged
  (the tariff PDF and `/wp-sitemap.xml` still answer 200 to `curl_cffi` directly). The scraper now detects
  the GWS page before `blockwait`, starts one headless Chrome (`undetected_chromedriver`, same pattern as
  Milli Piyango) which loads the URL, waits for the redirect, and copies its cookies (`gws_verify`,
  `_lscache_*`) into the `curl_cffi` session; a fresh `curl_cffi` request after that returned the real
  homepage (435 kB) and tariff page (84 kB) from the server. Chrome is closed before OCR starts, so it does
  not add to the OCR peak memory. Verified on the server: default OCR run parsed 155 rows (155/155 price cells
  and 82/83 labels matching the text layer) and wrote `ankara_vho_2026-12-23.csv`.
- **Arnavutköy (`spor.arnavutkoy.bel.tr`):** the certificate renewed on 2026-12-21 is issued by `RapidSSL G5
  TLS RSA4096 SHA384 2022 CA1`, but the server still sends the old `RapidSSL TLS RSA CA G1` intermediate in
  its chain; curl fails with `(60) unable to get local issuer certificate`. Following the İVHO pattern, the
  scraper tries plain verification first, then reads the live leaf's AIA `caIssuers` URL
  (`cacerts.digicert.com/RapidSSLG5TLSRSA4096SHA3842022CA1.crt`), downloads the intermediate with Chrome TLS
  impersonation, verifies it against the certifi root (`DigiCert TLS RSA4096 Root G5`), and retries with a
  temporary PEM bundle for this host only; certificate verification stays on. It now also exits 1 when no
  facility links or no rows are collected, so `run_group.py` logs FAILED instead of silently reporting OK.
  Verified on the server: all 12 facility pages parsed, 27 rows (0946201: 19, 0946203: 8), same counts as the
  README, and `arnavutkoy_2026-12-23.csv` was written.

Both scrapers were also run bounded from the developer PC first (`ankara_vho --extract text`: 155 rows, 4.0 s;
`arnavutkoy --limit 2`: 9 rows).

## 3.29 TCMB intermediate fallback for Diyanet and Hisar Turizm (2026-12-24)

The 2026-12-24 `rec_small` run failed for both `diyanet` and `hisar`: each aborted at the TCMB
`https://www.tcmb.gov.tr/kurlar/today.xml` exchange-rate request with `SSL: CERTIFICATE_VERIFY_FAILED
... unable to get local issuer certificate` (requests: `SSLError`, curl_cffi: `CertificateVerifyError`
`(60)`). TCMB's certificate is issued by `GeoTrust EV RSA CA G2` (signed by `DigiCert Global Root G2`,
which certifi trusts); later the same day the host sent the full chain again and plain requests succeeded.
Both scrapers now use the shared `InflationItems/Codes/tls_intermediate.py` helper: a plain request is
tried first; on a certificate error the issuer is read from the live leaf's AIA `caIssuers` URL
(fallback `cacerts.digicert.com/GeoTrustEVRSACAG2.crt`), downloaded, verified against a certifi root,
and used in a temporary PEM bundle for the TCMB call only. Certificate verification stays on. The
intermediate verification was checked live on the server, and both scrapers then ran against the live
sites: Hisar Turizm wrote 738 rows (`hisar_turizm_2026-12-24.csv`), Diyanet wrote its 48 rows
(`diyanet_2026-12-24.csv`); both files were pushed to `main` (`00c98b3`). The server's sparse checkout
uses explicit file patterns, so the new shared helper had to be added with
`git sparse-checkout add /InflationItems/Codes/tls_intermediate.py` (same as `blockwait.py`).
