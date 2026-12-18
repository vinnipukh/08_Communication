# Çiçeksepeti scraper

`scraper.py`: Çiçeksepeti (`https://www.ciceksepeti.com`) elektronik ürünleri, TÜİK 08 (Bilgi ve iletişim).

Çiçeksepeti bir **pazaryeri** olduğu için TÜİK 08 klasörünün dışında, `Codes/Marketplace/` altında durur:
kod `InflationItems/Codes/Marketplace/Ciceksepeti/`, veri `InflationItems/Datas/Marketplace/Ciceksepeti/`.

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | Cep Telefonu |
| Bilgisayar | ✅ | Dizüstü Bilgisayar, Masaüstü Bilgisayar, Oyuncu Bilgisayarı, Tablet |
| Bilgisayar çevre birimleri | ✅ | Modem, Yazıcı / Tarayıcı, Oyuncu Mouse, Oyuncu Klavyesi |
| Ses ve görüntü ekipmanı | ✅ | Kulaklık, Bluetooth Kulaklık, Oyuncu Kulaklığı, Ses Sistemleri, Taşınabilir Hoparlör, Radyo, Fotoğraf / Kamera |
| Televizyon | ✅ | Televizyon |
| Diğer iletişim cihazları | ✅ | Akıllı Saat, Akıllı Bileklik |
| Bilgi ve iletişim aksesuarları | ✅ | Cep Telefonu Aksesuar, Kılıf, Telefon Kılıfı, Powerbank, Mouse Pad (isimle sınıflanır) |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Beyaz Eşya, Küçük Mutfak Aletleri, Elektrikli Ev Aletleri, Oyun Konsolu.

## Nasıl çalışır

Site Next.js (app router). robots.txt'nin izin verdiği JSON veren bir liste yolu bulunamadı: RSC
istekleri (`/*_rsc=*`), `*/GetCategoryJson*` ve `*/Product/*` yasak. Kategori sayfaları ürün kartlarını
sunucuda HTML olarak üretiyor, scraper bu HTML'i okur (son çare olan HTML ayrıştırma):

```
GET https://www.ciceksepeti.com/d/<kategori>?page=N     (1'den başlar, sayfa başına 30 ürün)
```

Scraper sayfa sayfa ilerler; yeni ürün gelmeyen ya da kartı olmayan sayfada durur (`--max-pages` ile
sınırlı, varsayılan 20 = 600 ürün). İstekler `curl_cffi` ile Chrome parmak iziyle atılır.

- Kart yapısı (2026-12-18, tarayıcıda `/d/cep-telefonu`: sayfada 30 kart, `?page=2` farklı ürünler):
  `<a href="/<slug>-kcm<id>">` (bazen `-kcs<id>`) içinde ad ve fiyat metni.
- Fiyat metni örnekleri: "64.999 TL %2 63.999 TL", "43.999 TL 40.976 TL Sepette %7 İndirim",
  "15.955 TL Sepet Fiyatı", "21.369 TL 21.336 TL Sepette 33 TL İndirim".
  `price` karttaki son tutar (alıcının ödediği, sepet indirimi dahil), `regular_price` ilk tutar,
  `basket_price` "Sepet..." yazısından hemen önceki tutar (varsa). "% 7" ve "33 TL İndirim" tutar sayılmaz.
- Ad kartın başlığından (`h2`/`h3`/`h4`), yoksa link `title`'ından ya da görselin `alt` metninden.
- `product_code` linkteki `kcm...` kodu.
- `sub_category_number`: cihaz kategorilerinde sitenin kategorisi (`CATEGORIES` içindeki kod), isim kuralı
  aksesuar / çevre birimi / sepet dışı derse o kazanır. Aksesuar kategorileri sadece isimle sınıflanır.
- Aynı ürün birden fazla kategoride çıkarsa ilk görüldüğü yerde tutulur.

Not: Pazaryeri olduğu için aynı model farklı satıcılardan farklı fiyatla gelebilir; kartta satıcı adı
okunmuyor. robots.txt `/d/<kategori>?page=N` yollarını yasaklamıyor (`/*?v=*`, `/tum-urunler?page=*`,
`/*_rsc=*`, `*/GetCategoryJson*`, `*/Product/*` yasak; scraper bunlara gitmiyor). Kart yapısı tarayıcının
erişilebilirlik görünümünden çıkarıldı, scraper bu ortamdan siteye bağlanamadığı için henüz gerçek bir
çalıştırmayla denenmedi. HTML yapısı değişirse "0 cards" loglar ve hiç satır yoksa 1 ile çıkar.

## Çalıştırma

```bash
pip install curl_cffi beautifulsoup4 lxml
python InflationItems/Codes/Marketplace/Ciceksepeti/scraper.py --limit 100          # kısa deneme
python InflationItems/Codes/Marketplace/Ciceksepeti/scraper.py                      # tam çalışma
python InflationItems/Codes/Marketplace/Ciceksepeti/scraper.py --category cep-telefonu --max-pages 0
```

Tam çalışma 24 kategori × en çok 20 sayfa (~1 sn bekleme) ile 10 dakika kadar sürebilir.

## Çıktı

`InflationItems/Datas/Marketplace/Ciceksepeti/ciceksepeti_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, regular_price, basket_price, product_code, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../../08_Communication/README.md`))
