# n11 scraper

`scraper.py` — n11 (`https://www.n11.com`) elektronik ürünleri, TÜİK 08 (Bilgi ve iletişim).

n11 bir **pazaryeri** olduğu için TÜİK 08 klasörünün dışında durur: kod
`InflationItems/Codes/Marketplace/n11/`, veri `InflationItems/Datas/Marketplace/n11/`
(PTT AVM ile aynı kural, bkz. `docs/TECH-STACK-SEARCH.md` §3.19).

Tarayıcı yok, çerez yok. Sayfalar sunucuda render ediliyor ama listenin arkasındaki her şey mobil
uygulamanın JSON API'sinde: `https://mobileapi.n11.com/mobileapi/rest/search`. `curl_cffi`
(Chrome TLS parmak izi) tek başına yetiyor; **tek zorunlu şey** her sayfanın içine gömülü
`window.model` JSON'undan alınan `Authorization` başlığı (`api_key=web, api_hash=…, api_random=…`).
**Async**: worker başına bir `curl_cffi.AsyncSession`.

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (n11 yaprak kategorileri, 2026-11-28 taraması) |
|---|---|---|
| Cep telefonu | ✅ | Cep Telefonu, Outlet-Teşhir Cep Telefonu, Tuşlu Telefon, Yenilenmiş Telefon |
| Bilgisayar | ✅ | Dizüstü Bilgisayar, Masaüstü Bilgisayar, Tablet, E-Kitap Okuyucu, Yenilenmiş Dizüstü, Sunucu |
| Bilgisayar çevre birimleri | ✅ | Monitör, Mouse, Klavye, Klavye & Mouse Seti, Webcam, Grafik Tablet, UPS, İşlemci, Anakart, Ekran Kartı, Bellek (RAM), Hard Disk, Güç Kaynağı, Kasa, Soğutucu & Fan, Ses Kartı, Optik Sürücü, USB Bellek, Taşınabilir Disk, yazıcılar, Toner, Kartuş, Tarayıcı, modem/router/switch/network kartı, Güvenlik Kamerası |
| Ses ve görüntü ekipmanı | ✅ | Bluetooth Kulaklık, Cep Telefonu Kulaklık, Kulaklık, Mikrofon, Ses Sistemleri, Bluetooth Hoparlör, Hoparlör, Soundbar, Ev Sinema, Amfi, Hi-Fi, Müzik Seti, Medya Oynatıcı, Projeksiyon Cihazı, DSLR/Aynasız/Kompakt/Şipşak Fotoğraf Makinesi, Video Kamera, Lens & Objektif |
| Televizyon | ✅ | LED TV, Monitör TV |
| Diğer iletişim cihazları | ✅ | Akıllı Saat, Akıllı Bileklik, Akıllı Takip, Akıllı Gözlük, El Telsizi, DECT Telefon, IP Telefon, Masaüstü Telefon |
| Bilgi ve iletişim aksesuarları | ✅ | Kılıf, Ekran Koruyucu, Kablo, Şarj Cihazı, Powerbank, Hafıza Kartı, Çevirici, Telefon Askısı, Kalem, Araç Kiti, Gimbal, Dock, bilgisayar kabloları/adaptörleri/USB aksesuarları, Stylus, Tablet ekran koruyucu/kılıf, Monitör kolu, Laptop soğutucu/standı, Mouse Pad, Uzaktan Kumanda, TV kablosu/askı aparatı/çoklayıcı, piller |
| Cep telefonu hizmet ücreti | — | (n11'de SIM/hat paketleri var ama tarife fiyatı 08 scraper'ı değil: `Telecom/`) |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Varsayılan plan bu yaprak kategorilerle sınırlı (101 kategori). Elektronik ağacının tamamını
(beyaz eşya, küçük ev aletleri, oyun konsolu, kırtasiye dahil) görmek için `--full-tree`;
08 dışı dalları atmak için `--full-tree --tech-only`.

## Nasıl çalışır

1. **Yetki.** `https://www.n11.com/` bir kez çekilir, sayfadaki `window.model` JSON'undan `mwebAuth`
   okunur. Başlık çerez kavanozuna bağlı değil (başka oturumdan da çalışır) ama her sayfa yüklemesinde
   döndüğü için çalıştırma başında bir kez alınır, 401 gelirse yenilenir.
2. **Yapraklar.** Varsayılan: `TUIK08_LEAVES` (küratörlü liste). `--category` herhangi bir kategori
   yolu alır (baştaki `/` opsiyonel; Git Bash `/foo` argümanını Windows yoluna çevirdiği için
   `bilgisayar/dizustu-bilgisayar` yazmak daha güvenli). `--full-tree` ise ağacı API ile yürür:
   `categoryUrl` + `pg=1` o düğümün çocuklarını (`categories[].categoryDTO.seoUrl`, `hasChild`)
   verir, yani yürüyüş de tarayıcısız.
3. **Sayfalar.** Tek sorgu **20 ürün × 50 sayfa = 1.000 ürün** açar (`pg` 1–50; `ps`/`size`/
   `itemsPerPage` yok sayılır). `srt` altı bağımsız sıralama ekseni açar (`NUMARA11` akıllı sıralama,
   `PRICE_LOW`, `PRICE_HIGH`, `NEWEST`, `SALES_VOLUME`, `REVIEWS`); ölçüldü, pencereler ayrık.
   Günlük bütçe: **her yaprakta üç eksenin ilk sayfası** (en ucuz / en pahalı / akıllı sıralama) —
   yaprak başına fiyat dağılımına yayılmış 60 ürün, 3 istek.
4. **Paralel çekim.** `asyncio` + worker başına bir `curl_cffi` oturumu; global `--rate-limit` her
   isteği paceler. Sonuçlar ilan (`id`) bazında tekilleştirilir.
5. **Sınıflandırma.** `tuik08.classify(ürün adı, yaprak kategori etiketi)`. Tam kategori yolu
   geçilmez: "Bilgisayar" ile başlayan bir yol altındaki her aksesuarı bilgisayar sanardı.

## API notları (2026-11-28 ölçüldü)

- **`withProduct=true` şart.** Bu parametre olmadan cevap yalnızca filtreleri döner (60 KB),
  `productListingItems` boş gelir. Açıkken cevap 180 KB (20 ürün, ürün başına ~9 KB).
- **`page` 1 tabanlı** (`pg=0` = `pg=1`), `pg=51` ve sonrası HTTP 200 + **boş liste + totalCount 0**
  döner (hata değil, sessiz tavan).
- **`size` yok.** Sayfa başına 20 ürün sabit; `ps`, `size`, `itemsPerPage` denendi, hiçbiri etkilemez.
- **`srt`** değerleri: `NUMARA11`, `PRICE_LOW`, `PRICE_HIGH`, `NEWEST`, `SALES_VOLUME`, `REVIEWS`.
- **`minp` / `maxp`** fiyat filtresi çalışır ve **alt sınır dahil** (`minp=379.99` → 379,99 TL'lik
  ürünler de gelir), `totalCount` filtreye göre yeniden hesaplanır.
- **`PRICE_LOW` tam artan değil** (sıralama sepet fiyatına göre): arada 400,05 → 447,18 → 380,11
  gibi sıçramalar olur. Bu yüzden fiyat imleci "görülen en yüksek fiyat"ı değil **son okunan ürünün
  fiyatını** yeni alt sınır yapar; aksi halde yaprağın ~%4'ü sessizce atlanıyordu
  (klavye: 3.259 ↔ 3.519 tekil satır, site 3.396 diyor).
- **`totalCount` yaklaşık.** n11 yayında olmayan ilanları da sayıyor ve sayfa sayfa kayıyor
  (klavye: site 3.396 dedi, 3.519 tekil satır toplandı). Tekilleştirme bu yüzden zorunlu.
- `Authorization` başlığı `window.model.mwebAuth`'tan gelir; `api_random` her sayfa yüklemesinde döner,
  bu yüzden çalıştırma başında bir kez alınır ve 401'de yenilenir.
- Fiyat alanları: `displayPrice` (listede görünen fiyat, **bizim `price` kolonumuz**), `oldPrice`
  ("24.809 TL" biçiminde, üstü çizili liste fiyatı → `regular_price`), `price` ise **sepette**
  geçerli fiyat (Yetkisiz alışveriş için kullanılmaz). `discountRate` listede `%0`/boş gelir,
  `discount_rate` kolonu `oldPrice` ile `displayPrice`'tan hesaplanır.

## Hız sınırı: en önemli kısım

`mobileapi.n11.com` arkasında Cloudflare var ve hoşuna gitmeyen hızda **HTTP 429 (error 1015)**
döner. Ban saniyelik değil: 400 istek/sn'lik bir patlamadan sonra API **~90–120 saniye** boyunca
kapalı kaldı, o arada pacer ne olursa olsun her istek 429 aldı.

| Ölçüm | Sonuç |
|---|---|
| 2 istek/sn, 60 sn, 4 worker | 118/118 HTTP 200 |
| 4 istek/sn, 60 sn, 6 worker | 30/229 HTTP 429 |
| 3,3 sn'de 60 istek (18/sn) | hepsi 200 |
| 0,3 sn'de 120 istek (400/sn) | 49/120 HTTP 429, ardından ~2 dk tam ban |

Bu yüzden varsayılan `--rate-limit 2`, `--workers 4`. 429/403 geldiğinde **bütün worker'lar**
durur (`--ban-sleep 60`, her denemede 60 → 120 → 180 sn) çünkü blok IP bazlı. Varsayılan çalıştırma
303 istek / ~2,5 dk; tek bir 429 görmedi.

## Tam tarama (`--max-pages 0`): fiyat bandı ikili bölme

2,4 milyon ürünlü bir yaprak (kılıf) ya da 630 bin ürünlü bir giyim yaprağı tek sorguyla okunamaz;
tek sorgu 20 × 50 = 1.000 ürün açığa çıkarır. İlk sürüm bir **fiyat imleci** kullanıyordu
(`PRICE_LOW` 1–50 sayfa oku, `minp`'i okunan son fiyata çek, tekrarla). Elektronikte doğru göründü,
giyimde yanlıştı: `PRICE_LOW` monoton değil, yani 50. sayfa "en ucuz 1.000 ürün" değil, bu yüzden her
pencere sıralama gürültüsünün tavana attığı ürünleri sessizce düşürüyordu. Ölçüm (`kadin-gomlek`,
15.827 ilan): imleç **7.743 satır (%49)**, 10 dk, 1,0 istek/sn — sayfalar sırayla çekildiği için hız da
yarı yarıya düşüktü.

`minp` / `maxp` gerçek filtreler, o yüzden tarama artık **onlar üzerinden ikili bölme** yapıyor:
bandı yokla (`categoryUrl` + sınırlar, sayfa 1) → `totalCount` 50 sayfaya sığıyorsa bandın bütün
sayfalarını paralel oku → sığmıyorsa **ortanca ilanın fiyatından** ikiye böl (o yoklama sayfası da
veridir) ve `[low, middle]` / `[middle+0,01, high]` olarak özyinele. Bölünemeyen bant (tek fiyat
noktası bandın tamamını tutuyor) altı sıralamayla, bir sıralama yeni satır eklemeyene kadar taranır.
Aynı yaprak, yeni ölçüm: **16.860 satır (sitenin kendi saydığı 15.827'nin %106'sı — site eksik
sayıyor)**, 9,1 dk, 2,0 istek/sn, 1.080 istek, ilan başına 0,064 istek. Ana (yaprak olmayan)
kategoriler de çalışıyor: `mayo-bikini-pareo/pareo-kimono-kaftan` → 2.162 ilana karşılık 2.185 satır,
122 istek / 63 s.

| Ölçüm | İstek | Süre | Satır | Site sayısı | Oran |
|---|---|---|---|---|---|
| `kadin-gomlek`, eski imleç | 390 | 10,0 dk (1,0/sn) | 7.743 | 15.827 | %49 |
| `kadin-gomlek`, bant bölme | 1.080 | 9,1 dk (2,0/sn) | 16.860 | 15.827 | %106 |
| `pareo-kimono-kaftan` (ana kategori) | 122 | 1,1 dk | 2.185 | 2.162 | %101 |

## Çalıştırma

```bash
# plan: kaç yaprak, kaç istek, hangi kategoriler
python InflationItems/Codes/Marketplace/n11/scraper.py --dry-run

# günlük çalıştırma (101 yaprak × 3 sıralama, sayfa 1)
python InflationItems/Codes/Marketplace/n11/scraper.py

# tek kategori, bütün sayfalar
python InflationItems/Codes/Marketplace/n11/scraper.py \
    --category bilgisayar/dizustu-bilgisayar --category-label "Dizüstü Bilgisayar" --max-pages 0

# tek kategori, 3 sayfa × 3 sıralama
python InflationItems/Codes/Marketplace/n11/scraper.py \
    --category bilgisayar/cevre-birimleri/mouse --max-pages 3

# elektronik ağacının tamamı, 08 dışı dallar hariç, altı sıralamanın hepsi
python InflationItems/Codes/Marketplace/n11/scraper.py --full-tree --tech-only --sorts all

# kısa deneme: ~3 bin satırda durur, *_limit.csv yazar (cleanup.sh 1 gün sonra siler)
python InflationItems/Codes/Marketplace/n11/scraper.py --limit 3000
```

| Seçenek | Varsayılan | Ne yapar |
|---|---|---|
| `--category URL` | — | Taranacak kategori yolu (tekrarlanabilir); verilirse küratörlü liste kullanılmaz |
| `--category-label AD` | yolun son parçası | `--category` çalıştırmasında sınıflandırma ipucu |
| `--full-tree` | kapalı | Elektronik ağacını yürüyüp **bütün** yaprakları tarar |
| `--tech-only` | kapalı | `--full-tree` ile: beyaz eşya / küçük ev aleti / konsol / kırtasiye dallarını atlar |
| `--sorts LIST` | `NUMARA11,PRICE_LOW,PRICE_HIGH` | Sıralama eksenleri; `all` = altısı |
| `--max-pages N` | 1 | (yaprak, sıralama) başına sayfa; `0` = fiyat bandı ikili bölme (tam tarama) |
| `--workers N` | 4 | Eşzamanlı işçi = uçuştaki `AsyncSession` sayısı (hız sınırı ayrı) |
| `--rate-limit RPS` | 2 | Tüm işçilerin toplam istek hızı tavanı (istek/sn); `0` = kapalı (**429 riski**) |
| `--ban-sleep SEC` | 60 | 429/403 sonrası bütün worker'ların beklemesi |
| `--auth BAŞLIK` | — | Bilinen `Authorization` başlığını kullan (warm-up yapmaz) |
| `--limit N` | 0 | Yaklaşık bu kadar üründe durur, `*_limit.csv` yazar |
| `--max-minutes M` | 0 | Süre dolunca durur ve eldekini yazar |
| `--stream` | kapalı | Satırları geldikçe yazar (milyonlarca satır için) |
| `--output YOL` | tarihli yol | CSV yolu |
| `--dry-run` | — | Planı yazdırır, istek atmaz |

2026-11-30'dan beri günlük kuyrukta değil ve GitHub workflow'u kapalı (n11 tamamen taranamıyor);
sunucuda elle `bin/run_scraper.sh n11` ile çalıştırılabilir (`deploy/scraper-server/`).

## Ölçülen çalıştırmalar (2026-11-28, geliştirici PC'si)

| Çalıştırma | İstek | Süre | Satır | Dosya |
|---|---|---|---|---|
| varsayılan (101 yaprak × 3 sıralama, sayfa 1) | 304 | 152 s (2,0 istek/sn) | 5.821 tekil (5.425'i sepette) | 1,8 MB |
| `--category kadin-giyim-aksesuar/kadin-gomlek --max-pages 0` | 1.080 | 9,1 dk | 16.860 tekil (site 15.827) | 5,2 MB |
| `--category bilgisayar/cevre-birimleri/klavye --max-pages 0` | 164 | 90 s | 3.519 tekil (site 3.396 diyor) | 1,2 MB |
| `--category bilgisayar/cevre-birimleri/mouse --max-pages 2` | 7 | 3 s | 118 tekil | 40 KB |

Kalem dağılımı (varsayılan çalıştırma): aksesuar 1.840, çevre birimi 1.667, ses/görüntü 1.043,
bilgisayar 285, diğer iletişim 253, cep telefonu 220, televizyon 117, sepet dışı 396.

## Çıktı

`InflationItems/Datas/Marketplace/n11/n11_YYYY-MM-DD.csv`

```
product_name,price,category_number,sub_category_number,site_category,site_category_path,
regular_price,discount_rate,product_id,url
```

İlk dört kolon 08'in ortak düzeni (PTT AVM ile birebir aynı), `price` ve `regular_price` sayı (TL),
`category_number` her satırda 8, `sub_category_number` `tuik08.py`'deki 7 haneli kalem kodu
(`0` = sepette değil). `product_id` = **ilan** (satıcı) id'si; aynı modelin farklı satıcıları ayrı
satır kalır, `url`'in `?magaza=` parametresi satıcıyı taşır.

## Bilinen veri kusurları

- **Satıcı hatası kategoriler.** "Klavye" altında tuş başlığı (keycap), "Fare" altında Hyundai 50 inç
  QLED TV, "Kılıf" altında dikiş makinesi çantası çıkabiliyor. `site_category` / `site_category_path`
  bunu görünür tutar.
- **Aynı ürünün çok satıcısı.** Tekilleştirme ilan id'sine göre; aynı modelin farklı satıcı ilanları
  ayrı satır kalır (fiyat farkı bilgi taşır).
- **Örnekleme, tam envanter değil.** Varsayılan çalıştırma yaprak başına 60 ürün: her sıralamanın ilk
  sayfası. Tam envanter için `--max-pages 0`.
- **Anahtar kelime sınıflandırması.** Varsayılan çalıştırmada görülen örnekler: "22 Inç Led Lcd Tv
  Askı Aparatı" adında `tv` geçtiği için `0814007` (televizyon) aldı — aksesuar olması gerekirdi;
  "… Masaüstü Ofis Telefon Seti" ` masaustu ` kuralına takılıp `0813101` (bilgisayar) aldı. Kural
  dosyası (`tuik08.py`) bütün 08 scraper'larıyla ortak olduğu için burada değiştirilmedi.
- **Fiyat `price` = liste fiyatı.** n11'in "sepette" indirimi (kupon/sepette ek indirim) alınmaz;
  CPI için herkese açık görünen fiyat kullanılır.

## Bakım notları (n11 değiştirirse)

| Kırılacak yer | Belirti | Yeni değer nerede |
|---|---|---|
| `window.model` sayfa şablonu | `window.model not found` | herhangi bir n11 sayfasının HTML'i, `<script>window.model = {…}</script>` |
| `mwebAuth` alan adı | warm-up "found no mwebAuth" | aynı JSON'daki başlık alanı |
| `Authorization` biçimi | sürekli 401 | `listing.bundle.*.js` içindeki `api_key=web, api_hash=…, api_random=…` |
| API yolu | 404 | `listing.bundle.*.js` içinde `"/search"` + `/mobileapi/rest` |
| `categories[].categoryDTO.seoUrl` | `--full-tree` boş | `--full-tree --dry-run` çıktısı; API'nin `categories` dizisi |
| `srt` anahtarları | sıralama değişmiyor | `listing.bundle.*.js` içindeki `sorts:[…]` listesi |
| fiyat alanları | `price` 0 / boş CSV | tek ürünün JSON'u: `displayPrice`, `oldPrice`, `price` |
| sayfa tavanı | sayfa 50'den sonrası boş | `pagination.itemsPerPage` + `--max-pages` |
| `minp`/`maxp` filtresi | tam tarama satır sayısı site sayısının altına düşer | bandı yoklayıp `pagination.totalCount` karşılaştır |
