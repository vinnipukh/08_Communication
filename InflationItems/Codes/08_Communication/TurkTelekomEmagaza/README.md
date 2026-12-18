# Türk Telekom eMağaza scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | Akıllı Telefon |
| Bilgisayar | ✅ | Tablet |
| Bilgisayar çevre birimleri | ✅ | Modem |
| Ses ve görüntü ekipmanı | ✅ | Aksesuarlar (kulaklık, hoparlör; isimle sınıflanır) |
| Televizyon | — | |
| Diğer iletişim cihazları | ✅ | Aksesuarlar (akıllı saat / bileklik; isimle sınıflanır) |
| Bilgi ve iletişim aksesuarları | ✅ | Aksesuarlar (şarj, kılıf, kablo; isimle sınıflanır) |
| Cep telefonu hizmet ücreti | — | (tarifeler `../Telecom` scraper'ında) |
| İnternet hizmet ücreti | — | (`../Telecom/internet.py`) |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Dijital Servisler (`/tr/dijital-servisler`).

## Nasıl çalışır

Türk Telekom'un cihaz mağazası `emagaza.turktelekom.com.tr` (bireysel.turktelekom.com.tr/cihazlar
sayfası buraya bağlanıyor; `www.turktelekom.com.tr/cihaz` 404). Site Drupal Commerce. JSON veren bir liste
yolu bulunamadı: `/jsonapi` cevap veriyor ama hiçbir kaynak listelemiyor, ürün sayfasında `?_format=json`
"view any unpublished content" yetkisi istiyor. Kategori sayfaları sunucuda HTML olarak üretiliyor,
scraper bu HTML'i okur (son çare olan HTML ayrıştırma):

```
GET https://emagaza.turktelekom.com.tr/tr/<kategori>?page=N     (N 0'dan başlar, sayfa başına 15 ürün)
```

Scraper sayfa sayfa ilerler; yeni ürün gelmeyen ya da kartı olmayan sayfada durur (`--max-pages` ile
sınırlı, varsayılan 30). İstekler `curl_cffi` ile Chrome parmak iziyle atılır.

- Kart yapısı (2026-12-18, tarayıcıda `/tr/akilli-telefon`: 57 cihaz, `?page=1..3`):
  `<a href="/tr/products/<marka>/<slug>?v=<varyasyon>">` içinde `<h3>` ürün adı ve fiyat metni.
- Fiyat iki biçimde gelir:
  - "166.999 TL Kredi Kartı ile Peşin" → `payment_type = pesin`, `price` peşin fiyat.
  - "Faturaya Ek 6.100 TL x6 Ay Taksitli" → `payment_type = faturaya_ek`, `monthly_price` 6100,
    `months` 6, `price` = aylık × ay (36.600). Bu fiyat bir hat / taahhüt koşuluna bağlı olabilir;
    endeks için `payment_type` ile süzün.
- `product_code` linkteki `v` (varyasyon) numarası, `brand` link yolundaki marka.
- `sub_category_number`: Akıllı Telefon / Tablet / Modem için sitenin kategorisi (`SITE_CODES`), isim kuralı
  aksesuar / çevre birimi / sepet dışı derse o kazanır. Aksesuarlar sadece isimle sınıflanır.

Not: robots.txt kategori sayfalarını ve `page` parametresini yasaklamıyor (`/core/`, `/admin/`,
`/search/`, `/user/` gibi yollar yasak; scraper bunlara gitmiyor). Kart yapısı tarayıcının erişilebilirlik
görünümünden çıkarıldı, scraper bu ortamdan siteye bağlanamadığı için henüz gerçek bir çalıştırmayla
denenmedi. HTML yapısı değişirse "0 cards" loglar ve hiç satır yoksa 1 ile çıkar.

Telekom tarifeleri `Datas/08_Communication/TurkTelekom/turktelekom_*.csv` dosyalarına yazıldığı için bu
scraper ayrı bir klasör kullanır (`TurkTelekomEmagaza`).

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4 lxml
python InflationItems/Codes/08_Communication/TurkTelekomEmagaza/turktelekom_emagaza_scraper.py --limit 30   # kısa deneme
python InflationItems/Codes/08_Communication/TurkTelekomEmagaza/turktelekom_emagaza_scraper.py              # tam çalışma
python InflationItems/Codes/08_Communication/TurkTelekomEmagaza/turktelekom_emagaza_scraper.py --category /tr/akilli-telefon
```

Tam çalışma birkaç düzine istek (~1 sn bekleme) ile bir dakikadan kısa sürer.

## Çıktı

`InflationItems/Datas/08_Communication/TurkTelekomEmagaza/turktelekom_emagaza_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, brand, payment_type, monthly_price, months, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
