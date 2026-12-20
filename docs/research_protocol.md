# Araştırma protokolü — inceleme adayı v0.6

20 Aralık 2026 durum güncellemesi. İlgili iş paketi: [İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3).
Durum: **40 örneklik entropy pilotu tamamlandı; ana deney protokolünün ekip
incelemesi ve veri tasarımı kararı bekleniyor**. Hilal Ay’ın PR #9–#10 ile
eklediği v3 ölçüm hattı ve Experiment 002 artık mevcuttur. Aşağıdaki ana veri
ve çıkarımsal analiz seçimleri inceleme önerisidir; iki ekip üyesinin kabul
kaydı yoktur. Pilot bulguları ana deneyden ayrı değerlendirilir.

13 Aralık kullanıcı açıklaması: tarih baskısı ve zorunlu makale biçimi/şablonu
yoktur. Öncelik proje raporudur. Konu onayının alındığına ilişkin kayıt paylaşılmadı.
Raporun giriş ve yöntem taslağı [paper/outline.md](../paper/outline.md) içindedir.

## Araştırma sorusu ve sınır

Türkçe isim ve fiil çekimlerinde açık çekim eki sayısıyla, sabit bir causal dil
modelinin hedef biçimin şaşırtıcılığı ve sonraki-token dağılım belirsizliği arasında
nasıl bir ilişki vardır? Kök, bağlam, sözcük uzunluğu ve token sayısı dikkate
alındığında bulgular nasıl değişir?

Çalışma ek sayısını morfolojik yapının sınırlı bir göstergesi olarak kullanır.
Ek sayısının bütün morfolojik karmaşıklığı temsil ettiği veya gözlenen ilişkinin
nedensel olduğu iddia edilmez. Olumlu, olumsuz ve belirgin ilişki göstermeyen
bulgular raporlanır. İlk kaynaklar ve aktarım sınırları
[literatür ön taramasında](literature_review.md) kayıtlıdır.

## Model, girdi ve mevcut kapsam

- Ana model: `nafie-ai/nafie-473M`.
- Model/tokenizer revizyonu: `20477766abe4ca9e5ef3ef8891164a346887bba8`.
- Girdi: değiştirilmeden `prefix + target`; tek sözcüklü NFC hedef.
- Mevcut kapsam: basit fiil çekimi ve en az bir açık durum eki taşıyan isim;
  mevcut pilot 1–3 açık çekim eki içerir.
- Mevcut v1 kapsamının dışında kalan türetim, ek-fiil, klitik ve çok sözcüklü
  hedefler ana veriye sessizce eklenmez.
- Bu aşamada model eğitimi veya tokenizer değişimi planlanmaz. Hazır model,
  mevcut tek dizilik CUDA/FP16 forward ve FP32 log-softmax profiliyle ölçülür.
- Sıfır ekli kontrol başlangıç kapsamına dahil edilmez; eklenmesi gerekirse
  dilbilgisel karşılaştırılabilirlik ve sürümlü veri kapsamı ayrıca tasarlanır.

Bu maddeler mevcut hattı esas alan taslaktır. Kapsam/ayar değişikliği ana deneyden
önce gerekçesi ve sürümüyle kaydedilir.

## Metrikler ve yorumları

Tam girdide hedef token konumları `[m, n)` ise her hedef tokenı `j`,
`logits[0, j-1, :]` dağılımından değerlendirilir. Teacher forcing altında önceki
gerçek hedef tokenları da bağlamın parçasıdır. Doğal logaritma kullanılır.

| Metrik | Tanım | Yorum |
| --- | --- | --- |
| Word NLL | `-sum(log p(t_j | context, t_<j))` | Seçilen hedef token yolunun toplam şaşırtıcılığı |
| Token başına NLL | `word_nll / token_count` | Modelin kendi token birimi başına ortalama; toplam NLL ile birlikte raporlanır |
| Token entropy | `H_j = -sum_v p(v | context, t_<j) log p(v | context, t_<j)` | Hedef konumundaki tam sonraki-token dağılımının belirsizliği; v3 ile uygulandı |
| Ortalama entropy | `mean_j H_j` | Pilot için seçilen ana entropy özeti; hedef token yolu boyunca ortalama |

Mevcut `leading_space_in_target_v1` politikası hedefin başındaki tek ASCII
boşluğunu ölçülen diziye dahil eder; tam model girdisi değişmez. Metrikler
boşluksuz kelimenin veya tüm alternatif token yollarının ortak olasılığı gibi
sunulmaz. NLL ile entropy farklı olguları ölçer. Tek modelin dağılım entropisi,
epistemik belirsizlik ayrıştırması veya doğruluk ölçümü sayılmaz.

**İlk-token kontrolü:** Aynı prefix, aynı tokenizasyon ayarları ve deterministik
değerlendirme için ilk hedef tokenından önceki dağılım hedefin yazılışına bağlı
değildir. Dolayısıyla tek tokenlı hedeflerin aynı prefix altındaki entropy'leri
aynıdır. Çok tokenlı hedefte sonraki konumlar önceki hedef tokenlarına koşulludur.
Bu nedenle ortalama entropy'deki değişim doğrudan eklerin etkisi olarak
yorumlanamaz; token yolu ve bağlamla birlikte incelenmelidir.

Bu eşitlik matematiksel dağılım için ve aynı önceki token kimlikleri altında
geçerlidir. FP16 uygulamadaki sayısal karşılaştırmalar birebir bayt eşitliği
varsaymaz; hesaplama profili ve önceden belgelenmiş toleransla kontrol edilir.

### Entropy pilotunun uygulama ve kabul kararı

- Hedefin her token konumu için tam sözlük dağılımından entropy dizisi ve bu
  dizinin aritmetik ortalaması v3 sonuçlarında saklanıyor. Pilotta word NLL ve
  token başına NLL yardımcı ölçütlerdi. Ana deney için word NLL önceliği öneriliyor. Entropy toplamı varsa yalnız uzunluğa duyarlı tanı
  olarak verilecek; ana ölçüt yapılmayacak.
- İlk-token entropy dizinin ilk öğesinden türetilecek. Birden çok token varsa
  ilk token hariç ortalama ayrıca tanı olarak hesaplanabilecek; tek tokenlı
  hedefte bu değer **tanımsız/null**, sıfır değil.
- Top-k/top-p, örnekleme sıcaklığı ve kesilmiş sözlük kullanılmayacak. NLL ile
  aynı causal konumlarda FP32 log-softmax üzerinden hesaplama yapılacak.
  `H_j` sonlu ve sayısal tolerans içinde `[0, log(vocab_size)]` olmalı.
- İP2 testleri bilinen uniform ve yoğunlaşmış dağılımları, causal kaydırmayı,
  NaN/sonsuz değerleri, hizalama hatalarını ve eski NLL sonuçlarının değişmemesini
  sınıyor. İlgili testler artık uygulanmıştır; güncel çalıştırma kaydı
  [bütünleştirme kontrolündedir](integration_check_2026-12-19.md).
- Aynı prefix tokenlarını paylaşan örneklerde ilk-token kontrolü yapılacak.
  Bütün hedeflerdeki entropy dizileri aynıysa veya ayrım yalnız ilk-token
  etkisiyse bu bir sonuç olarak raporlanacak; metrik sessizce değiştirilmeyecek.
- Tek ve çok tokenlı örnekler ayrı özetlenecek. Aynı bağlamdaki yalnız tek tokenlı
  çiftler hedef morfolojisine özgü entropy değişimi kanıtı olarak kullanılmayacak;
  bu çiftlerin NLL karşılaştırmaları ayrı gösterilebilecek.
- Pilot, 40 mevcut onaylı kayıttır. Ana entropy özetinin yetersizliği halinde
  gerekçeli protokol değişikliği ana veriyi dondurmadan önce kaydedilecek.

### Mevcut pilotun tasarım tanısı

[Salt okunur tasarım denetimi](validation/pilot_design_audit_2026-12-13.json),
arşivdeki tokenizer sonuçlarından **31 tek tokenlı ve 9 iki tokenlı hedef**
olduğunu gösterdi. Aynı lemma + POS + gerçekleşmiş prefix ile gruplanınca 32
grup bulunuyor; bunların 26'sı tek kayıt içeriyor. Metin prefix'i aynı olan
11 çift adayı var; bu sayı insan tarafından onaylanmış karşıtlık sayısı değildir.

İsimlerde aynı kök + aynı prefix çift adayı yok. Diğer özellikleri eşit tutup
yalnız olumlu/olumsuz karşıtlığı kurabilen fiil adayları dört çift: `geldim /
gelmedim`, `geldik / gelmedik`, `gördüm / görmedim`, `gördük / görmedik`.
Son iki çiftin iki üyesi de tek tokenlı. Aynı önceki tokenlar doğrulanırsa bu
çiftlerin entropy'si matematiksel olarak hedef biçimini ayırt etmez; Experiment 002’de
tekrarlanan altı prefix grubunda ilk-token entropy eşitliği ayrıca gözlendi.

Bu bulgu Hilal'in mevcut pilotunun veri, hizalama ve NLL hattı için değerini
değiştirmez. 40 kayıt İP2'de ölçüm tanısıdır; kontrollü ana veri yerine sunulmaz.
İP3'te ortak bağlam ve önceden tanımlı karşıtlık kurallarının uygulanmasının
gerekçesi artık yalnız öneri değil, mevcut verinin belgelenmiş kapsamıdır.

## Kontrollü ana veri tasarımı

1. Örnekler kök ailesi, bağlam şablonu ve önceden tanımlanmış karşılaştırma
   grubuyla ilişkilendirilecek. Bu alanlar v1 şemasına eklenmedi;
   ayrı v2 aday zarfında ve grup manifestinde uygulandı.
2. İsim ve fiiller ayrı incelenecek. Aynı kökün karşılaştırılabilir çekimleri ve
   mümkün olduğunca dengeli bağlamlar seçilecek; aynı metin ancak bütün biçimler
   için dilbilgisel/anlamsal olarak uygunsa kullanılacak.
3. Farklı şablon gerektiren çekimlerde bağlam farkı açıkça kaydedilecek; yalnız ek
   sayısı farklı diye örnekler eşdeğer sayılmayacak.
4. Ek sayısı, sözcük uzunluğu ve token sayısı ayrı kaydedilecek. Güvenilir ve
   uygun bir sıklık kaynağı bulunamazsa sözcük sıklığının kontrol edilmediği
   sınırlılık olarak yazılacak.
5. Başlangıç veri bütçesi 200–300 onaylı örnek olarak değerlendirilecek. Kesin sayı,
   kök çeşitliliği ve grup dengesi 40 örneklik entropy pilotundan sonra belirlenecek.
6. Her yeni kaydın seçili analizi, ek yüzeyleri ve bağlamı gerçek insan incelemesi
   gerektirecek; alternatif analizler ve mevcut onaylar korunacak.

### Karşılaştırma grubu ve planlanan veri alanları

Bu alanlar **İP3 tasarımına girdidir**; mevcut v1 şemasına eklenmiş değildir.

| Kavram | Üyelik kuralı / kullanım |
| --- | --- |
| Kök ailesi | Aynı sözcüksel kökten gelen kayıtlar tek ailede izlenir; POS ayrıca tutulur. Ortak yazılışlı farklı kökler insan incelemesiyle ayrılır. |
| Bağlam şablonu | Hedef öncesindeki metnin sürümlü şablon kimliği; aynı karşılaştırmada gerçekleşmiş prefix metni ve token kimlikleri eşleşir. |
| Karşılaştırma grubu | Kök ailesi + POS + bağlam şablonu + sabit tutulan çekim özellikleri. Her karşıtlığın değişen özellikleri açıkça kaydedilir. |
| Çift / karşıtlık kimliği | Hangi iki biçimin, hangi yönde ve hangi çekim farkı için karşılaştırıldığı. Yalnız ek sayısı farklı diye çift kurulmaz. |
| Uzunluk | NFC hedefin baştaki ölçüm boşluğu hariç Unicode kod noktası sayısı; `token_count` aynı ölçüm politikasından alınır. |
| İnsan incelemesi | Yüzey biçimi, seçili analiz, ek sınırları ve bağlamın iki biçime uygunluğu incelenir; onay yalnız gerçek incelemeyle kaydedilir. |

Açıklayıcı **tasarım örnekleri**; bunlar nihai onaylı ana veri değildir.
Gerçekleşmiş aday bağlamları [v2 planda](../data/design/controlled_main_plan.v1.json) kayıtlıdır:

| POS | Ortak prefix adayı | Biçimler | Önceden tanımlanan karşıtlık |
| --- | --- | --- | --- |
| VERB | `Dün akşam eve ` | `geldi`, `geldim`, `gelmedi`, `gelmedim` | Aynı kişi/zamanda olumlu → olumsuz: `geldi/gelmedi`, `geldim/gelmedim`. Kişi biçimleri ayrı tabakalardır. |
| NOUN | `Otobüsten inince ` | `eve`, `evlere`, `evime`, `evlerime` | Durum eki sabitken tekil → çoğul ve iyelik yok → 1. tekil iyelik; iki değişim ayrı karşıtlık türleridir. |

V2 adaylarda gerçek `affix_count` seçili Zeyrek analizi ve açık segmentlerden
çıkarıldı. İnsan onayı veya model ölçümü kaydı oluşturulmadı. Olumsuzluk,
çoğulluk ve iyelik anlamsal/dilbilgisel bilgiyi de değiştirir. Dolayısıyla bu
karşılaştırmalar "yalnız ek sayısının nedensel etkisi" değildir. Belirli eklerin
kimliğiyle ek sayısının bu veride ne kadar ayrıştırılamadığı raporlanacak.

Uygulanan aday bütçesi: **15 isim + 15 fiil kök ailesi × 4 biçim × 2
uygun bağlam = 240 kayıt adayı**. Bu, 240 bağımsız gözlem veya bir güç analizi
sonucu değildir. İnsan incelemesi ve pilot sonrasında sayı değişebilir; nihai
kök/POS/ek/karşıtlık dengesi İP3'te dondurulur. Bütün biçimlere uygun ortak bağlam
bulunamayan grupta prefix zorlanmaz; grup revize edilir veya dışlama kaydedilir.

Sıfır ekli kontrol bu sürümde alınmaz. Şu anki 1–3 açık ek kapsamı korunur;
fiilde sıfır kişi işareti açık ek sayılmaz. Güvenilir sözcük sıklığı kaynağı
seçilmediği için sıklık kontrol edilmiş sayılmaz; bu açık bir sınırlılıktır.

### İP3 teknik uygulama durumu

[V2 aday veri](controlled_main_dataset.md) 240 kayıt, 30 kök ailesi, 60 grup
ve 180 karşıtlık içerir. Şema/grup/morfoloji/tokenizer kontrolleri başarılı;
120 hedef tek, 120 hedef iki tokenlıdır. 180 çiftin 36’sı
tek→tek olduğundan ortak prefix altında entropy bu çiftleri hedefe göre
ayıramaz. Diğer çiftlerde de token yolu/uzunluk ve bağlamla birlikte yorum
gerekir; veri sayısının artması bu sınırı kaldırmaz.

V0.6 teknik önerisi, hedef biçime duyarlı **word NLL** farkını ana ölçüt;
token başına NLL, ortalama entropy ve target rank'i tamamlayıcı ölçüt yapar.
Entropy araştırmanın kapsamındadır; ilk/sonraki konumları ve token yolları
ayrıca gösterilir. Önceki entropy önceliği pilotun ortak-prefix tanılarıyla
yeniden değerlendirildi. Bu, ana sonuçlar görülmeden hazırlanmış öneridir;
iki ekip üyesinin protokol kabulü hâlâ bekleniyor.
**240/240 insan onayı var**. Ceren'in 228 onayı korundu. Hilal Ay ortak
inceleme sonrasında 12 kaydı onayladı. Bekleyen kayıt ve ret yok.
Veri dondurulmadı ve ana deney yapılmadı.
İnceleme CSV’si ve içe aktarma aracı yalnız açık insan kararlarını kaydeder.

## Analiz, dışlama ve karar kaydı

1. **Kapsama tablosu:** POS, ek sayısı, kök ailesi, karşıtlık, bağlam ve tek/çok
   token durumuna göre aday/onaylı/başarılı örnek sayıları yazılacak. Pilot
   betimseldir; ana veri yerine istatistiksel sonuç üretmeyecek.
2. **Birincil karşılaştırma:** Aynı kök/gerçekleşmiş prefix ve sabit özelliklerde
   önceden tanımlanmış çiftin yüksek ekli eksi düşük ekli metrik farkı alınacak.
   Karşıtlık türleri ve POS ayrı raporlanacak. Birden fazla bağlamdaki farklar
   önce kök × karşıtlık içinde ortalanacak; kökler sonra eşit ağırlıkla özetlenecek.
   V0.6 önerisinde word NLL farkı ana; entropy, token başına NLL ve rank
   tamamlayıcı çıktılardır. Aynı-prefix tek-token entropy'si hedef etkisi sayılmaz.
3. **Belirsizlik:** Ana veri için kök ailesi bütün kayıtlarıyla yeniden örneklenecek;
   bağlam ve biçimler tek tek bağımsız çekilmeyecek. Önerilen ayar 5.000 tekrar,
   sabit seed `20261213`, yüzde 2,5–97,5 percentile aralığıdır. Her tabloda kök
   sayısı belirtilecek; 15 köklük POS tasarımı sınırlı bir örneklemdir. Tek köklü
   karşıtlıkta popülasyon aralığı üretilmez; yalnız betimsel fark gösterilir.
   Analiz kodu uygulandı ve sentetik verilerle test edildi; gerçek ana deneyde
   henüz çalıştırılmadı. Ayarlar ekip incelemesine sunulan ön tasarımdır.
4. **Token ve uzunluk:** Ham çift farklarıyla birlikte her iki hedefin token ve
   karakter sayıları raporlanacak. Token sayısı aynı olan çiftler ile tek/çok
   token tabakaları ayrı duyarlılık özetleridir. Token sayısı eşitlemesi bütün
   veri ilişkisinin yerine sunulmaz; olası ara mekanizmayı da kaldırabilir.
   Yeterli bağımsız kök ve değişken çeşitliliği yoksa çok değişkenli regresyon
   yapılmaz. Ek bir regresyon kararı veri dondurmadan önce yazılır; sonradan
   eklenenler keşifsel etiketlenir.
5. **Dışlama:** Kapsam dışı yapı, yanlış/uygunsuz bağlam, incelenmemiş analiz ve
   yinelenmiş kayıt veri dondurma öncesinde gerekçeyle ayrılır. Ölçüm aşamasında
   hizalama hatası, bağlam penceresini aşma, sonlu olmayan metrik ve hesaplama
   hatası ayrı tutulur. Bir üyesi eksik çift birincil çift analizine alınmaz.
   İlgili metrik/karşıtlık/token tabakasında planlanan bir çifti eksik, hatalı
   veya tanımsız olan aile o özette eksik sayılır; yalnız kalan bağlamla sessizce
   doldurulmaz. Tekil sonuç ve eksik çift/aile kimlikleri korunur. Sessiz imputasyon
   ve yalnız elverişli sonuçları seçme yapılmaz.
6. **Yorum:** Tüm çift farkları ve belirsiz sonuçlar raporlanır; başarı koşulu
   belirli bir yön, p değeri veya anlamlılık değildir. Gözlemsel/kurulmuş
   karşılaştırmadan nedensellik çıkarılmaz. Veri sonradan rastgele seçilmiş bir
   Türkçe örneklemi gibi tanıtılmaz; sıklık, bağlam ve ek kimliği sınırları yazılır.

## Tekrar üretim ve sürüm kapısı

Model snapshot'ı, tokenizer revizyonu ve baştaki boşluk politikası sabit kalır.
Entropy ve target rank alanları `model_result.v3` ile sürümlendi; Experiment
002 yeni sürümü kullanıyor. Eski v2 kayıtlarına entropy eklenmedi. Tokenizer yapılandırma kimliği tek başına
hesaplama ortamını tanımlamaz: deney kaydında ayrıca GPU, PyTorch derlemesi,
CUDA/cuDNN, SDPA koşulu ve hassasiyet ayarları tutulacak. Profil değişirse gerekçe
ve yeni kimlik kaydedilecek; farklı profiller sessizce aynı deneyde karıştırılmaz.

13 Aralık RTX 4070 [GPU tekrarında](gpu_baseline_repeat.md) ilk dört eski referans tolerans
dışındadır. Tolerans veya arşiv değerleri değiştirilmedi. Tam tekrar üretimi
tamamlanmış sayılmaz; tanı çıktısının RTX 3060 ortamıyla karşılaştırılması ve
gerekiyorsa önceden sürümlü bir hesaplama profili kararı açık iştir.

Ek 40 kayıtlık tanıda iki ayrı süreçte bütün yerel sonuçlar eşleşti; arşiv
toleransına uyan kayıt 0/40, en büyük word NLL farkı 0,0171191692 nat oldu.
Bu tanı, başarısız eski referans kapısını geçilmiş saymaz. Gelecek deneylerde
hangi donanım/profilin referans alınacağı ekip incelemesinde açıkça kararlaştırılacak;
burada yeni kabul eşiği veya yeni referans tablosu uygulanmadı.

### Tamamlanan entropy pilotunun kanıtı

Hilal’in [Experiment 002 raporu](../experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md)
40/40 başarılı v3 kayıt içeriyor. RTX 3060 çalıştırmasında dört eski referans
geçti; 40 kaydın NLL alanları Experiment 001 ile birebir eşleşti. Bu, RTX 4070
donanımlar arası sapmasını çözmez. [Bilimsel pilot raporu](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md)
ve 11 grafik hazır. Genel ortalama entropy yaklaşık 4,4535 nat; ek sayısıyla
Spearman ilişkisi yaklaşık 0,3897’dir. Bu keşifsel ilişki kontrollü etki veya
bağımsız gözlemlerden çıkarımsal anlamlılık olarak yorumlanmaz. 31 tek tokenlı
hedefte ortalama entropy ilk-token değeridir; ana tasarım bunu hesaba katmalıdır.

## Karar ve inceleme kaydı

| Sürüm | Değişiklik | Durum |
| --- | --- | --- |
| v0.1 | Soru, metrik tanımları ve genel kontroller | İlk taslak |
| v0.2 | Yakın çalışma konumu; entropy tanıları; çift/grup kuralları; 240 kayıt adayı; kök düzeyinde analiz ve dışlama önerisi; güncel ders bilgisi | Teknik inceleme adayı; ortak kabul yok |
| v0.3 | 40 kayıtta iki süreçle sayısal fark tanısı ve mevcut pilotun çift/token kapsamı eklendi; metrik/analiz önerileri korunuyor | Teknik inceleme adayı; insan kabulü kaydedilmedi |
| v0.4 | Hilal’in v3 entropy/rank hattı, Experiment 002 ve keşifsel analiz kanıtı işlendi; ana veri tasarımı öneri olarak korundu | Ekip incelemesi bekleniyor |
| v0.5 | Ayrı v2 şema, 240 kontrollü aday, 60 grup/180 karşıtlık ve insan inceleme araçları uygulandı; metrik/tasarım kabulü bekleniyor | İlk boş inceleme şablonu |
| v0.6 | Word NLL ana ölçüt önerisi; tamamlayıcı entropy/rank; eksik aile kuralı ve kök bootstrap kodu; referansı geçen RTX 3060 önerisi | Ortak kabul bekleniyor. Eski 120+120 atamasının yerini örnek başına tek insan incelemesi aldı |

Kısa inceleme formu ve karar başlıkları [protokol inceleme kaydındadır](protocol_review.md).

Bu taslaktaki sayı ve yöntemler ana deney sonuçlarından seçilmedi; ana deney
henüz yapılmadı. İki ekip üyesinin incelemesi, entropy pilotunun tanıları ve
nihai veri dondurma kararı ayrı tarihli kayıtlarla izlenecek. Gerçekleşmemiş
insan incelemesine isim veya onay tarihi yazılmayacak.

## Dondurulmadan önce tamamlanacak kararlar

- [x] Yerel test ve baseline tekrar üretim durumunu kontrol et; GPU farkını açık kaydet.
- [ ] GPU sayısal farkını çöz ve 40 örneklik tekrar üretimini doğrula.
- [x] 10 kaynaklık ilk matrisi, seçili yöntem okumalarını ve yakın Türkçe karşılaştırmasını kaydet.
- [x] Kullanılan iddialar için Arnett/Bergen §5–6 ve Başar/Bisazza §4–6 yöntem okumalarını tamamla; kapsamını kaynak matrisine kaydet.
- [ ] Ana entropy özetinin pilot hedefleriyle uyumunu ve tek/çok token analiz
  ayrımını ekipçe kararlaştır.
- [ ] Karşılaştırma grubu üyelik kuralları ve birkaç örnek şablonu incele.
- [ ] İstatistiksel yöntemi, belirsizlik aralığını ve yeniden örnekleme/uygulama
  ayarlarını ana deneyden önce kesinleştir.
- [x] Kullanıcının tarih baskısı ve zorunlu makale şablonu olmadığı bilgisini kaydet;
  konu onayı kanıtının paylaşılmadığını belirt.
- [ ] İki ekip üyesinin inceleme kararlarını ve protokol sürümünü kaydet.
