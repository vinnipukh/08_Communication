# Teknoloji perakende siteleri (08_Communication) — durum, 2026-12-18

Branch `claude/tech-scrapers`. Hiçbir scraper henüz canlı çalıştırılmadı (yazıldığı ortam bu sitelere
erişemiyordu). Her birini önce `--limit 100` ile çalıştırın. HTML okuyan scraper'larda seçiciler ham HTML'de
doğrulanmadı; 0 ürün dönerse seçiciyi düzeltin.

## Scraper yazılanlar

| Site | Klasör | Yol | Doğrulama |
|---|---|---|---|
| Teknosa | 08_Communication/Teknosa | JSON: `/<slug>-c-<id>/results?s=%3Arelevance&page=N` (0'dan, 20'lik) | JSON tarayıcıda görüldü. robots `*s=*` yasaklıyor |
| Reeder | 08_Communication/Reeder | Shopify `/products.json?limit=250&page=N` | JSON tarayıcıda görüldü |
| Apple TR | 08_Communication/AppleTR | `apple.com/tr/shop/mcm/product-price?parts=...` + buy sayfalarından parça no | Fiyat JSON'u görüldü; parça no toplama regex'i doğrulanmadı |
| Cimri | 08_Communication/Cimri | `<slug>?page=N`, gömülü `__OCTOPUS_DATA__` JSON, yoksa HTML | JSON anahtarları doğrulanmadı (`source` kolonuna bakın) |
| Epey | 08_Communication/Epey | HTML `/<kat>/<N>/` | Seçiciler doğrulanmadı |
| İtopya | 08_Communication/Itopya | HTML `<slug>_k<id>?pg=N` (kümülatif) | Seçiciler doğrulanmadı |
| İncehesap | 08_Communication/Incehesap | HTML `/<slug>/sayfa-N/`, kartlarda `data-product` JSON | Seçiciler doğrulanmadı; Cloudflare JS olabilir |
| Troy | 08_Communication/Troy | HTML `/<kategori>?p=N` (48'lik) | Yapısal parser, sınıf adı yok |
| Arçelik | 08_Communication/Arcelik | HTML `/<slug>?page=N`; OCC `/ws/v2` 403 + robots yasak | `div.prd-inner` doğrulanmadı |
| Beko | 08_Communication/Beko | Arçelik kodunu kullanır | Aynı |
| Casper | 08_Communication/Casper | HTML, kategori sayfası tek sayfa | Telefonlar bugün fiyatsız/stoksuz |
| Getmobil | 08_Communication/Getmobil | HTML `/satin-al/<kat>/?pageNumber=N`; `/api/` robots yasak | Model başına en düşük "X TL'den" fiyat |
| Türk Telekom eMağaza | 08_Communication/TurkTelekomEmagaza | HTML `emagaza.turktelekom.com.tr/tr/<kat>?page=N` | Peşin ve faturaya ek taksit ayrı |
| Çiçeksepeti | Marketplace/Ciceksepeti | HTML `/d/<slug>?page=N` | Satıcı adı okunmuyor |

## API yolu bulunamayanlar (bilgisayardan denenecek)

| Site | Ne oldu | İpucu |
|---|---|---|
| Akakçe | Site güvenlik duvarı: "Your request was blocked." | curl_cffi ile ev IP'sinden denenmeli |
| Sinerji (sinerji.gen.tr) | Aynı blok sayfası | HTML `<slug>-c-<id>?px=N`, `section.productList` / `article.product`; kategori sitemap'i var |
| Gaming.gen.tr | "Checking your browser" bot doğrulaması | — |
| Gürgençler | Cloudflare Turnstile doğrulaması | — |
| Vodafone | `upstream connect error ... remote reset` (3 deneme) | `vodafone.com.tr/cihazlar/telefonlar` |
| Turkcell Pasaj | API yok; HTML `/pasaj/c/cep-telefonu-352?page=N` (48'lik) | Android kartların çoğunda peşin fiyat yok, sadece "Kartsız X TL'den taksit". Sadece peşin fiyatlı kartlar çekilebilir |
| Easycep | Next.js, ürünler istemcide yükleniyor; kategori sayfası "Sonuç bulunamadı" | Tarayıcı DevTools'ta XHR'a bakılmalı |
| Monster Notebook | Eski ASP.NET; `Page/Get`, `Widget/Get` uçları çözülemedi | HTML `/laptop/?page=N` fiyatları içeriyor |
| Lenovo TR | Sitede fiyat yok (sadece katalog / bayi listesi) | — |
| Philips TR | Ses/TV'de fiyat yok; PRX ürün API'si fiyatsız | — |
| Grundig | Sitede fiyat yok | Grundig TV'ler Arçelik/Beko scraper'larında var |

Kapsam dışı (kullanıcı kararı): Hepsiburada, Trendyol, Amazon (Hugging Face'e ayrıca gidiyor).

Henüz yapılmayanlar: `deploy/scraper-server/bin/run_scraper.sh` ve `SCRAPER_TIMETABLE.md` kayıtları,
`requirements` güncellemesi (curl_cffi, beautifulsoup4, lxml).
