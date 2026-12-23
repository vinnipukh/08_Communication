# PTT AVM scraper

`scraper.py` — PTT AVM (`https://www.pttavm.com`) sitesinin tamamı (2026-12-04'ten beri varsayılan). Her ürün bir TÜİK
2026 ana grubuna (01–13) ve 7 haneli kalem koduna sınıflanır; **her ana grup kendi dosyasına** yazılır (bkz. Çıktı).

PTT AVM bir **pazaryeri** olduğu için TÜİK 08 klasörünün dışında, `Codes/Marketplace/` altında durur:
kod `InflationItems/Codes/Marketplace/PttAvm/`, veri `InflationItems/Datas/<NN_Grup>/PttAvm/`
(2026-12-04 öncesi tek dosya: `InflationItems/Datas/Marketplace/PttAvm/`).

Tarayıcı yok, çerez yok, Cloudflare yok. Sitenin ürün listesi React ile çiziliyor ama arkasındaki her şey
düz JSON: `https://bff.pttavm.com/api/v1/search` ve `.../search/facets`. Scraper yalnızca bu iki uçla
konuşur. **Async**: `curl_cffi.AsyncSession` ile, worker başına bir oturum (bkz. aşağıdaki
"Eşzamanlılık" bölümü).

## TÜİK 08 kalemleri

| Kalem | Ürün var mı | Kaynak (site kategorisi, 2026-11-27 taraması) |
|---|---|---|
| Cep telefonu | ✅ | Telefon & Aksesuar > Android Telefonlar, iPhone (iOS) Telefonlar, Tuşlu Telefonlar, Yenilenmiş Telefonlar |
| Bilgisayar | ✅ | Bilgisayar & Tablet > Dizüstü, Masaüstü, Tabletler |
| Bilgisayar çevre birimleri | ✅ | Bilgisayar Bileşenleri, Çevre Birimleri, Monitörler, Veri Depolama, Ağ & Modem, Yazıcı & Aksesuarları |
| Ses ve görüntü ekipmanı | ✅ | Kulaklıklar (bluetooth / kablolu / kulak içi), Hoparlörler, Ses Sistemleri, Foto & Kamera > Fotoğraf Makineleri, Kameralar, Aksiyon Kameralar |
| Televizyon | ✅ | Televizyon & Ses Sistemleri > Televizyonlar |
| Diğer iletişim cihazları | ✅ | Akıllı Saatler, Akıllı Bileklikler, Akıllı Takip Cihazları, Telsizler |
| Bilgi ve iletişim aksesuarları | ✅ | Kılıflar, Ekran Koruyucular, Kablolar, Şarj Adaptörleri, Powerbank, Kordonlar, Stylus Kalemler |
| Cep telefonu hizmet ücreti | — | |
| İnternet hizmet ücreti | — | |
| Bilgi ve iletişim ekipmanı bakım / onarım ücreti | — | |
| Dijital içerik / streaming platform aboneliği | — | |

Varsayılan kapsam **sitenin tamamı**: menüdeki 16 üst kategori (`elektronik-c-1` … `film-muzik-ve-oyun-c-16`;
facets uç noktasında "tüm kategoriler" düğümü yok, boş `category` HTTP 400 döner). 2026-12-04 kuru çalıştırma:
4.443 kategori, 3.789 yaprak, sitenin saydığı 16,5 milyon ilan. Eski varsayılan (Elektronik + Foto & Kamera)
`--electronics` ile hâlâ seçilebilir.

Kapsam dışı (aynı CSV'ye yazılır, `site_category` ile ayrılabilir, `sub_category_number = 0`): giyim, kitap,
süpermarket vb. tüm elektronik dışı dallar ve elektronik içinde
Beyaz Eşya, Elektrikli Ev & Mutfak Aletleri, Isıtma & Soğutma Sistemleri ve oyun konsolları, drone'lar,
scooter'lar gibi 08 sepetine girmeyen ürünler. Sadece 08 kalemlerini toplamak için `--tech-only`
(Beyaz Eşya, küçük ev aletleri ve ısıtma/soğutma dallarını atlar).

## Nasıl çalışır

1. **Ağaç.** `/api/v1/search/facets` tek bir düğümün kategori facet'ini verir: etiket, ürün sayısı ve alt
   kategoriler (`<slug>-c-<id>`). Elektronik köklerinden başlayan bir BFS tüm ağacı kurar; yalnızca
   **yaprak** kategoriler taranır, böylece hiçbir alt ağaç iki kez çekilmez.
2. **Fiyat katmanları.** Tek bir sorgu en fazla `size * 50` ürün verir (`page` 0'dan başlar, 50. sayfa
   reddedilir). Bundan büyük bir yaprak, sitenin kendi fiyat bantlarıyla (`price=min:max`, API bandı
   filtrelenmiş aralık için yeniden hesaplar) parçalanır. Katmanlar aynı zamanda örneklemi listenin
   başına değil fiyat dağılımına yayar.
3. **Paralel çekim.** Her (yaprak, katman) önce sayfa 0'ı yoklar; dönen `actualTotalCount` o katmanın kaç
   sayfa olduğunu söyler. Yoklamalar ve sayfalar `asyncio` ile paralel gider (işçi başına bir
   `curl_cffi` oturumu, Chrome TLS parmak izi), sonuçlar ürün id'siyle tekilleştirilir.
4. **Sınıflandırma** (`coicop.py`). Sitenin kategori yolu (`Giyim & Aksesuar > Kadın > Giyim > Pantolon`)
   üst kategori başına sıralı anahtar kelime kurallarıyla ana grubu ve kalemi seçer; kurallar kökün
   *altındaki* yolu okur (kök adları "Yapı Market & Bahçe", "Takı & Gözlük & Saat" her ürünü bahçe/saat
   yapardı). Giyimde cinsiyet/yaş yoldan (kadın, erkek, kız/erkek çocuk, bebek), parça adından kalem.
   Yalnızca elektronik dalları ürün adına bakar: `tuik08.classify(ürün adı, yaprak kategori etiketi)`
   7 haneli 08 kalem kodunu
   verir. İpucu olarak yalnızca yaprak etiketi geçilir: tam yol bir mouse için "Bilgisayar & Tablet" ile
   başlıyor ve altındaki her aksesuarı bilgisayar sanardı.

## Eşzamanlılık (async, `--workers 4|8|12`)

Her worker bir `curl_cffi.AsyncSession`'dır; havuzdan oturum alıp tek istek atıp geri bırakır. Yani
`--workers` **aynı anda uçuştaki istek sayısı** ve bağımsız TLS/bağlantı havuzu sayısıdır; ayrıca
semaphore yok. `--rate-limit` bundan bağımsız ikinci bir tavan (varsayılan 100 istek/sn).

Ölçüm (2026-11-28, `--tech-only`, 1.161 istek, 245 yaprak):

| workers | rate-limit | süre | hız | satır |
|---|---|---|---|---|
| 4 | 100 (varsayılan) | 21,0 s | 55/sn | 17.445 |
| 8 | 100 | 12,7 s | 92/sn | 17.444 |
| 12 | 100 | 12,7 s | 91/sn | 17.444 |
| 8 | kapalı | 7,0 s | 165/sn | 17.444 |
| 12 | kapalı | 5,4 s | 216/sn | 17.444 |

8 ve 12 varsayılan limitte aynı: 100 istek/sn tavanı bağlıyor, worker sayısı değil. Tavanı açınca
12 worker 216 istek/sn'ye çıkıyor. Tek yaprakta (ör. `akilli-saat-c-186`, tüm sayfalar) worker
sayısı az fark eder (4: 8,6 s · 8: 6,0 s · 12: 6,0 s), çünkü fiyat imleci dalgaları sırayla
bağımlıdır; fark 245 yaprak paralel taranınca ortaya çıkar. Üç worker sayısı da **birebir aynı
satırları** üretiyor (17.444), yani sonuç eşzamanlılığa bağlı değil.

## API notları (2026-11-27 ölçüldü)

- `page` **0 tabanlı**: `page=0` ilk sayfa, `page=1` ikinci sayfa. Bir tabanlı sanıp 1'den başlamak
  her sorgunun ilk `size` ürününü sessizce atlar.
- `size` 1–72, `page` 0–49. Yani bir sorgu en fazla `size * 50` ürün açığa çıkarır; 700 bin ürünlü bir
  yaprağı tamamen görmek için fiyat katmanları şart.
- Yanıt başına ~0.1–0.35 s; 16 paralel işçiyle throttling görülmedi (varsayılan 12).
- **`price=min:max`** (`:700`, `700:1000`, `850:`) bir sorguyu filtreler ve gerçekten çalışır
  (941.788 ürünlük kategoride `:300` 131.050 döndü). **Ama facets uç noktası `price` filtresini
  yok sayar**: `850:` için istendiğinde bile yaprağın *filtresiz* beşte-birlik dilimlerini
  (`:300`, `300:400`, …) döndürür. Bu yüzden "bandı tekrar böl" stratejisi hiç daraltmaz — bir kez
  denendi ve üç seviye derinlikte aynı ürünleri ~3 kez okudu (çocukların toplamı 551.441, ebeveyn
  99.169). 2026-11-27'de düzeltildi: bütçeli çalıştırma yaprağı **yalnızca bir kez** kendi bantlarına
  böler, tam tarama (`--max-pages 0`) ise **fiyat imleci** kullanır — 50 sayfayı fiyat artan sırada
  oku, okunan en yüksek fiyatı yeni alt sınır yap, tekrarla. Tarama başına ~1 ek istek
  (3.600 üründe bir), pratikte istek başına ~71 ürün.
- Facet'teki ürün sayıları **yaklaşık**: yayında olmayan ürünleri de sayıyor (767 diyen kategori 554
  tekil ürün verdi). Sayfalar arasında kayma nedeniyle tekrarlar da olur; ikisi de tekilleştirmeyle
  toparlanır.
- Fiyat: `priceInfo.discountedPrice` (indirim varsa indirimli, yoksa normal fiyat). API'nin kendi
  `discountRate` alanı listede hep 0 geliyor; `discount_rate` sütunu normal/indirimli fiyattan hesaplanır.

## Çalıştırma

```bash
# plan: kaç kategori, kaç katman, kaç sayfa
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --dry-run

# varsayılan: sitenin tamamı, katman başına 1 sayfa
python InflationItems/Codes/Marketplace/PttAvm/scraper.py

# tam envanter, sitenin tamamı (milyonlarca satır: --stream şart)
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --size 72 --max-pages 0 --stream

# sadece Elektronik + Foto & Kamera (2026-12-04 öncesi varsayılan)
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --electronics

# sadece 08 sepetine giren dallar
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --tech-only

# tek kategori, tüm sayfalar (sorgu başına 50 sayfa sınırına kadar)
python InflationItems/Codes/Marketplace/PttAvm/scraper.py \
    --category cep-telefonu-kilifi-c-175 --max-pages 0

# kısa deneme: 3 bin satırla durur, *_limit.csv yazar (cleanup.sh 1 gün sonra siler)
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --limit 3000
```

| Seçenek | Varsayılan | Ne yapar |
|---|---|---|
| `--category SLUG` | sitenin 16 üst kategorisi | Taranacak kök(ler); tekrarlanabilir |
| `--electronics` | kapalı | Yalnızca `elektronik-c-1` + `fotograf-ve-kamera-c-7` |
| `--tech-only` | kapalı | Beyaz eşya / küçük ev aleti / ısıtma-soğutma dallarını atlar |
| `--workers` | 8 | Eşzamanlı işçi = uçuştaki `AsyncSession` sayısı; **4, 8 veya 12** |
| `--size` | 24 | İstek başına ürün (1–72) |
| `--max-pages` | 1 | (kategori, fiyat katmanı) başına sayfa; `0` = API'nin verdiği tüm sayfalar (50) |
| `--sort` | `relevance` | Katman içinde hangi ürünlerin örnekleneceği: `relevance`, `price_asc`, `price_desc`, `newest`, `best_seller` |
| `--limit` | 0 | Yaklaşık bu kadar üründe durur, `*_limit.csv` yazar |
| `--rate-limit` | 100 | Tüm işçilerin toplam istek hızı tavanı (istek/sn); `0` = kapalı |
| `--max-minutes` | 0 | Bu süre dolunca durur ve eldekini yazar (D&R scraper'ındaki gibi); `0` = sınırsız |
| `--stream` | kapalı | Satırları geldikçe CSV'ye yazar (sıralamaz); milyonlarca satırlık taramada şart |
| `--output` | ana grup dosyaları | Tek CSV yolu (ana gruplara bölmeden) |
| `--split CSV` | — | Tarama yok: mevcut tek dosyayı yeniden sınıflayıp ana grup dosyalarına böler |
| `--dry-run` | — | Planı yazdırır, istek atmaz |

2026-11-30'dan beri günlük kuyrukta değil ve GitHub workflow'u kapalı (n11 tamamen taranamıyor);
sunucuda elle `bin/run_scraper.sh pttavm` ile çalıştırılabilir (`deploy/scraper-server/`).

## Otomatik günlük çalıştırma (Windows)

`run_daily.py`, Windows Görev Zamanlayıcı'da "oturum açıldığında" (2 dk gecikmeyle) çalışacak şekilde
kaydedilir: ağın gelmesini bekler, bugünün dosyaları Hugging Face veri setinde zaten varsa hiçbir şey
yapmadan çıkar, yoksa tam taramayı (`--workers 8 --size 72 --max-pages 0 --stream`) çalıştırıp 9 grup
dosyasını tek commit olarak yükler. Tarama sırasında uykuya geçmeyi engeller; aynı anda ikinci kopyayı
`logs/pttavm_auto/run.lock` ile engeller. Log: `logs/pttavm_auto/<tarih>.log` (gitignore'da); sonunda
üç denemeyi tüketen istek sayısı ve ağ hatası sayısı yazılır. Bu sayılar sıfırdan büyükse o günün
dosyalarında eksik sayfa olabilir; yükleme yine de yapılır.

```powershell
# elle çalıştırma (tarama + yükleme)
python InflationItems/Codes/Marketplace/PttAvm/run_daily.py

# taramayı atla, bugünün yerel dosyalarını yükle
python InflationItems/Codes/Marketplace/PttAvm/run_daily.py --upload-only
```

Hedef repo varsayılan olarak `InflationResearchStudy/InflationResearchStudy` (`PTTAVM_HF_REPO` ortam
değişkeniyle değişir); `hf auth login` ile giriş yapılmış olmalı. Tarama sürerken aynı günün CSV'lerini
yeniden yazar: çalışırken `run_daily.py`yi elle ikinci kez başlatmayın.

## Ölçülen çalıştırma (2026-11-27, geliştirici PC'si)

| Çalıştırma | İstek | Süre | Satır | Dosya |
|---|---|---|---|---|
| `--electronics` (o günkü varsayılan, `--max-pages 1`) | 1.503 | 6–9 s | 22.542 tekil (14.874'ü 08 sepetinde) | 6,5 MB |
| `--tech-only` | 1.163 | 5,5 s | 17.489 tekil (14.702'si sepette) | 5,3 MB |
| `--max-pages 0` (tek yaprak, 767 ürünlük kategori) | 25 | 0,3 s | 554 tekil | 180 KB |

Kalem dağılımı (varsayılan çalıştırma): aksesuar 6.505, çevre birimi 4.029, ses/görüntü 2.368,
bilgisayar 705, cep telefonu 545, diğer iletişim 367, televizyon 355, sepet dışı 7.668.

## Çıktı

Ana grup başına bir dosya (2026-12-04'ten beri):

```
InflationItems/Datas/01_Food/PttAvm/pttavm_YYYY-MM-DD.csv
InflationItems/Datas/03_Clothing/PttAvm/pttavm_YYYY-MM-DD.csv
…
InflationItems/Datas/13_Personal_Care/PttAvm/pttavm_YYYY-MM-DD.csv
```

Klasör adları üst repodaki düzenle aynı (`01_Food`, `02_Alcohol_Tobacco`, `03_Clothing`, `04_Housing`,
`05_Furnishings`, `06_Health`, `07_Transport`, `08_Communication`, `09_Recreation`, `10_Education`,
`11_Restaurants`, `12_Insurance`, `13_Personal_Care`). Sitede 02, 10, 11, 12'ye giren ürün yok; o
dosyalar yazılmaz. `--output YOL` verilirse eskisi gibi tek dosya yazılır. Eski tek dosyalık bir
çalıştırmayı istek atmadan bölmek için:

```bash
python InflationItems/Codes/Marketplace/PttAvm/scraper.py --split InflationItems/Datas/Marketplace/PttAvm/pttavm_2026-12-04_full.csv
```

```
product_name,price,category_number,sub_category_number,site_category,site_category_path,
regular_price,discount_rate,product_id,url
```

İlk dört kolon ortak düzen; `price` sayı (TL), `category_number` ana grup (1–13, dosyanın klasörüyle
aynı), `sub_category_number` 7 haneli TÜİK kalem kodu, ilk iki hanesi `category_number`. Hiçbir zaman
boş değil: ana gruba girip sepette karşılığı olmayan ürün (takı, biblo, matkap ucu…) `0` alır ve kendi
grubunun dosyasında kalır. 2026-12-04 deneme taraması (87.571 satır): %77'si bir kaleme eşleşti, %23'ü `0`.

## Bilinen veri kusurları

- **Satıcı hatası kategoriler.** PTT AVM bir pazar yeri: "Kılıflar" altında dikiş makinesi çantası,
  "Cep Telefonu" altında gizli kamera, "Tabletler" altında oyun kolu çıkabiliyor. `site_category` ve
  `site_category_path` sütunları bunu görünür tutar.
- **Aynı ürünün çok satıcısı.** Tekilleştirme ürün id'sine göre; aynı modelin farklı satıcı ilanları
  ayrı satır kalır (fiyat farkı bilgi taşır).
- **Örnekleme, tam envanter değil.** Varsayılan bütçe katman başına bir sayfa: her yaprak kategori
  fiyat dağılımının her bandından 24 ürün verir. Tam envanter için `--max-pages 0`.
- Ürün adı anahtar kelime kurallarına dayanan sınıflandırma, diğer 08 scraper'larındaki gibi birkaç yüz
  üründe hatalı olabilir. Bu taramada görülen örnek: "Apple Iphone 11,12 Pro Max Uyumlu … Watch 7 N78
  Akıllı Saat" adlı akıllı saat, adında `iphone 11` geçtiği için `0812002` (cep telefonu) aldı —
  `tuik08.py`'de telefon kuralı akıllı saat kuralından önce geliyor. Kural dosyası ortak olduğu için
  burada değiştirilmedi.

### Tam tarama: neden %100 olmuyor (2026-11-27 ölçümü)

`--tech-only --workers 4 --rate-limit 85 --size 72 --max-pages 0 --stream` ile tam tarama:
**58.191 istek, 19,9 dk, 2.965.992 tekil satır (870 MB), 58.191 × HTTP 200** (senkron sürümle; async sürüm aynı algoritmayı kullanır) — hiç 429/403/5xx yok.
Sitenin kendi saydığı 3.949.799 ilanın **%75,1**'i; 245 yaprağın 43'ü %95+, 148'i %80+, 7'si %50'nin altında.

Tavan API'nin kendisi:

- Bir sorgu en fazla `size × 50` = **3.600** ürün verir (72 × 50); `page` 0-49.
- `sort` ekseni 5 kat açar (beş sıralama birbirinden tamamen ayrık ölçüldü: 720'lik örneklerde
  3 ortak id) → **fiyat noktası başına 18.000** ürün.
- Tek fiyat noktası bundan fazlaysa (tek satıcının düz fiyatlı toplu yüklemesi) onu bölecek başka
  eksen **yok**: `renk`, `indirimli_urunler`, `kapida_odeme` parametreleri API tarafından yok sayılıyor
  (sayı değişmiyor), marka facet'i 50 değerde kesiliyor ve o yaprakta ürünlerin yalnızca ~%14'ünü kapsıyor.
- Kalan %25 bu yüzden "erişilemeyen tekrar": dosyadaki en kalabalık fiyat noktası 4.391 satır
  (Kılıflar'da 279,9 TL) — yani kalan satırlar aynı fiyatı tekrar eden varyantlar.

Fiyat imleci bu sınırı zorlar: 3.600'lük dilimi okuyup **okunan en yüksek fiyatın 1 kuruş üstünden**
devam eder; eşitlikte (tek fiyatlı blok) 4 sıralamayı tarar ve yine de blok bitince 1 kuruş yukarı
adımlar. Bu düzeltme olmadan her yaprak ilk düz fiyat bloğunda duruyordu (Kılıflar: 44.576 satır);
düzeltmeyle 525.393 satıra çıktı.
