# Teknosa scraper

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (sitedeki kategori, 2026-12-18) |
|---|---|---|
| Cep telefonu | ✅ | Cep Telefonu |
| Bilgisayar | ✅ | Laptop, Notebook; Oyuncu Bilgisayarı; Masaüstü Bilgisayar; Tablet |
| Bilgisayar çevre birimleri | ✅ | Çevre Birimleri; Yazıcı, Tarayıcı; Veri Depolama; Bilgisayar Bileşenleri |
| Ses ve görüntü ekipmanı | ✅ | Kulaklık, Hoparlör, Müzik ve Ses Sistemi, Projeksiyon, Media Player, Uydu Alıcıları, Fotoğraf Makinesi ve Kamera |
| Televizyon | ✅ | Televizyon, Monitör TV |
| Diğer iletişim cihazları | ✅ | Giyilebilir Teknoloji (akıllı saat, bileklik) |
| Bilgi ve iletişim aksesuarları | ✅ | Telefon Aksesuarı, Laptop ve Bilgisayar Aksesuarı, Tablet Aksesuarı, TV Aksesuarı |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Kapsam dışı (taranmıyor): Beyaz Eşya, Elektrikli Ev Aletleri, İklimlendirme, Güvenlik Kamera, Yazılım, Server.

## Nasıl çalışır

teknosa.com SAP Commerce (Hybris) üzerinde çalışıyor. Her kategori sayfasının bir JSON karşılığı var:

```
GET https://www.teknosa.com/<slug>-c-<id>/results?s=%3Arelevance&page=N
```

`results` (20 ürün) ve `pagination` (`numberOfPages`, `totalNumberOfResults`) döner. Sayfalar 0'dan başlar,
sayfa boyutu 20'de sabit. `s=%3Arelevance` olmadan `page` parametresi yok sayılır. İstekler `curl_cffi`
ile Chrome parmak iziyle atılır (site Cloudflare arkasında, pasif `__cf_bm` çerezi).

Oturum tarayıcıyı taklit eder (2026-12-19):

1. Ana sayfa navigasyon başlıklarıyla açılır (`Accept: text/html...`, `Sec-Fetch-Dest: document`,
   `Sec-Fetch-Mode: navigate`, `Sec-Fetch-Site: none`): JSESSIONID, ROUTE, mnuid, `_cfuvid` ve
   pasif `__cf_bm` (30 dk ömür) çerezleri alınır.
2. Kategori sayfası HTML'i (veya `--all-categories` modunda `/search?q=`) aynı oturumda açılır
   (`Sec-Fetch-Site: same-origin`, `Referer: https://www.teknosa.com/`).
3. JSON API çağrısı sayfanın kendi XHR başlıklarıyla atılır: `X-Requested-With: XMLHttpRequest`,
   `Sec-Fetch-Dest: empty`, `Sec-Fetch-Mode: cors`, `Sec-Fetch-Site: same-origin`; curl_cffi'nin
   Chrome varsayılanı olan navigasyon başlıkları (`Sec-Fetch-User`, `Upgrade-Insecure-Requests`)
   kaldırılır. Çerezler oturum kavanozunda kalır, tarayıcı profili saklanmaz.
4. Ana sayfa 20 dakikada bir (ve bir 403/429/503 bloğundan sonra) yeniden açılarak `__cf_bm`,
   JSESSIONID ve diğer çerezler tazelenir.
5. 403/429/503 veya doğrulama sayfasında `blockwait.py` kademeli bekler (30 sn → 1 dk → 2 dk →
   5 dk → 10 dk → 15 dk ...), tekrar denemeden önce çerezler tazelenir; istekler arası bekleme blok
   düzeyiyle uzar, 20 başarılı yanıtla bir kademe azalır. `blockwait` çözüm/atlatma yapmaz, yalnızca
   bekler.

- Teknosa aynı zamanda pazaryeri: `seller` kartta görünen satıcı (`Teknosa` = Teknosa'nın kendisi),
  `teknosa_price` Teknosa'nın kendi teklifi (varsa), `seller_count` teklif sayısı. Sadece Teknosa'nın
  sattığı fiyatlar isteniyorsa `teknosa_price` dolu satırlar alınabilir.
- `price` kartta görünen fiyat, `loyalty_price` TeknoClub üye fiyatı, `regular_price` üye olmayan fiyatı.
- Üst kategoriler çok büyük (Telefon & Aksesuar ~93 bin, Bilgisayar & Tablet ~167 bin ürün, çoğu pazaryeri
  aksesuarı). Bu yüzden `CATEGORIES` listesindeki alt kategoriler gezilir ve her biri `--max-pages`
  sayfada (varsayılan 100 sayfa = 2.000 ürün, "Önerilenler" sırası) kesilir. `--max-pages 0` hepsini çeker.
- `sub_category_number`: cihaz kategorilerinde Teknosa'nın kendi kategorisi (`SITE_CODES`), isim kuralı
  aksesuar / çevre birimi / sepet dışı derse o kazanır. Aksesuar kategorileri sadece isimle sınıflanır.
- Aynı ürün birden fazla kategoride çıkarsa ilk görüldüğü yerde tutulur (`product_code` ile).
- `--all-categories`: sitenin tamamı. Boş site araması
  `GET /search/results?q=%3Arelevance&text=&page=N` bütün ürünleri listeler (2026-12-18: **369.910 ürün**,
  18.496 sayfa × 20; son sayfalar da normal cevap veriyor). `category` bu modda `categoryNameStructure`'ın
  üst seviyesi (ör. "Bilgisayar & Tablet"). Arama isteği kategori isteğinden yavaş (~2,5-3,5 sn vs ~0,9 sn).

Not: teknosa.com/robots.txt `*s=*` içeren adresleri yasaklıyor; `/results?s=...` uç noktası bu kurala
giriyor (repo `docs/site-analysis/recreation/README.md` bu uç noktayı zaten belgeliyor).

## Çalıştırma

```bash
pip install curl_cffi
python InflationItems/Codes/08_Communication/Teknosa/teknosa_scraper.py --limit 100          # kısa deneme
python InflationItems/Codes/08_Communication/Teknosa/teknosa_scraper.py                      # tam çalışma
python InflationItems/Codes/08_Communication/Teknosa/teknosa_scraper.py --category cep-telefonu-c-100001 --max-pages 0
python InflationItems/Codes/08_Communication/Teknosa/teknosa_scraper.py --all-categories   # tüm site (sayfa sınırı yok)
```

Tam çalışma 26 kategori × en fazla 100 sayfa, istek başına ~1 sn bekleme ile yaklaşık 30-45 dakika sürer.
Tüm site 18.496 istek × (~3 sn cevap + ~1,2 sn bekleme) ≈ 21-22 saat (tek IP, tek bağlantı; 20 dakikada bir
ana sayfa + arama sayfası tazeleme istekleri eklenir).

Günlük tam katalog (2026-12-18'den beri) kendi sunucusunda `run_scraper.sh teknosa_full` ile çalışır:
`--all-categories --max-minutes 1380`. Satırlar doğrudan `<csv>.part` dosyasına yazılır (370 bin satır 1 GB RAM'e
sığmaz), bitince tarihli CSV'ye çevrilir; 23 saat dolarsa o ana kadar toplananı saklayıp durur. ~120 MB'lık CSV
GitHub'a gitmez, Hugging Face dataset'ine yüklenir (`deploy/scraper-server/bin/hf_upload.sh`, aynı yol:
`InflationItems/Datas/08_Communication/Teknosa/teknosa_YYYY-MM-DD.csv`).

Canlı deneme 2026-12-18: `--limit 100` 100 satır (Cep Telefonu), `--all-categories --limit 100` 100 satır
(10 üst kategori); 403/429/challenge görülmedi.

2026-12-19 01:00 koşusunda (ilk tam katalog, eski kod) sunucu IP'sinden ~25 sayfa sonra 403'ler başladı;
eski 4-16 sn'lik tekrarlar yetmedi ve koşu 540 üründe durdu. Aynı gece `blockwait.py` eklendi. Oturum/çerez
taklidinden sonra sunucu IP'sinde canlı deneme: `--all-categories --limit 1200` → 60 sayfa, 1200 satır,
~3 dk, 0 blok.

## Çıktı

`InflationItems/Datas/08_Communication/Teknosa/teknosa_YYYY-MM-DD.csv`

`product_name, price, category_number, sub_category_number, category, teknosa_category, brand, regular_price, loyalty_price, seller, teknosa_price, seller_count, in_stock, is_refurbished, is_used, product_code, ean, url` (ilk dört kolon `product_name, price, category_number, sub_category_number` (bkz. `../README.md`))
