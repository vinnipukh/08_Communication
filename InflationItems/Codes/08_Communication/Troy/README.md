# Troy scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | iPhone (`/apple-iphone`) |
| Bilgisayar | ✅ | Mac (`/apple-mac`), iPad (`/ipad-tum-modeller`) |
| Bilgisayar çevre birimleri | ✅ | Studio Display / Pro Display (Mac altında), Magic Keyboard / Mouse / Trackpad (isimle) |
| Ses ve görüntü ekipmanı | ✅ | Müzik (`/muzik`, AirPods vb.), TV & Ev (`/apple-tv-ve-ses`, Apple TV, HomePod) |
| Televizyon | — | |
| Diğer iletişim cihazları | ✅ | Apple Watch (`/apple-watch-akilli-saat`), AirTag (isimle) |
| Bilgi ve iletişim aksesuarları | ✅ | Aksesuarlar (`/aksesuarlar`): kılıf, kablo, adaptör, Apple Pencil vb. |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | (Teknik servis sayfası fiyat listesi değil) |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Kampanyalar, Eğitim indirimi, Değiş Tokuş (trade-in), Troy Club sayfaları.

## Nasıl çalışır

troyestore.com'da JSON veren bir liste API'si bulunamadı: site RND altyapısında ("Powered by RND"),
Ticimax tarzı `/api/product/GetProductList` 404 dönüyor, kategori sayfaları sunucuda HTML olarak
üretiliyor. Scraper bu HTML'i okur (son çare olan HTML ayrıştırma):

```
GET https://www.troyestore.com/<kategori>?p=N
```

Sayfa başına 48 ürün. Scraper önce 1. sayfadaki "N üründen 1 - 48 arası gösteriliyor" yazısından
toplamı okur, sonra `?p=2 .. ceil(N/48)` sayfalarını gezer (`--max-pages` ile sınırlı, varsayılan 30).
Bir sayfa yeni ürün getirmezse o kategori biter. İstekler `curl_cffi` ile Chrome parmak iziyle atılır.

- Kart yapısı: her ürün bir `<li>`; içinde `/<slug>_<id>` linki (resim + ad), bir fiyat
  ("149.999,00 TL") ya da indirimde iki fiyat (üstü çizili liste fiyatı, "-5%", satış fiyatı) ve
  "Satın Al" / "Gelince Haber Ver" linki. Sınıf adları görülemediği için parser sınıf adına değil
  yapıya bakar (ürün linki + "TL" tutarı); aynı ebeveyn altında en çok kart olan liste ana ürün
  listesi sayılır, böylece kaydırmalı model şeridi ve sayfa altındaki fiyat tablosu atlanır.
- `price` kartta görünen satış fiyatı, `regular_price` üstü çizili liste fiyatı (yoksa `price`),
  `discount_rate` ikisinden hesaplanan indirim yüzdesi.
- `in_stock`: kartta "Gelince Haber Ver" varsa `False`.
- `display_unit`: adı "Teşhir" ile başlayan teşhir ürünleri (`True`); endeks için ayıklanabilir.
- `sub_category_number`: cihaz kategorilerinde sitenin kategorisi (`SITE_CODES`), isim kuralı aksesuar /
  çevre birimi / sepet dışı derse o kazanır (ör. iPhone altındaki kılıf). Studio Display / Pro Display
  çevre birimi sayılır. "Aksesuarlar" sadece isimle sınıflanır.
- Aynı ürün birden fazla kategoride çıkarsa ilk görüldüğü yerde tutulur (`product_code` = URL'deki id).

Not: troyestore.com/robots.txt kategori sayfalarını ve `p` parametresini yasaklamıyor (`?s=`, `?t=`,
`?st`, `?o=`, `?k=`, `?id=`, `/urun/`, `/search/`, `/Category/`, `/kategori/` gibi yollar yasak;
scraper bunlara gitmiyor). HTML yapısı değişirse scraper "0 kart" loglar ve hiç satır yoksa 1 ile çıkar.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4 lxml
python InflationItems/Codes/08_Communication/Troy/troy_scraper.py --limit 100          # kısa deneme
python InflationItems/Codes/08_Communication/Troy/troy_scraper.py                      # tam çalışma
python InflationItems/Codes/08_Communication/Troy/troy_scraper.py --category apple-iphone --max-pages 0
```

Tam çalışma 7 kategori × birkaç sayfa (~1 sn bekleme) ile bir iki dakika sürer.

## Çıktı

`InflationItems/Datas/08_Communication/Troy/troy_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, regular_price, discount_rate, in_stock, display_unit, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
