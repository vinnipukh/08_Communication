# Arçelik scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori) |
|---|---|---|
| Cep telefonu | ✅ | Elektronik > Cep Telefonu (Android Telefon Modelleri, iPhone) |
| Bilgisayar | ✅ | Elektronik > Bilgisayar (Laptop, Tablet) |
| Bilgisayar çevre birimleri | ? | Elektronik altında menüde varsa |
| Ses ve görüntü ekipmanı | ✅ | Elektronik > Ses ve Görüntü (Kulaklık, hoparlör, soundbar) |
| Televizyon | ✅ | Televizyon ve alt kategorileri (OLED, QLED, Google TV, Grundig / Philips / TCL TV ...; 2026-12-18'de 49 ürün) |
| Diğer iletişim cihazları | ✅ | Elektronik > Akıllı Saat |
| Bilgi ve iletişim aksesuarları | ✅ | Televizyon Aksesuarları, telefon / bilgisayar aksesuarları |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Beyaz Eşya, Ankastre, Küçük Ev Aletleri, Isıtma Soğutma, Su Sebili & Su Arıtma,
Evcil Hayvan Ürünleri, Yedek Parça ve Aksesuar, ek garanti. Bu kategorilerden gelen çapraz satış kartları
(`data-product-hierarchy` bunlardan biriyle başlıyorsa) atılır.

Telefon / bilgisayar / kulaklık / akıllı saat satırları sitedeki ürün sayılarına göre (açık kaynak bir Arçelik
scraper'ının 2026 notları) yazıldı; bu scraper henüz canlı çalıştırılmadı, ilk çalışmanın logundaki kategori
listesi ve CSV ile doğrulanmalı.

## Nasıl çalışır

arcelik.com.tr (ve beko.com.tr) Arçelik Global'in SAP Commerce (Hybris) vitrinini kullanıyor. JSON API
(`/ws/v2/...`, OCC) düz isteğe Akamai'den 403 dönüyor ve robots.txt'te yasak; başka bir JSON liste ucu
bulunamadı (`/<slug>/results`, `/<slug>/productList` 404). Bu yüzden **HTML ayrıştırma** kullanılıyor
(son çare): sunucuda render edilen kategori sayfaları

```
GET https://www.arcelik.com.tr/<kategori-slug>?page=N        (N 0'dan başlar)
```

- Kategoriler ana sayfadaki kategori menüsünden (`li.lv1-li`, `ul.lv-2`, `ul.lv-3`) okunur: `televizyon` ve
  `elektronik` üst menülerinin 2. ve 3. seviye kategorileri. Menü okunamazsa `fallback_categories` listesi
  kullanılır. `--category <slug>` ile tek kategori taranabilir.
- Her ürün kartı `div.prd-inner`: `data-product-code`, `data-product-hierarchy`, ad `.prd-name .t`, fiyat
  `.prd-price .prc`, Oliz (finansman) fiyatı `.prc-third`. Kartsız sayfa ya da üst üste iki "yeni ürün yok"
  sayfası kategoriyi bitirir (`?page=1` bazen 0. sayfayı tekrarlar).
- `price` kartta görünen satış fiyatı, `oliz_price` "Oliz'e Özel" fiyat (farklıysa), `regular_price` karttaki
  en yüksek fiyat. Aynı ürün birden fazla kategoride çıkarsa ilk görüldüğü yerde tutulur (`product_code` ile).
- `sub_category_number`: sitenin kategorisi (`site_category` + slug) `SITE_RULES` ile koda eşlenir, isim
  kuralı aksesuar / çevre birimi / sepet dışı derse o kazanır.
- Kart yapısı ve fiyatlar 2026-12-18'de tarayıcıda /televizyon sayfasında kontrol edildi; sınıf adları aynı
  isteği `curl_cffi` ile atan açık kaynak bir Arçelik fiyat scraper'ından alındı.

Not: robots.txt `?page=N` adreslerini yasaklamıyor; `/ws/v2`, `?sort=`, `?q=`, `/*productList` yasak ve
kullanılmıyor. Ek garanti ürünleri (`ekgaranti`) taranmıyor.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4
python InflationItems/Codes/08_Communication/Arcelik/arcelik_scraper.py --limit 100          # kısa deneme
python InflationItems/Codes/08_Communication/Arcelik/arcelik_scraper.py                      # tam çalışma
python InflationItems/Codes/08_Communication/Arcelik/arcelik_scraper.py --category televizyon --max-pages 0
```

## Çıktı

`InflationItems/Datas/08_Communication/Arcelik/arcelik_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, site_category, regular_price, oliz_price, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
