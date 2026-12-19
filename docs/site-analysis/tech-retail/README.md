# Teknoloji perakende siteleri (08_Communication): durum ve VPS hesabı, 2026-12-18

Hepsi 2026-12-18'de ev IP'sinden curl_cffi ile canlı denendi (`--limit 100` ve kategori başına 1 sayfa
koşuları). Hiçbirinde tarayıcı yok. Bot doğrulaması çözülmedi ya da aşılmadı. Sunucuda zaten her gün çalışan
7 mağaza (Vatan, Pozitif, Beymen, D&R, Samsung, Huawei, Xiaomi) bu listede ve VPS hesabında yok.

Varsayılan koşu TÜİK 08 kategorileri. `--all-categories` sitenin tamamını gezer.
`deploy/scraper-server/bin/run_scraper.sh <ad>` ile çalışırlar, ama henüz crontab'da değiller.

## Durum

| Site | Klasör | `run_scraper.sh` | Durum | Veri yolu |
|---|---|---|---|---|
| Akakçe | Akakce | akakce | çalışıyor | HTML `/<yaprak>,N.html`, 32/sayfa, liste 50. sayfada biter |
| Teknosa | Teknosa | teknosa | çalışıyor | SAP Commerce OCC XML `/occ/v2/teknosa/products/search`, facet bölümlü tarama, `pageSize` 15.000 |
| Epey | Epey | epey | çalışıyor | HTML `/<kat>/<N>/` |
| Getmobil | Getmobil | getmobil | çalışıyor | Kategori sayfasındaki JSON-LD, 12/sayfa |
| İncehesap | Incehesap | incehesap | çalışıyor | HTML `#product-grid > div.product[data-product]`, 18/sayfa |
| İtopya | Itopya | itopya | çalışıyor | HTML `<slug>_k<id>?pg=N` (kümülatif) |
| Gürgençler | Gurgencler | gurgencler | çalışıyor | Magento, `window.insider_object.listing` JSON, 24/sayfa. robots `Crawl-delay: 10`, uyuluyor |
| Gaming.gen.tr | GamingGenTr | gaminggentr | kısmen | HTML sayfaları "Checking your browser" doğrulaması arkasında; WooCommerce Store API `/wp-json/wc/store/v1/products` doğrulamasız. Stokta olmayanlar ve hazır PC paketleri fiyatsız |
| Troy | Troy | troy | çalışıyor | HTML `/<kategori>?p=N`, 48/sayfa |
| Sinerji | Sinerji | sinerji | çalışıyor | HTML `<slug>-c-<id>?px=N`, 24/sayfa |
| Teknobiyotik | Teknobiyotik | teknobiyotik | çalışıyor | Magento 1 HTML `?limit=500`. robots `Crawl-delay: 5`, uyuluyor |
| Turkcell Pasaj | TurkcellPasaj | turkcellpasaj | çalışıyor | Next.js verisi `initialInfiniteProductsData`; sadece taksitli kartlar için ürün sayfası |
| Arçelik | Arcelik | arcelik | çalışıyor | HTML `/<üst-menü>?page=N` (1'den), `div.prd-inner` |
| Beko | Beko | beko | çalışıyor | Arçelik kodu, `beko.com.tr` |
| Apple TR | AppleTR | appletr | çalışıyor | Mağaza sayfalarından parça no + `/tr/shop/mcm/product-price` (50 parça/istek) |
| Vodafone | VodafoneMagaza | vodafonemagaza | çalışıyor | `/faturaya-ek/<sekme>` `__NEXT_DATA__`; peşin fiyat ve planlar için aile başına ürün sayfası |
| Vestel | Vestel | vestel | çalışıyor | `?contentOnly=true&dropListingPageSize=96`. Telefon/bilgisayar artık satılmıyor |
| Gamegaraj | Gamegaraj | gamegaraj | çalışıyor | HTML + ld+json ItemList, 24/sayfa |
| Casper | Casper | casper | çalışıyor | HTML, kategori tek sayfa. Telefonlar fiyatsız/stoksuz |
| Reeder | Reeder | reeder | çalışıyor | Shopify `/products.json`. Ana sayfasız ilk istekte 429 alındı; ana sayfa önce açılıyor, 429'da durur |
| Monster Notebook | MonsterNotebook | monster | çalışıyor | HTML `/<kategori>/?page=N` |
| TT eMağaza | TurkTelekomEmagaza | ttemagaza | çalışıyor | HTML `a.dls-device-card`, 15/sayfa |
| Cimri | Cimri | — | engelli | Kategori sayfaları ve sitemap.xml 403 Cloudflare JS doğrulaması. Scraper ilk 403'te durur |
| Easycep | — | — | site bozuk | Kategori sayfaları gerçek tarayıcıda da "Sonuç bulunamadı", API 500 veriyor. Sonra tekrar denenmeli |

## Sitenin tamamını her gün çekmek için VPS sayısı

Varsayımlar:
- 1 VPS = 1 IP, üzerinde tek bağlantılı, sıralı bir tarayıcı.
- İstekler arası bekleme ortalama 1,2 sn. Gürgençler 10 sn, Teknobiyotik 5,75 sn bekler (robots.txt).
- Bir VPS günde 20 saat çalışır.
- Süre = istek sayısı × (bekleme + ölçülen cevap süresi).
- Ürün sayıları sitenin kendi sayaçlarından alındı. Epey'inki sitemap'ten tahmin.

| Site | Sitenin tamamı (ürün) | İstek/gün | Süre/gün | VPS |
|---|---|---|---|---|
| Akakçe | ~23,6 milyon (teknoloji ~5,2 milyon) | ~737.500 | ~277 sa | **14** (sadece teknoloji: ~61 sa, 4) |
| Teknosa | 370.000 | ~380 | ~16 dk | kendi sunucusu (tablo dışı) |
| Epey | ~460.000 (tahmin; teknoloji ~85.200) | ~15.900 | ~15 sa | **1** (tek başına) |
| Getmobil | 14.734 | 1.228 | ~30 dk | ortak 1 |
| Gürgençler | 4.161 | 174 | ~31 dk (10 sn bekleme) | ortak 1 |
| Vodafone | 895 aile | ~900 | ~20 dk | ortak 1 |
| İncehesap | 6.231 | ~450 | ~16 dk | ortak 1 |
| Teknobiyotik | ~1.930 | ~95 | ~11 dk | ortak 1 |
| İtopya | 6.975 (sitemap) | ~220 | ~8 dk | ortak 1 |
| Troy | 2.921 | ~240 | ~8 dk | ortak 1 |
| Gaming.gen.tr | 4.138 | 42 | ~7 dk | ortak 1 |
| Kalan 10 site (Sinerji, Turkcell, Arçelik, Beko, Apple, Vestel, Gamegaraj, Casper, Reeder, Monster, TT) | birkaç yüz–2.750 arası | 2–115 | her biri ≤3 dk | ortak 1 |
| Cimri | 2.900.927 (sitemap URL'i) | ~97.000 | ~35 sa | (2, engel kalkarsa) |

Kalan 19 site toplam ~2,5 saat sürüyor ve tek bir VPS'e sığıyor. Toplam: Akakçe 14 + Epey 1 + ortak 1 = **16 VPS**
(Teknosa 2026-12-19'dan beri kendi sunucusunda OCC facet taramasıyla ~16 dk'da tüm katalogu çekiyor).
Akakçe'nin yalnızca teknoloji kısmı çekilirse **8 VPS**. Cimri'nin engeli kalkarsa +2.

Notlar:
- **Akakçe'nin sayısı bir üst sınır.** Bir liste en fazla 50 sayfa (1.600 ürün) gösteriyor;
  `--expand-filters` filtre sayfalarına iniyor ama 23,6 milyonun hepsine sayfalayarak ulaşılamaz. Ayrıca
  14 IP'ye bölmek siteye toplamda ~10 istek/sn demek. Bu, tek IP sınırını dağıtarak aşmaya yakın
  bir durum ve sitenin tepkisi denenmedi.
- **Epey:** Sayıların çoğu pazaryeri aksesuarı ve eski modeller. Tüm site yerine teknoloji kategorileri
  çekilirse ortak VPS'e sığar.
- **Epey:** robots.txt kategori sayfalarına izin veriyor, ama yapay zeka eğitim tarayıcılarını
  (ClaudeBot, GPTBot) tüm siteden yasaklıyor.
