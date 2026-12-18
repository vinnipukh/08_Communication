# Getmobil scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | Cep Telefonu (çoğu yenilenmiş) |
| Bilgisayar | ✅ | Bilgisayar & Tablet |
| Bilgisayar çevre birimleri | — | (Aksesuar'da çıkarsa isimle sınıflanır) |
| Ses ve görüntü ekipmanı | ✅ | Aksesuar (kulaklık; isimle sınıflanır) |
| Televizyon | — | |
| Diğer iletişim cihazları | ✅ | Akıllı Saat |
| Bilgi ve iletişim aksesuarları | ✅ | Aksesuar (isimle sınıflanır) |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Getmobil'in "telefonunu sat" / takas sayfaları.

## Nasıl çalışır

Getmobil bir Next.js sitesi; verisini veren `/api/` yolları robots.txt ile yasak, bu yüzden scraper
onlara gitmez. Kategori sayfaları model kartlarını sunucuda HTML olarak üretiyor, scraper bu HTML'i okur
(son çare olan HTML ayrıştırma):

```
GET https://getmobil.com/satin-al/<kategori>/?pageNumber=N     (1'den başlar, sayfa başına 12 model)
```

İlk sayfadaki "N model" sayısından sayfa sayısı hesaplanır (`--max-pages` ile sınırlı, varsayılan 50);
yeni ürün gelmeyen sayfada durulur. İstekler `curl_cffi` ile Chrome parmak iziyle atılır.

- Kart yapısı (2026-12-18, tarayıcıda `/satin-al/cep-telefonu/`: "287 model", sayfada 12 kart):
  `<a href="/satin-al/cep-telefonu/<marka>/<model>/<slug>-<id>/">`, `<h3>` ad
  ("Yenilenmiş Apple iPhone 15 Pro Max"), "70.999 TL'den" ve "12 x 5.916,58 TL".
- Her satır bir model kartıdır: `price` o modelin en düşük teklifi ("TL'den"); satıcıya, kozmetik
  duruma ve hafızaya göre değişen tekliflerin minimumu, tek bir sabit konfigürasyon değildir.
- `monthly_price` / `months` kartta görünen taksit, `condition` addan ("Yenilenmiş" / "Sıfır"),
  `brand` link yolundan, `product_code` linkin sonundaki numara.
- `sub_category_number`: telefon / akıllı saat / bilgisayar-tablet için sitenin kategorisi (`SITE_CODES`),
  isim kuralı aksesuar / çevre birimi / sepet dışı derse o kazanır. Aksesuar sadece isimle sınıflanır.

Not: Getmobil bir pazar yeri (teklifler farklı satıcılardan). robots.txt `/api/`, `/ara` ve filtre
parametrelerini (`?condition=`, `?brands=`, `?sortStrategy=`, `?vendors=`, `?minPrice=` ...) yasaklıyor;
`pageNumber` yasak değil ve scraper sadece onu kullanır. Kart yapısı tarayıcının erişilebilirlik
görünümünden çıkarıldı, scraper bu ortamdan siteye bağlanamadığı için henüz gerçek bir çalıştırmayla
denenmedi. HTML yapısı değişirse "0 cards" loglar ve hiç satır yoksa 1 ile çıkar.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4 lxml
python InflationItems/Codes/08_Communication/Getmobil/getmobil_scraper.py --limit 50          # kısa deneme
python InflationItems/Codes/08_Communication/Getmobil/getmobil_scraper.py                     # tam çalışma
python InflationItems/Codes/08_Communication/Getmobil/getmobil_scraper.py --category /satin-al/cep-telefonu/ --max-pages 0
```

Tam çalışma ~40-60 istek (~1 sn bekleme) ile bir iki dakika sürer.

## Çıktı

`InflationItems/Datas/08_Communication/Getmobil/getmobil_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, brand, condition, monthly_price, months, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
