# Monster Notebook scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | — | |
| Bilgisayar | ✅ | Laptop (Abra, Tulpar, Semruk, Huma, Markut ...), Masaüstü Bilgisayarlar |
| Bilgisayar çevre birimleri | ✅ | Oyuncu Ekipmanları (mouse, klavye, mousepad, monitör), USB bellek |
| Ses ve görüntü ekipmanı | ✅ | Oyuncu kulaklığı |
| Televizyon | — | |
| Diğer iletişim cihazları | — | |
| Bilgi ve iletişim aksesuarları | ✅ | Aksesuarlar (çanta, kılıf, şarj cihazı, kablo, notebook soğutucu) |

Sepet dışı ama yazılan: oyuncu koltuğu, gamepad (`classify_any` kodu).

## Nasıl çalışır

monsternotebook.com.tr 2026-12-27'de yenilenen arayüzde ürün kartlarını sunucuda basıyor:

```
GET https://www.monsternotebook.com.tr/<kategori>/?page=N      (1'den başlar)
```

- Kart: `<article class="sf-product-card" data-purchasable="true|false">`; kimlik, ad, fiyat ve URL
  `input[data-compare-sku]` özelliklerinden (`data-compare-sku`, `data-compare-name`, `data-compare-price`,
  `data-compare-href`) ve `.mn-price` kutusundan okunur. Laptop kartlarının içindeki `<details class="sf-fam">`
  çekmecesindeki `.sf-fam-row[data-sku]` satırları ek konfigürasyon olarak ayrıca eklenir.
- Stokta olmayan üründe `data-purchasable="false"` veya `.sf-product-alert` bulunur.
- Sayfa sayısı `nav.sf-pagination a[href]` içindeki `?page=N` ve `rel="next"` bağlantılarından okunur.
- Sitenin tamamı ~245 ürün (`sitemap-products.xml` ile birebir aynı sayı). Varsayılan 4 üst kategori
  (Laptop, Masaüstü Bilgisayarlar, Oyuncu Ekipmanları, Aksesuarlar) tüm kataloğu kapsıyor: tam çalışma
  16 istek. `--all-categories` ayrıca `sitemap-categories.xml`'deki ~100 filtre/kampanya kategorisini
  de gezer (çoğu tekrar, sadece kontrol amaçlı).
- `sub_category_number`: `product_group` kategori, URL ve ada göre çıkarılır (`Notebook`/`Desktop` → bilgisayar,
  `Gaming Mouse`/`Keyboard`/`Mousepad`/`Monitor` → çevre birimi, `Gaming Headset` → ses-görüntü); isim kuralı
  aksesuar/sepet dışı derse o kazanır. `stock_barcode_id` yeni HTML'de yer almadığı için boş bırakılır.
- Parse için `beautifulsoup4` kullanılır.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4
python InflationItems/Codes/08_Communication/MonsterNotebook/monsternotebook_scraper.py --limit 100
python InflationItems/Codes/08_Communication/MonsterNotebook/monsternotebook_scraper.py            # tam çalışma (~30 sn)
python InflationItems/Codes/08_Communication/MonsterNotebook/monsternotebook_scraper.py --category oyuncu-mouse
python InflationItems/Codes/08_Communication/MonsterNotebook/monsternotebook_scraper.py --all-categories
```

## Çıktı

`InflationItems/Datas/08_Communication/MonsterNotebook/monsternotebook_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, product_group, brand, regular_price, in_stock, product_id, stock_barcode_id, url`
(ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))

## Bilinen sınırlar

- Ad sitedeki gibi tutulur ("Abra A5 V22.5.5 15,6" Oyun Bilgisayarı"); "Monster" ön eki `brand` kolonunda.
- Kart HTML'i değişirse (sınıf adları) regex'ler güncellenmeli.
