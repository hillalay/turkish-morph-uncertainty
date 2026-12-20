# Türkçede Çekim Eki Sayısı ile Dil Modeli Tahmin Belirsizliği Arasındaki İlişki

**Proje raporu taslağı — final teslimi değildir.** `paper/` yolu ilerideki makale
sürümünü de barındırabilir. Kullanıcının 13 Aralık açıklamasına göre tarih baskısı
ve zorunlu makale şablonu yoktur; önce araştırma raporu tamamlanır.
Yazarlar: Hilal Ay ve Ceren (`cerentolunay`; tam yazar künyesi tamamlanacak).

## Özet

Bu çalışma, Türkçede açık çekim eki sayısı ile sabit bir dil modelinin hedef
şaşırtıcılığı ve sonraki-token belirsizliği arasındaki ilişkiyi inceler.
Nafie-473M'nin sabit revizyonu, insan tarafından onaylanmış 10 lemma ailesinden
40 isim/fiil örneğinde değerlendirilmiştir. Hedef tokenlarının NLL, predictive
entropy ve rank değerleri sürümlü bir ölçüm hattıyla kaydedilmiştir. Pilotun
tamamı başarıyla ölçülmüş; NLL alanları önceki deneyle 40/40 birebir eşleşmiştir.
Ortalama predictive entropy 4,4535 nat, ek sayısıyla keşifsel Spearman ilişkisi
0,3897'dir. Ancak 31 tek tokenlı hedefte ortalama entropy yalnız ilk dağılımı
ölçer; aynı tokenlaşmış prefix bu dağılımı sabitler. POS, tokenizasyon ve bağlam
dağılımları kontrollü bir ek etkisi çıkarımına izin vermemektedir. Pilot,
ölçüm hattının çalıştığını ve ana veride gerekli karşılaştırma kontrollerini
göstermektedir. Kontrollü ana deney henüz yapılmamıştır; bu özet pilot raporuna
aittir ve finalde ana deney sonuçlarıyla güncellenecektir.

## 1. Giriş

Türkçede aynı kök, farklı çekim ekleriyle birçok yüzey biçiminde kullanılabilir.
Morfolojik çözümleme, bu biçimlerin kökünü, çekim özelliklerini ve eklerini
tanımlar; aynı yüzey biçiminin birden fazla çözümlemesi bulunabilir. Bu nedenle
bağlamdan bağımsız tek bir çözümlemeyi doğru saymak yerine alternatifleri ve
seçili analizin insan incelemesini birlikte kaydetmek gerekir
([Oflazer ve Kuruöz, 1994](https://aclanthology.org/A94-1024/)).

Bu proje, Türkçe isim ve fiillerde açık çekim eki sayısının bir dil modelinin
tahmin davranışıyla ilişkisini araştırır. Hedefin negatif log olabilirliği
(NLL), gerçekleşen hedef tokenlarının şaşırtıcılığını ölçer. Predictive entropy
ise aynı konumlarda modelin bütün sonraki-token dağılımını özetler. Biri diğerinin
yerine kullanılmaz; düşük entropy tek başına doğru tahmin veya dilbilgisel
başarı anlamına gelmez.

Araştırma sorusu şudur: **Aynı kök ve uygun bağlam içindeki çekim
karşılaştırmalarında ek sayısı ile hedef NLL'si ve ortalama predictive entropy
nasıl ilişkilidir; token ve karakter sayısı dikkate alındığında yorum nasıl
değişir?** Çalışma, ek sayısını bütün morfolojik karmaşıklığın ölçüsü veya
belirsizliğin nedeni olarak tanımlamaz. Amaç, yönü önceden belirlenmemiş ilişkiyi
incelenmiş veri, açık ölçüm kuralları ve tekrar üretilebilir çıktılarla göstermektir.

Planlanan katkı, tek bir sabit model üzerinde NLL ve entropy'yi birlikte
raporlayan ölçüm hattı ile kök/bağlam içi karşılaştırmalardır. Entropy hattı ve
40 örneklik pilot tamamlandı; kontrollü ana veri ve ana deney henüz tamamlanmadı.
Pilot kanıtı aşağıda ayrı sunulur; yayın özgünlüğü iddiası kurulmaz.

## 2. İlgili çalışmalar

Morfolojik karmaşıklık ve dil modelleme aynı düzeyde ölçülen tek bir kavram
değildir. Cotterell ve diğerlerinin paradigma düzenliliği ölçümü ile bu projenin
hedef-token entropy'si farklı niceliklerdir
([2019](https://aclanthology.org/Q19-1021/)). Mielke ve diğerlerinin diller arası
çalışması ise içerik ve eşlenik gözlemlerin karşılaştırmadaki önemini gösterir;
sonuçları tek başına Türkçede ek sayısına aktarılmaz
([2019](https://aclanthology.org/P19-1491/)).

Tokenizasyon da ayrıca ele alınmalıdır. Rust ve diğerleri kelime başına subword
sayısı ile parçalanan kelime oranını ayırır
([2021](https://aclanthology.org/2021.acl-long.243/)). Arnett ve Bergen, tipoloji
ve model performansı ilişkisinde tokenizer ve eğitim verisi ölçümünü birlikte
inceler ([2025](https://aclanthology.org/2025.coling-main.441/)). Bu proje tokenizer
eğitmeyecek veya değiştirmeyecek; mevcut tokenizer'ın ürettiği hedef yolunu
ve token sayısını kaydedecektir.

Doğrudan yakın çalışma olan Başar ve Bisazza, Türkçe minimal çiftlerde morfem,
subword ve uzunluk gibi etkenlerin model değerlendirmesini nasıl etkileyebildiğini
inceler ([2026](https://aclanthology.org/2026.sigturk-1.9/)). Buradaki hedefimiz
kabul edilebilirlik doğruluğu yerine onaylı çekim biçimlerinde hedef NLL'si ve
sonraki-token dağılım entropy'sidir. Bu fark, alanın ilk çalışması olma iddiası
değildir. [Kaynak matrisi](../docs/literature_review.md) okunan bölümleri ve
tamamlanması gereken incelemeleri ayrı gösterir.

Tek modelin dağılım entropy'si epistemik belirsizlik ayrıştırması olarak
yorumlanmayacaktır; farklı belirsizlik türlerini ayıran çalışmalar bu sınırı
gerekçelendirmek için kullanılır
([Malinin ve Gales, 2018](https://proceedings.neurips.cc/paper/2018/hash/3ea2db50e62ceefceaf70a9d9a56a6f4-Abstract.html)).

## 3. Veri ve yöntem

### 3.1. Veri ve insan incelemesi

Hilal Ay'ın hazırladığı 40 örneklik pilot: 10 lemma, 20 isim, 20 fiil, 79
alternatif analiz ve 40 insan onayı. Ana veri sürümünün kapsamı, grup üyelikleri,
inceleme yöntemi ve dışlamaları ana deneyden önce bu bölüme eklenecek.

Kontrollü ana veri için 15 isim ve 15 fiil kökünden 240 aday üretildi. Her
kökte dört biçim, her biçimde iki ortak bağlam vardır. İsimlerde dative sabit
tutularak çoğulluk/iyelik; fiillerde geçmiş zaman ve tekil sayı sabit tutularak
aynı kişide olumlu/olumsuz karşıtlıkları kurulur. POS başına bir/iki/üç ekli
hücreler 30/60/30 kayıttır. 60 grup ve 180 yönlü karşıtlık bulunur.

Gerçek Zeyrek analizleri ve sabit tokenizer hizalaması 240/240 adayda doğrulandı;
120 hedef tek, 120 hedef iki tokenlıdır. Örnek başına bir insan incelemesi
yeterli kabul edildi. Ceren'in 228 onayı korundu. Dükkân ve köy gruplarında
değişen 12 kayıt ortak değerlendirmeyi bekliyor. Bu sayılar veri hazırlığına aittir. Seçili analiz,
bağlam uygunluğu ve grup karşılaştırılabilirliği incelemesinden sonra adaylar
düzeltilebilir/dışlanabilir. Üç aday eski pilotla tam prefix/hedef eşleşir;
bağımsız held-out küme iddiası kurulmaz. [Veri belgesi](../docs/controlled_main_dataset.md)
ve içerik/grup hash'lerine bağlı inceleme manifesti ayrıntıları verir.

### 3.2. Morfoloji ve ek sayımı

Zeyrek 0.1.3 adapter'ı her hedefin alternatif çözümlemelerini korur. Sayım,
bağlama göre insan tarafından seçilen analizde kökten sonraki yüzeyi boş
olmayan çekim segmentlerine uygulanır. Sıfır yüzeyli morfemler sayılmaz;
türetim segmentleri ayrı tutulur. Lemma ile ses değişimine uğramış gövde aynı
alan değildir: örneğin `gidiyorum` için lemma `git`, gövde `gid` olarak izlenir.
V1 kapsamı türetim, ek-fiil, klitik ve çok sözcüklü hedefleri dışlar; en az bir
açık çekim eki gerektirir. Ayrıntılar ve gerçek Zeyrek örnekleri
[morfoloji belgesindedir](../docs/morphology_pilot.md).

### 3.3. Model, hizalama ve ölçümler

Model `nafie-ai/nafie-473M`, sabit revizyon
`20477766abe4ca9e5ef3ef8891164a346887bba8` ile değerlendirilir. Mevcut
`leading_space_in_target_v1` politikası hedefin başındaki boşluğu ölçülen
diziye dahil eder. Tek, padsiz dizide CUDA FP16 forward ve FP32 log-softmax
kullanılır. Hedef tokenı `j`, teacher forcing altında `logits[j-1]` ile ölçülür.

Toplam NLL hedef tokenlarının negatif log olasılıklarının toplamı, token
başına NLL bunun token sayısına bölümüdür. Uygulanan entropy, her hedef konumunda
tam sözlük dağılımından `-sum(p * log(p))` ve bu değerlerin ortalamasıdır;
v3 sonuç sözleşmesi token dizilerini, ortalamayı ve target rank’i saklar. Aynı önceki tokenlar için ilk hedef dağılımı hedefin
yazılışından bağımsızdır; tek tokenlı hedeflerde entropy bu kontrolü aşan bir
morfoloji etkisi gibi sunulmayacaktır.

### 3.4. Kontrollü karşılaştırma ve analiz

[Protokol v0.6](../docs/research_protocol.md) kök/bağlam içi önceden tanımlı
çiftleri, POS ve karşıtlık türlerini ayrı raporlamayı önerir. Bağlam farkları
önce kök içinde ortalanacak; kökler eşit ağırlıkla özetlenecektir. Ana veri
için önerilen belirsizlik hesabı kök ailesi düzeyinde 5.000 yeniden örnekleme,
seed `20261213` ve %95 percentile aralığıdır. Analiz kodu sentetik verilerle
test edildi; gerçek ana ölçüm henüz yoktur. V0.6 teknik önerisinde word NLL
ana ölçüt, entropy/token başına NLL/rank tamamlayıcıdır. Ortak-prefix entropy
sınırı bu ayrımı gerektirir; araştırmanın entropy kapsamı korunur.
Protokolün ekip incelemesi ve veri dondurma kararı bekleniyor.

Token ve karakter sayıları çiftlerle birlikte verilecek; tek/çok tokenlı ve
aynı token sayılı çiftler ayrıca özetlenecektir. Sıklık kontrol edilmiş değildir.
Eksik bir üyesi olan çift birincil analize alınmayacak, eksik ve hatalı kayıtların
sayıları saklanacaktır. Bir metrik/karşıtlık/token tabakasında planlı çifti eksik
olan aile, kalan bağlamlarla doldurulmadan o özette eksik sayılır. Bu kararlar
yeni ana deney sonuçlarına bakılarak seçilmedi.

## 4. Deneyler ve bulgular

### 4.1. Ön çalışma: Hilal'in kayıtlı NLL pilotu

40/40 başarılı baseline ölçümü; ortalama toplam NLL 8.214675 nat. Kaynak:
[Experiment 001 raporu](../experiments/experiment_001_nafie_morphology/experiment_report.md).
Bu arşiv pilotu ana deneyin veya yeni bir GPU tekrarının yerine sunulmayacak.

13 Aralık RTX 4070 tekrarında ilk dört NLL hesabı başarılı olmuş, fakat eski
referans toleransı aşılmıştır; 36 örnek denenmemiştir. Bu sonuç tam tekrar
üretimi olarak sayılmaz. Ayrı kernel tanısının bulguları ve açık kalan neden
incelemesi [GPU raporundadır](../docs/gpu_baseline_repeat.md).

Ayrı bir sayısal tanıda 40 kaydın iki bağımsız Python sürecindeki sonuç yükleri
tam eşleşmiştir; eski arşiv toleransındaki eşleşme 0/40'tır. En büyük mutlak
word NLL farkı 0,0171191692 nat olarak kaydedilmiştir. Bu çalışma başarısız
eski referans kabulünü değiştirmez veya farkın kök nedenini kanıtlamaz.

Mevcut pilotun [tasarım denetimi](../docs/validation/pilot_design_audit_2026-12-13.json)
31 tek tokenlı ve 9 iki tokenlı hedef göstermiştir. İsimlerde aynı kök/aynı
prefix çift adayı yoktur; dört tek özellikli fiil olumsuzluk adayı belirlenmiştir.
Bunlar yeni insan onayı değildir. Bu kapsam, pilotun ölçüm hattını sınamak
için kullanılıp kontrollü ana deney yerine sunulmamasını gerekçelendirir.

### 4.2. Entropy pilotu

Hilal Ay’ın [Experiment 002](../experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md)
çalışmasında 40 girdinin tamamı başarıyla ölçüldü. RTX 3060’da dört eski referans
geçti; 40 kaydın NLL alanları Experiment 001 ile birebir eşleşti. Ortalama
predictive entropy yaklaşık **4,4535 nat**, medyan 4,4696 nat’tır. Ek sayısı ve
ortalama entropy arasındaki keşifsel Spearman korelasyonu genel örnekte 0,3897,
isimlerde 0,5510, fiillerde 0,0516’dır.

Bu ayrım ek sayısının bağımsız etkisi olarak yorumlanamaz: isim/fiil ve ek
sayısı hücreleri dengesizdir; kök ve bağlam tekrarları vardır. 31 tek tokenlı
hedefte ortalama entropy ilk-token entropy’sine eşittir. Tekrarlanan altı prefix
grubunda ilk-token değerleri eşleşir. Dokuz iki tokenlı hedefte sonraki-token
entropy ortalaması yaklaşık 4,3902, ilk-token ortalaması 4,7053 nat’tır. Bunlar
bağımsız gözlem varsayımıyla anlamlılık testi veya nedensellik kanıtı değildir.

[Bilimsel pilot raporu ve 11 grafik](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md)
ölçüm tanılarını ayrıntılandırır. Bu kayıt RTX 4070 sayısal sapmasını çözmez.
Ana veri tasarımı, aynı-prefix entropy sınırı nedeniyle kontrollü NLL
karşılaştırmalarını ve tek/çok token ayrımını korumalıdır.

### 4.3. Ana deney

V2 veriyi ve incelemeleri sabit içerik manifestine bağlayan ayrı deney
çalıştırıcısı hazırlandı. Çalıştırıcı, ana veri öncesinde eski dört referansı
korunan toleransla sınar; kesinti/hata günlüğü ve v3/CSV doğrulaması içerir.
Akış sentetik model testleriyle doğrulandı; gerçek hazırlık kontrolü veri ve
protokol kararlarının beklediğini gösterdi. Bu hazırlık ana deney sonucu değildir.

İP4 tamamlandığında dondurulmuş veri, ölçüm kapsama oranı, hata dağılımları,
etki büyüklükleri ve uygun belirsizlik aralıkları eklenecek.

## 5. Tartışma ve sınırlılıklar

Pilot, NLL ile entropy'nin farklı araştırma sorularına yanıt verdiğini somut
olarak gösterir: aynı prefix altında tek tokenlı iki hedefin olasılığı ve rank'i
değişebilirken dağılım entropy'si değişmez. Bu nedenle entropy'yi her koşulda
hedef biçimin morfolojik karmaşıklığına duyarlı bir puan olarak kullanmak uygun
değildir. Çok tokenlı hedeflerde sonraki dağılımlar önceki gerçek hedef
tokenlarına koşullandığından, ortalama entropy karşılaştırması token yolunu
da içerir. Ana protokolde bu tanılarla metrik önceliği birlikte incelenmelidir.

Kırk örnek ve on lemma ailesi bağımsız kırk karşılaştırma oluşturmaz. İsim/fiil
toplamları dengeli olsa da POS × ek sayısı hücreleri dengesizdir. Sözcük sıklığı
kontrol edilmemiştir; tek model ve tokenizer kullanılmıştır. Ek sayısı bütün
morfolojik karmaşıklığı temsil etmez. RTX 3060'daki arşiv eşleşmesi RTX 4070'deki
sayısal sapmayı ortadan kaldırmaz; farklı hesaplama profilleri aynı deneyin
eşdeğer tekrarı olarak birleştirilmez. Bulgular gözlemsel ve keşifseldir.

## 6. Sonuç

Pilot aşamasında veri incelemesi, hedef hizalaması, NLL/entropy/rank ölçümü ve
çevrimdışı analiz birlikte çalışır durumdadır. İlk-token entropy'nin ortak
bağlamda hedefi ayıramaması ana araştırma tasarımının belirleyici sınırıdır.
Sıradaki çalışma kök/bağlam grupları tanımlanmış, gerçek insan incelemesinden
geçmiş ana veriyle karşılaştırmaları yürütmektir. Ana deney tamamlandığında
araştırma sorusuna nihai yanıt ve belirsizlik aralıkları bu bölüme eklenecektir.

## Kaynakça ve tekrar üretim eki

Kaynakların yayın bilgileri, nihai ortam sürümleri, veri/model kimlikleri,
kurulum/deney/analiz komutları ve şekil/tablo üretimi eklenecek.

## Katkı kaydı

Ortak planlama öncesi repodaki morfoloji, veri, model entegrasyonu, testler ve
ilk deney çalışmalarının tamamı Hilal Ay'a aittir. Sonraki katkılar ilgili
commit ve iş paketlerinden doğrulanarak makalenin katkı açıklamasına işlenecek.
