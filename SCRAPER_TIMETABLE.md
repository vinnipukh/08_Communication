# Scraper Timetable

Daily schedule of all scrapers: GitHub Actions workflows in `.github/workflows/` and the self-hosted cron server.

All times in **Istanbul time (UTC+3)**. Türkiye uses UTC+3 year-round (no daylight saving since 2016).

| Istanbul Time (UTC+3) | UTC  | Scraper        | Workflow File         | Script                                   | Output Data                      |
|-----------------------|------|----------------|-----------------------|------------------------------------------|----------------------------------|
| 09:00                | 06:00 | TÜİK 04 utilities, fuels, repair labour (EPDK, ASKİ, İZSU, Aygaz, Milangaz, Mogaz, İpragaz, Armut, TKİ, six firewood sellers) | `scraper_04_utilities.yml` | `InflationItems/Codes/04_Housing/{Electricity,Water,LPG,RepairLabor,Coal,Firewood}/scraper.py` (in that order; Water with `--source aski izsu`). Natural gas (İGDAŞ, Başkentgaz, İzmirgaz) and İSKİ time out from runner IPs: cron server (01:40 / 01:45, below) | `InflationItems/Datas/04_Housing/<Store>/` (committed) |
| 16:00                | 13:00 | Emlakjet (rentals, TÜİK 04) | `scraper_emlakjet.yml` | `InflationItems/Codes/04_Housing/Emlakjet/scraper.py` | `InflationItems/Datas/04_Housing/Emlakjet/` (committed) |

## Notes

- Scheduled workflows run **daily** (`* * *` in cron); every workflow can also be triggered manually via `workflow_dispatch`.
- All workflows use `ubuntu-latest`, commit output CSVs via the `github-actions[bot]`, and skip commits when there are no changes.

## Self-hosted cron server (08_Communication: tech + telecom; TÜİK 04 natural gas + İSKİ)

Six technology-retail scrapers, the four Telecom scrapers and the TÜİK 04 natural gas and İSKİ scrapers (which time
out from GitHub runner IPs) run on a separate low-RAM Ubuntu server via cron.
Setup, measured durations and operations: `deploy/scraper-server/README.md`. Jobs share one lock, so they never overlap.

The server pushes each job's CSVs to `main` itself (`deploy/scraper-server/bin/push_data.sh`, enabled with
`GIT_PUSH=1`): `InflationItems/Datas/08_Communication/`, `InflationItems/Datas/09_Recreation/` and, from
`04_Housing/`, only `IGDAS`, `Baskentgaz`, `Izmirgaz` and `ISKI`. A Telegram summary of each day's runs (`deploy/scraper-server/bin/daily_report.sh`) goes
out from `run_queue.sh` after `tech` / `telecom` / `recreation` finish, and `daily_report.sh github` runs via cron at **16:45 Istanbul** (after 09:00 `04_utilities` and 16:00 `Emlakjet` finish). Each job starts only after the previous one's timeout
(+2 min kill grace) plus at least 8 min has passed, so a job that hits its timeout never delays the next one. The eleven 08 scrapers also have GitHub Actions workflows (`scraper_<name>.yml`), now manual-only
(`workflow_dispatch`, schedule removed 2026-10-27 so the two sources don't write the same files). Each one
calls `_communication_scraper.yml`. That workflow installs `deploy/scraper-server/requirements.txt`, runs the server's
own `bin/run_scraper.sh <name>` (the same script map and timeouts) with `TZ=Europe/Istanbul`, then commits
`InflationItems/Datas/08_Communication/` even when the run fails, so partial Telecom/Vatan results are kept. It retries
`git pull --rebase` + push because the workflows share one branch. Runner IPs are datacenter IPs. Cloudflare/Akamai
sources (Vatan, TurkNet, the Beymen fallback) may be blocked there when they work from the server. If one keeps
failing, disable only that workflow.

| Istanbul Time (UTC+3) | UTC | Scraper | Manual workflow / `run_scraper.sh` name | Script | Output Data |
|---|---|---|---|---|---|
| 01:00 | 22:00 | Samsung | `scraper_samsung.yml` / `samsung` | `InflationItems/Codes/08_Communication/Samsung/scripts/main.py` | `InflationItems/Datas/08_Communication/Samsung/*.csv` |
| 01:35 | 22:35 | Huawei | `scraper_huawei.yml` / `huawei` | `InflationItems/Codes/08_Communication/Huawei/huawei_scraper.py` | `InflationItems/Datas/08_Communication/Huawei/*.csv` |
| 01:55 | 22:55 | Pozitif Teknoloji | `scraper_pozitif.yml` / `pozitif` | `InflationItems/Codes/08_Communication/PozitifTeknoloji/pozitifTeknoloji_scraper.py` | `InflationItems/Datas/08_Communication/PozitifTeknoloji/*.csv` |
| 02:20 | 23:20 | D&R | `scraper_dr.yml` / `dr` | `InflationItems/Codes/08_Communication/DR/dr_scraper.py` | `InflationItems/Datas/08_Communication/DR/*.csv` |
| 02:50 | 23:50 | Natural gas (İGDAŞ, Başkentgaz, İzmirgaz; TÜİK 04) | — / `naturalgas` | `InflationItems/Codes/04_Housing/NaturalGas/scraper.py` | `InflationItems/Datas/04_Housing/{IGDAS,Baskentgaz,Izmirgaz}/*.csv` (connection fees in the Izmirgaz file) |
| 03:15 | 00:15 | Water — İSKİ (TÜİK 04) | — / `iski` | `InflationItems/Codes/04_Housing/Water/scraper.py --source iski` | `InflationItems/Datas/04_Housing/ISKI/*.csv` |
| 03:35 | 00:35 | Beymen | `scraper_beymen.yml` / `beymen` | `InflationItems/Codes/08_Communication/Beymen/scraper.py` | `InflationItems/Datas/08_Communication/Beymen/*.csv` |
| 04:35 | 01:35 | Vatan | `scraper_vatan.yml` / `vatan` | `InflationItems/Codes/08_Communication/VatanComputer/vatan_comp.py` | `InflationItems/Datas/08_Communication/VatanComputer/*.csv` |
| durduruldu (2026-11-30) | — | PTT AVM (sitenin tamamı, 2026-12-04'ten beri; paralel JSON API) | `scraper_pttavm.yml` / `pttavm` | `InflationItems/Codes/Marketplace/PttAvm/scraper.py` | `InflationItems/Datas/<NN_Grup>/PttAvm/*.csv` (ana grup başına; 2026-12-04 öncesi `Datas/Marketplace/PttAvm/`) |
| durduruldu (2026-11-30) | — | n11 (TÜİK 08 yaprak kategorileri, JSON API, 2 istek/sn) | `scraper_n11.yml` / `n11` | `InflationItems/Codes/Marketplace/n11/scraper.py` | `InflationItems/Datas/Marketplace/n11/*.csv` |
| 06:55 | 03:55 | Telecom — mobile tariffs (Turkcell, Vodafone, NetGSM, Türk Telekom) | `scraper_telecom.yml` / `telecom` | `InflationItems/Codes/08_Communication/Telecom/scraper.py` | `InflationItems/Datas/08_Communication/<Operator>/*.csv` |
| 08:35 | 05:35 | Telecom — home internet (Superonline, Vodafone, Kablonet, Milleni, TurkNet, Türk Telekom, GIBIRNet) | `scraper_internet.yml` / `internet` | `InflationItems/Codes/08_Communication/Telecom/internet.py` | `InflationItems/Datas/08_Communication/<Provider>/*_internet_*.csv` |
| 10:00 | 07:00 | Telecom — streaming subscriptions (12 services; TOD removed 2026-10-28) | `scraper_streaming.yml` / `streaming` | `InflationItems/Codes/08_Communication/Telecom/streaming.py` | `InflationItems/Datas/08_Communication/<Service>/*.csv` |
| 10:25 | 07:25 | Telecom — ICT equipment repair prices (Apple, Samsung, Huawei, GSM İletişim) | `scraper_repair.yml` / `repair` | `InflationItems/Codes/08_Communication/Telecom/repair.py` | `InflationItems/Datas/08_Communication/<Source>/*_repair_*.csv` |
| 12:30 | 09:30 | TÜİK 09 small scrapers (Avansas, Diyanet, Hisar Turizm, MACFit, Nezih, Korayspor, Milli Piyango, İstanbul Akvaryum, KidZania, Ankara VHO, İVHO, VetArt, Spor İstanbul, Arnavutköy, Grupanya) | — / `rec_small` | `InflationItems/Codes/09_Recreation/run_group.py small` | `InflationItems/Datas/09_Recreation/<Store>/*.csv` |
| 13:25 | 10:25 | TÜİK 09 medium scrapers (Kitapyurdu, Jollytur, SPX, Sportive, Biletinial theatre + cinema, DüğünBuketi, Düğün.com, Petchef, Temiz Mama) | — / `rec_medium` | `InflationItems/Codes/09_Recreation/run_group.py medium` | `InflationItems/Datas/09_Recreation/<Store>/*.csv` |
| 15:35 | 12:35 | TÜİK 09 shops (Petlebi, Toyzzshop, Petzzshop, Decathlon fitness + clothing, Zuhal Müzik) | — / `rec_shops` | `InflationItems/Codes/09_Recreation/run_group.py shops` | `InflationItems/Datas/09_Recreation/<Store>/*.csv` |
| 19:45 | 16:45 | TÜİK 09 D&R (~85k rows, about an hour) | — / `rec_dr` | `InflationItems/Codes/09_Recreation/DR/dr_scraper.py` | `InflationItems/Datas/09_Recreation/DR/*.csv` |

The four TÜİK 09 jobs (2026-10-31) need no browser (Ankara VHO opens one short headless Chrome session only when
the site's GWS check page appears). `run_group.py` bundles the short scrapers: each runs as its own
process with its own time limit and a failing one does not stop the next (the job exits 1 and `log.txt` shows FAILED;
the run log lists the failed scrapers). Worst case (every job hits its timeout: 45 / 120 / 240 / 240 min) the last job
ends at 23:47. The Telegram summary is `daily_report.sh recreation` at 23:55. Paribu Cineverse is not scheduled
(its robots.txt disallows the ticket-price page).

## Tech-retail servers (2026-12-18)

| Where | When (Istanbul) | Jobs (`run_scraper.sh` names) | Output |
|---|---|---|---|
| Main cron server, end of `DEFAULT_QUEUE` in `bin/run_queue.sh` (queue usually ends ~06:30) | after the recreation jobs, ~1.5 h | `arcelik beko gurgencler vodafonemagaza appletr vestel turkcellpasaj monster casper ttemagaza itopya teknosa_full` | `InflationItems/Datas/08_Communication/<Store>/*.csv` (pushed to `main`); `teknosa_full` whole catalogue (~370k products, ~40 MB CSV, ~19 min) is also mirrored to Hugging Face dataset `InflationResearchStudy/InflationResearchStudy`, same path |

Teknosa's old separate no-root server (`.138`, systemd user timer via `setup_user.sh`) is idle with its timer off since
the move to the main server on 2026-12-19.

Not scheduled: Gaming.gen.tr (its API answers server IPs with a "Checking your browser" challenge; works from a home IP),
Akakçe and Epey (too large for daily runs), Cimri (Cloudflare challenge), and the sites the study dropped
(Reeder, Getmobil, Sinerji, Troy, İncehesap, Teknobiyotik, Gamegaraj). Reeder, Sinerji and İncehesap also refuse the
student servers' IPs (429/403). Status and sizes: `docs/site-analysis/tech-retail/README.md`.
