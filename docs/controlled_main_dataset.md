# Kontrollü ana veri — v2 aday sürümü

19 Aralık 2026; [İP3 / #5](https://github.com/hillalay/turkish-morph-uncertainty/issues/5).
**240 aday, 0 insan onayı, 240 bekleyen inceleme. Veri dondurulmadı; ana deney
yapılmadı.** Bu aşama otomatik teknik hazırlıktır. Protokolün ortak kabulü ve
her kaydın gerçek insan incelemesi ana deney öncesinde tamamlanmalıdır.

Hilal Ay'ın Zeyrek adapter'ı, ek sayımı, v1 sözleşmesi ve tokenizer hizalaması
yeniden kullanıldı. İnsan tarafından onaylı 40 örnek ve iki pilot deneyin
içeriği korunuyor. Yeni adaylar mevcut pilotun onaylarını devralmaz.

## Tasarım ve neden bu şekilde kurulduğu

Pilot, aynı tokenlaşmış prefix altında ilk-token entropy'nin hedef biçimden
bağımsız olduğunu gösterdi. Ana tasarım ortak prefix'i hedefe özgü NLL/rank
karşılaştırmaları için korur. Entropy'nin ortalaması ve sonraki-token değerleri
token yoluyla birlikte incelenmelidir. Birincil metrik tercihi protokolün ortak
incelemesinde kesinleşecek; bu veri hazırlığı tercihi otomatik değiştirmez.

15 isim ve 15 fiil kökü × 4 biçim × 2 bağlam = **240 aday**. Her POS için ek
sayısı 1/2/3 düzeylerinde **30/60/30** kayıt vardır. Toplam dağılım 60/120/60'tır;
üç ek düzeyi eşit büyüklükte değildir. İsim/fiil hücrelerinin birbiriyle dengesi
amaçlanmıştır. 30 kök ailesi, 60 karşılaştırma grubu ve 180 yönlü karşıtlık
bulunur; bunlar 240 bağımsız gözlem veya 180 bağımsız etki değildir.

| Biçim | İsim örneği | Ek | Fiil örneği | Ek |
| --- | --- | ---: | --- | ---: |
| f1 | eve: A3sg + Dat | 1 | geldi: Past + A3sg | 1 |
| f2 | evlere: A3pl + Dat | 2 | geldim: Past + A1sg | 2 |
| f3 | evime: A3sg + P1sg + Dat | 2 | gelmedi: Neg + Past + A3sg | 2 |
| f4 | evlerime: A3pl + P1sg + Dat | 3 | gelmedim: Neg + Past + A1sg | 3 |

Sıfır yüzeyli A3sg açık ek sayılmaz. İsimde durum dative olarak sabittir.
Çoğulluk f1→f2 ve f3→f4; iyelik f1→f3 ve f2→f4 ile ayrı karşılaştırılır.
Fiilde üçüncü tekil f1→f3 ve birinci tekil f2→f4 olumlu→olumsuz karşıtlıkları
kullanılır. Kişi değişimi birincil karşıtlık olarak eklenmedi.

İsimler mekân bildiren köklerden seçildi; aynı iki prefix bütün isimlerde
kullanılır. Fiillerin iki prefix'i köke göre yazıldı ve aynı dört çekimde
korundu. `continuation_for_review`, bağlam uygunluğunu incelemeye yardımcı bir
cümle devamıdır; **model girdisine eklenmez**. Ölçüm girdisi hâlâ `prefix + target`.
Özellikle çoğul ve iyelikli mekânların doğallığı insan incelemesi gerektirir.
Gerekirse uygun olmayan kök/bağlam değiştirilecek ve yeni sürüm yeniden incelenecek.

122 hedef tek, 118 hedef iki tokenlıdır. Karakter uzunluğu 3–11 aralığındadır.
Bu dağılım sonuç metriklerine göre seçilmedi; NLL/entropy hesaplanmadı. Token
sayısı, biçim uzunluğu ve ek sayısı birlikte değişebilir. Sıklık kontrolü yoktur.
Sıfır ek, türetim, klitik ve ek-fiil önceki kapsam uyarınca dahil edilmedi.

180 karşıtlığın 38'i tek→tek, 92'si tek→iki, 50'si iki→iki tokenlıdır.
Tek→tek çiftlerde ortak prefix altında entropy farkı hedef morfolojisini
ayıramaz. Bu ayrımlar analizde ayrı raporlanmalıdır; yalnız veri büyütmek bu
metrik sınırını çözmez. Eski pilotla tam prefix/hedef eşleşen üç aday vardır:
`main-v01-c01-f2`, `main-v01-c01-f4`, `main-v04-c01-f2`. Bu veri bağımsız bir
held-out doğrulama kümesi değildir; pilot ve ana veri birlikte toplanarak
örnek sayısı büyütülmez. [Makine kaydı](validation/controlled_dataset_2026-12-19.json).

## Sürüm ve dosyalar

Plan: [controlled_main_plan.v1.json](../data/design/controlled_main_plan.v1.json).
Kökler, dört açık hedef biçimi, bağlamlar ve inceleme devamları bu dosyadadır.
Kaynak metinler proje için yazılmış adaylardır; dış bir metin derleminden
aktarılmadı. Yeni bir dış veri lisansı varsayılmıyor. Zeyrek ve Nafie gibi
bağımlılıkların kendi koşulları geçerlidir; ağırlıklar veri paketinde dağıtılmaz.

[data/main/controlled_v2_draft/](../data/main/controlled_v2_draft/) içeriği:

| Dosya | İşlev |
| --- | --- |
| `dataset.jsonl` | V2 zarf içinde değişmeden kullanılan v1 `sample`, grup alanları ve gerçek tokenizer çıktısı |
| `groups.json` | Dört biçimin grup üyeliği; açık düşük/yüksek ekli çift kimlikleri |
| `analyses.jsonl` | Gerçek Zeyrek analizleri, alternatifler ve seçili v1 örneğinin hash'i |
| `review_sheet.csv` | İnsan incelemesi için aday metin, morfem yolu, token sayısı, içerik hash'i ve boş karar hücreleri |
| `review.json` | Her tam v2 kayda ve grup manifestine bağlı insan kararları; şu anda hepsi pending |
| `summary.json` | Aday dağılımları ve sınırlılıklar; onaylı deney sonucu değildir |
| `metadata.json` | Kaynak/çıktı hash'leri, bağımlılıklar, tokenizer revizyonu/backend hash'i ve ayarlar |

[dataset.v2.schema.json](../data/schema/dataset.v2.schema.json) ayrı bir şemadır.
`sample`, v1 şemasına referans verir. Eski `dataset.schema.json`, CSV hattı,
pilot kimlikleri ve eski sonuç sürümleri değişmedi. V2 doğrulayıcı ayrıca
morfem yolunu, kontrol edilen özellikleri, tam grup üyeliğini, çift yönlerini,
gerçek prefix token ID eşitliğini ve hizalama aralıklarını kontrol eder.
Eski deney betiğine v2 zarf doğrudan verilmez; #6 kapsamında yalnız `sample`
alanları ölçüme yansıtılırken v2 tasarım kimliği ve hash'leri deney metadata'sına
ayrıca bağlanmalıdır.

## Tekrar üretim ve inceleme

Kullanıcı incelemeyi iki kişinin paylaşacağını belirtti. Aynı kökü bölmeyen
120+120 hazır tablolar ve kısmi kararları birleştirme komutları
[paylaşılan inceleme kılavuzundadır](paired_analysis_and_shared_review.md).
Özgün inceleme manifesti ve bu sayfadaki tam tablo yöntemi korunur.

Kurulu morfoloji/Transformers ortamı ve önbellekte sabit Nafie tokenizer'ı
gereklidir. Model ağırlıkları yüklenmez; CUDA çıkarımı yapılmaz.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --check
```

Bu komut gerçek analizleri ve tokenizer çıktılarını yeniden üretir; kayıtlı
dosyalarla bayt düzeyinde karşılaştırır ve mevcut inceleme manifestini denetler.
Salt okunurdur. Yeni bir taslak üretmek için yeni dizin kullanılır:

```powershell
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --output-dir .cache/controlled_candidate_check
```

Var olan dizine üretim reddedilir. İnsan kararları yeniden üretim sırasında
sıfırlanmaz. Yeni veri/bağlam veya karşıtlık değişikliği yeni içerik ve inceleme
gerektirir. Yayımlanmış içeriği değiştirirken yeni veri sürümü ve ilgili
kök/bağlam kimlikleri kullanılmalı; eski kimlik farklı içerikle tekrar
yayımlanmamalıdır. Kaynak hash politikası UTF-8 LF normalizasyonudur; veri çıktı
hash'leri **gerçek dosya baytlarını** kullanır. `.gitattributes` yeni veri
dosyalarının LF kalmasını sağlar. Eski deney manifestleri değiştirilmez.

İnceleyen kişi `review_sheet.csv` dosyasının bir **kopyasında** şu dört sütunu
doldurur: `status`, `reviewer`, `reviewed_at`, `notes`. Diğer hücreler korunur.
`status` yalnız `pending`, `approved`, `rejected` olabilir. Onay/ret için gerçek
inceleyen adı ve saat dilimi içeren ISO tarih gerekir; örnek tarih biçimi
`2026-12-19T16:30:00+03:00`. Bu örnek bir inceleme yapılmış olduğu anlamına gelmez.
Ret gerekçesi `notes` alanına yazılır. Bekleyen kayıtta ad/tarih boş kalır.

Her kayıtta kontrol edilecekler: yüzey biçimi ve morfem yolu; alternatifler
arasındaki seçimin uygunluğu; prefix ve inceleme devamının hedefle dilbilgisel
ve anlamsal uyumu; aynı grup içindeki dört biçimin karşılaştırılabilirliği.
Otomatik hizalama başarısı dilbilgisel doğruluk veya insan onayı değildir.

```powershell
Copy-Item data/main/controlled_v2_draft/review_sheet.csv .cache/review_decisions.csv
# Kopyadaki gerçek inceleme kararlarını doldurduktan sonra:
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --import-review-csv .cache/review_decisions.csv
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --check --require-reviewed
```

İçe aktarma içerik/hash değişikliklerini, eksik/yinelenen satırları ve önceki
kararların sessizce silinmesini reddeder. İnceleme manifesti atomik yazılır.
İlk boş tablo içe aktarılsa bile hiçbir kayıt otomatik onaylanmaz. Mevcut
durumda son komut **beklenen biçimde başarısızdır: 240 insan incelemesi bekliyor**.
CSV'ye yalnız gerçekten verilen kararlar yazılmalıdır.

## Ana deneye geçiş

Teknik aday hazırlığı tamamlandı. #3/#4 kapsamında metrik önceliği ve protokol
kararı, gerçek insan incelemesi, varsa düzeltme/dışlama kaydı, veri sürümünün
dondurulması ve RTX 4070 için hesaplama profili kararı hâlâ gereklidir. Bu
şartlar oluşmadan bu dosyalar onaylı ana veri veya ana deney sonucu sayılmaz.
Arayüz bu iş akışının gereği değildir; inceleme CSV/JSON ile yürütülebilir.

Doğrulama: **179 test başarılı, 0 hata/atlama**. Ayrı süreçte yedi çıktı dosyası
birebir yeniden üretildi. Boş karar CSV'sinin içe aktarılması bekleyen insan
incelemesinin baytlarını değiştirmedi. `--require-reviewed` onaysız adayları
beklenen biçimde reddetti. Eski pilot, iki deney ve mevcut kaynak kodu korundu.
