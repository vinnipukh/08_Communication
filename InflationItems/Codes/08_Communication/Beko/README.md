# Beko scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori) |
|---|---|---|
| Cep telefonu | ? | Elektronik menüsünde varsa |
| Bilgisayar | ? | Elektronik menüsünde varsa |
| Bilgisayar çevre birimleri | ? | |
| Ses ve görüntü ekipmanı | ? | Elektronik menüsünde varsa |
| Televizyon | ✅ | Televizyon ve alt kategorileri (OLED, Mini LED, QLED, Google TV, Grundig / Philips / TCL TV ...; 2026-12-18'de 45 ürün) |
| Diğer iletişim cihazları | ? | |
| Bilgi ve iletişim aksesuarları | ? | TV aksesuarları menüde varsa |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Beyaz Eşya, Ankastre, Küçük Ev Aletleri, Isıtma Soğutma ve diğer üst menüler.
`?` satırları ilk canlı çalışmanın logundaki kategori listesiyle doğrulanmalı.

## Nasıl çalışır

beko.com.tr, arcelik.com.tr ile aynı Arçelik Global SAP Commerce vitrinini kullanıyor (aynı robots.txt, aynı
kart yapısı). Kod ortak: `beko_scraper.py` yalnızca site ayarını (`base_url`, üst menüler `televizyon`,
`elektronik`) verir, işi `../Arcelik/arcelik_scraper.py` yapar. Ayrıntılar `../Arcelik/README.md`'de:
JSON API (`/ws/v2`) Akamai'den 403 ve robots.txt'te yasak, bu yüzden **HTML ayrıştırma** (son çare),
`https://www.beko.com.tr/<kategori-slug>?page=N`, kart `div.prd-inner`, fiyat `.prd-price .prc`, Oliz fiyatı
`.prc-third`.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4
python InflationItems/Codes/08_Communication/Beko/beko_scraper.py --limit 100          # kısa deneme
python InflationItems/Codes/08_Communication/Beko/beko_scraper.py                      # tam çalışma
python InflationItems/Codes/08_Communication/Beko/beko_scraper.py --category televizyon --max-pages 0
```

## Çıktı

`InflationItems/Datas/08_Communication/Beko/beko_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, site_category, regular_price, oliz_price, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
