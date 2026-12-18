# Casper scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ⚠️ | Telefon (11 kart, 2026-12-18'de hepsi stokta yok, fiyat gösterilmiyor) |
| Bilgisayar | ✅ | Laptop Bilgisayar, Kurumsal Laptop, Gaming Laptop, Masaüstü, Masaüstü Oyun Bilgisayarı, All In One, Mini PC, Tablet |
| Bilgisayar çevre birimleri | ✅ | Excalibur Monitör, Nirvana Monitör, Aksesuar (klavye-mouse seti) |
| Ses ve görüntü ekipmanı | — | |
| Televizyon | — | |
| Diğer iletişim cihazları | — | |
| Bilgi ve iletişim aksesuarları | ✅ | Aksesuar (çanta vb.) |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): CPU & GPU, Kurumsal Çözümler, Yedek Parçalar.

## Nasıl çalışır

**Düz HTML ayrıştırması (son çare).** casper.com.tr kendi altyapısını kullanıyor; JSON liste ucu
bulunamadı. Kategori sayfaları sunucuda üretiliyor ve tüm kartlar tek sayfada:

```
GET https://www.casper.com.tr/<kategori>        ör. /laptop-bilgisayar
```

- Her kart `/<slug>-p-<seri id>-<ürün id>` adresine bağlanır, seri adını ("Casper Nirvana S100"),
  model kodunu ("S100.240H-BE00A-G-F"), eski ve güncel fiyatı ("58.106 TL", "49.999 TL", "%14") gösterir.
  Scraper HTML'i ürün id'sine göre parçalara böler ve bu alanları okur. `price` = güncel (düşük) fiyat,
  `regular_price` = üstü çizili fiyat.
- Stokta olmayan kartlarda ("Stoğa Gelince Haber Ver") fiyat yok, bunlar atlanır (logda sayısı yazılır).
- Sayfalama görülmedi; `?page=N` en fazla `--max-pages` kez denenir, yeni ürün gelmezse kategori biter.
- 2026-12-18 kontrol (tarayıcı + fetch): /laptop-bilgisayar kartları fiyatlı (Nirvana Z100 47.999 TL,
  S100 51.557 TL ...); /telefon'da 11 telefon kartı var, hepsi stokta yok.
- Kart yapısı tarayıcı görüntüsünden çıkarıldı; site tasarımı değişince bozulabilir.

Not: robots.txt sadece `/download*` ve `/*?q=` adreslerini yasaklıyor.

## Çalıştırma

```bash
pip install curl_cffi
python InflationItems/Codes/08_Communication/Casper/casper_scraper.py --limit 20          # kısa deneme
python InflationItems/Codes/08_Communication/Casper/casper_scraper.py                     # tam çalışma
python InflationItems/Codes/08_Communication/Casper/casper_scraper.py --category laptop-bilgisayar
```

Tam çalışma 12 kategori, kategori başına 1-2 istek ile 1 dakikadan kısa sürer.

## Çıktı

`InflationItems/Datas/08_Communication/Casper/casper_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, series, model_code, regular_price, discount_pct, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
