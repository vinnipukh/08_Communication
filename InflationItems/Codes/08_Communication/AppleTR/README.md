# Apple Türkiye online mağaza scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | iPhone (buy-iphone model sayfaları) |
| Bilgisayar | ✅ | Mac, iPad |
| Bilgisayar çevre birimleri | ✅ | Mac aksesuarları (Magic Keyboard / Mouse / Trackpad, ekran) |
| Ses ve görüntü ekipmanı | ✅ | AirPods, HomePod, Apple TV (aksesuar sayfalarından) |
| Televizyon | — | |
| Diğer iletişim cihazları | ✅ | Apple Watch |
| Bilgi ve iletişim aksesuarları | ✅ | Kılıf, şarj, kablo, kordon vb. |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | (onarım ücretleri `Telecom/repair.py` ile ayrıca toplanıyor) |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): yok (mağazada 08 dışı ürün yok denecek kadar az).

## Nasıl çalışır

Apple mağazasının parça numarası listesi alan küçük bir JSON fiyat ucu var:

```
GET https://www.apple.com/tr/shop/mcm/product-price?parts=MG6V4TU/A,MKD14ZM/A,...
```

`items[<parça>]` → `type` (`PART` = gerçek ürün), `name`, `baseName`, `price.value`, `price.display.smart` döner.
Bilinmeyen parça `UNKNOWN`, aile kodları (ör. `IPHONE17`) `WUIP` + "başlangıç fiyatı" döner; sadece `PART` tutulur.

- Parça numaraları mağaza sayfalarından toplanır: `/tr/shop/buy-iphone|buy-ipad|buy-mac|buy-watch`
  sayfaları model sayfalarına (ör. `/tr/shop/buy-iphone/iphone-17`) bağlanır; model sayfaları
  konfigürasyonları gömülü JSON'da (`"part": "MG6V4TU/A"`) taşır. Aksesuar sayfaları
  `/tr/shop/product/<parça>/<slug>` bağlantıları içerir. Tırnak içindeki her `XXXXXTU/A` biçimli metin
  aday sayılır, gerçek olup olmadığına `mcm` karar verir. Parçalar 10'arlı gruplar halinde fiyatlanır.
- 2026-12-18 tarayıcıda kontrol: yukarıdaki uç iPhone 17 512 GB Ada Çayı (MG6V4TU/A) için 116.999 TL,
  `IPHONE17` için WUIP 99.999 TL döndü; /tr/shop/buy-iphone iphone-duo, iphone-18-pro, iphone-air,
  iphone-17, iphone-17e, iphone-16 sayfalarına bağlanıyor. Gömülü JSON yapısı üçüncü taraf koddan;
  bu yüzden parça regex'i genel tutuldu.
- `--max-pages` okunacak mağaza sayfası sayısını sınırlar (varsayılan 60). Aksesuar alt sayfalarının
  bazı adresleri tahmini; 404 dönenler atlanır ve logda görünür.
- `sub_category_number`: aileye göre (iPhone → cep telefonu, iPad/Mac → bilgisayar, Watch → diğer
  iletişim cihazları), isim kuralı aksesuar / çevre birimi derse o kazanır; aksesuarlar isimle sınıflanır.

Not: apple.com/robots.txt sadece `/*shop/browse/overlay/*` ve `/*shop/iphone/payments/overlay/*` yasaklıyor.

## Çalıştırma

```bash
pip install curl_cffi
python InflationItems/Codes/08_Communication/AppleTR/appletr_scraper.py --limit 50           # kısa deneme
python InflationItems/Codes/08_Communication/AppleTR/appletr_scraper.py                      # tam çalışma
python InflationItems/Codes/08_Communication/AppleTR/appletr_scraper.py --category iPhone
```

Tam çalışma ~30-60 mağaza sayfası + parça sayısı/10 fiyat isteği, istek başına ~1 sn bekleme ile
yaklaşık 5-15 dakika sürer.

## Çıktı

`InflationItems/Datas/08_Communication/AppleTR/appletr_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, base_name, price_display, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
