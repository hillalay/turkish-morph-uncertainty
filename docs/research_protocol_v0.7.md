# Araştırma protokolü v0.7 — Türkçe çekim biçimlerinde şaşırtıcılık ve belirsizlik

**20 Aralık 2026 · Taslak · Ceren’in nihai incelemesi bekleniyor**

[İnceleme formu](protocol_review.md) · [Karar kaydı](protocol_decisions_v0.7.md) ·
[İş planı](project_plan.md) · [Tarihsel v0.6](research_protocol.md)

İki veri kümesinde de insan incelemesi tamamlandı. İkisi de dondurulmayı bekleyen
adaylardır. Hilal Ay araştırma çerçevesini ve ölçüt sırasını onayladı.
İstatistiksel yöntem ve yürütme kuralları için nihai protokol kabulü bekleniyor. Kontrollü kümelerde henüz model ölçümü yoktur.

## 1. Araştırma sorusu ve hedeflenen karşılaştırmalar

**Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?**

Bu çalışmada çekimsel karmaşıklığın sınırlı göstergesi açık çekim eki sayısıdır.
Modelin gerçekleşen hedef token dizisine verdiği olasılığı ve olası sonraki
tokenlara dağıttığı olasılıkları birlikte inceliyoruz. Tahmini doğru veya
yanlış diye ikili sınıflara ayırmıyoruz.

| Alt soru | Araştırma sorusu | Değerlendirme |
| --- | --- | --- |
| RQ1 · Hedefin şaşırtıcılığı | Model, daha fazla açık çekim eki taşıyan Türkçe sözcük biçimlerine daha düşük olasılık veriyor mu? | Sözcük NLL farkının yönü ve büyüklüğü. Yön önceden varsayılmaz. |
| RQ2 · Tahmin dağılımı | Hedefin morfolojik yapısı değiştiğinde modelin sonraki tokenlara verdiği olasılıkların dağılımı nasıl değişiyor? | İlk ve sonraki konumların entropileri dağılımın belirsizliğini özetler. Eşit entropi farklı dağılımlarda da görülebilir. |
| RQ3 · Uzunluk ve tokenizasyon | Karakter uzunluğu, token sayısı ve tokenlara bölünme biçimi dikkate alındığında gözlenen ilişkiler sürüyor mu? | Yüzey ve gövde uzunlukları, token geçişleri, iç sınırlar ve ayrı eşleştirilmiş tasarım incelenir. |
| RQ4 · Morfolojik çeşitlilik | Gözlenen ilişkiler isimlerle fiiller arasında ve farklı çekim karşıtlıklarında nasıl değişiyor? | Sözcük türü ve önceden tanımlanmış karşıtlık bazında ayrı tahminler karşılaştırılır. |

| Tasarım | Sabit tutulanlar | Tahmin edilmek istenen nicelik |
| --- | --- | --- |
| Çekirdek, ana analiz | Aynı sözlüksel kök, tür, gerçekleşmiş ön bağlam ve karşıtlık dışındaki çekim özellikleri | Belirli bir çekim değişikliğinde, iki bağlam üzerinden ortalanmış kök içi metrik farklarının aileler arasındaki eşit ağırlıklı ortalaması |
| Ek küme, tamamlayıcı analiz | Aynı tür, bağlam, yüzey uzunluğu, token sayısı ve belirlenen çekim çerçevesi | İki farklı kök arasındaki 2→3 ek karşılaştırmasında, iki bağlam üzerinden ortalanmış farkların eşleştirilmiş çiftler arasındaki eşit ağırlıklı ortalaması |

Çekirdekte biçim uzayabilir ve token sayısı değişebilir. Ek kümede eşleştirme
bu iki farkı sıfırlar ancak sözlüksel kimliği değiştirir. İki tasarım ayrı
soruları yanıtlar. Yalnız karşılaştırılabilir iki çekim türü için özetler
yan yana gösterilebilir. Kümelerden ortak katsayı, birleşik aralık veya
380 bağımsız gözlem çıkarılmaz. Ortalamaları birbirinden çıkarmak uzunluğun
payını belirlemez. Aynı yönde sonuçlar görülmesi de nedensel doğrulama sağlamaz.

## 2. Önceki bulgular ve yöntem gerekçesi

[On kaynaklık literatür kaydı](literature_review.md) ve sayfa izleri korunur.
İlk sekiz yayının künyesi ve özeti kontrol edildi. Oflazer/Kuruöz ve
Malinin/Gales için önceki PDF incelemeleri, Mielke ve diğerleri, Cotterell ve
diğerleri, Rust ve diğerleri, Başar/Bisazza ile Arnett/Bergen için seçili
bölüm okumaları var. 19 Aralık ek okumaları Başar/Bisazza §4–6 ve
Arnett/Bergen §5–6 ile sınırlılıklar bölümlerini kapsıyor. Bu kapsam sistematik
tarama veya on tam metnin tüm deneylerini doğrulama iddiası taşımaz.

Açık ek sayısı morfolojik yapının sınırlı bir göstergesidir. Paradigma
düzensizliği, token frekansının Rényi entropisi ve burada ölçülen koşullu
entropi ayrı niceliklerdir. Yakın Türkçe çalışmadaki kabul edilebilirlik
karşılaştırmalarından uzunlukların ayrı kaydı için yararlanıyoruz. Bu çalışma
bir dilbilgisellik testi yapmaz ve öncelik iddiası taşımaz.

### Pilot kanıtı

[Experiment 001](../experiments/experiment_001_nafie_morphology/experiment_report.md)
v2 NLL sonuçlarını,
[Experiment 002](../experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md)
aynı 40 örneğin v3 entropi ve sıra ölçümlerini içerir. İki deneyde de 40/40
başarı ve RTX 3060 Laptop üzerinde 4/4 tarihsel kontrol geçişi var. Token
sayıları, sıralı token log olasılıkları ve iki NLL alanı 40/40 birebir eşleşti.
Eski v2 kayıtlara yeni ölçüm eklenmedi.

- [Bilimsel pilot raporunda](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md)
  sözcük NLL ortalaması 8,2147 nat, token başına NLL 6,9703 nat/token,
  ortalama entropi 4,4535 nat ve hedef sırası ortalaması 962,825
  (medyan 54,25). Ek sayısıyla Spearman katsayıları aynı sırayla
  0,0445, −0,2144, 0,3897 ve −0,1497. Alt gruplarda yön değişebiliyor.
  Bunlar 10 aileli pilotun keşifsel özetleridir.
- 20 isim ve 20 fiilin 1/2/3 ek dağılımı sırasıyla 15/4/1 ve 2/11/7.
  [Tasarım denetiminde](validation/pilot_design_audit_2026-12-13.json)
  aynı kök ve ön bağlamda isim çifti bulunmadı. Fiillerde dört olumluluk
  karşılaştırması adayı vardı. Tekrarlanan altı ön bağlam grubunun tamamında
  ilk entropi eşitti. 31 tek tokenlı biçimde ortalama bu ilk değere eşitti.
  Dokuz iki tokenlı biçimde ikinci eksi ilk entropi iki yönde de değişti.
- Pilot ölçüm hattını sınar. Üç çekirdek girdisi pilotla aynı ön bağlamı ve
  hedefi paylaşır (`main-v01-c01-f2`, `main-v01-c01-f4`, `main-v04-c01-f2`).
  Çekirdek tamamen bağımsız bir doğrulama örneklemi sayılamaz. Pilot verisi
  ana tahminlere eklenmez.

## 3. Aday kümeler ve karşıtlıklar

Tek sözcüklü isim ve basit fiil çekimleri kullanılır. Seçilen Zeyrek 0.1.3
çözümlemesinin açık çekim segmentleri sayılır. Sıfır yüzeyli A3sg sayılmaz.
Sıfır ekli kontrol, türetim, ek-fiil, klitik ve çok sözcüklü hedef kapsam
dışıdır. Alternatif çözümlemeler ve insanın seçtiği okuma saklanır.

### Çekirdek

[controlled_v2_dukkan_koy_revision](controlled_main_dataset.md) içinde
15 isim ve 15 fiil ailesinin her birinde dört biçim ve iki bağlam bulunur.
**240 kayıt, 60 grup ve 180 yönlü karşıtlık** vardır. Her türde 1/2/3 ek
düzeylerinin kayıt sayısı 30/60/30'dur. [Grup manifesti](../data/main/controlled_v2_dukkan_koy_revision/groups.json)
her karşıtlığın üyelerini ve yönünü belirler.

| Tür | Karşıtlık | Biçimler | Açık ek değişimi | Bağlamlı karşıtlık |
| --- | --- | --- | --- | ---: |
| İsim | İyeliksiz tekil → çoğul | f1 → f2 | 1 → 2 | 30 |
| İsim | İyelikli tekil → çoğul | f3 → f4 | 2 → 3 | 30 |
| İsim | Tekilde iyeliksiz → 1. tekil iyelik | f1 → f3 | 1 → 2 | 30 |
| İsim | Çoğulda iyeliksiz → 1. tekil iyelik | f2 → f4 | 2 → 3 | 30 |
| Fiil | 3. tekil olumlu → olumsuz | f1 → f3 | 1 → 2 | 30 |
| Fiil | 1. tekil olumlu → olumsuz | f2 → f4 | 2 → 3 | 30 |

Bu altı karşıtlık ortak araştırma sorusunun önceden tanımlanmış morfolojik
alt gruplarıdır. Her biri için ayrı bir sözcük NLL farkı tahmin edilir.
İsim ve fiil sonuçları ayrı sunulur. Farklı karşıtlıklar tek bir birincil
tahminde birleştirilmez. Küme içinde ek bir betimsel özet verilirse hangi
alt grupların hangi ağırlıklarla katkıda bulunduğu açıklanır. Bu özetten
ortak bir nedensel etki çıkarılamaz.

İsimlerde yönelme, fiillerde geçmiş zaman sabittir. Kişi değişimi ayrı bir
ana karşıtlık oluşturmaz. Aynı biçim birden fazla karşıtlığa girebilir.
İsimlerde iki ön bağlam aileler arasında da tekrarlanır. Çıkarımlar seçilen
bağlamlara koşulludur. Aile düzeyindeki yeniden örnekleme farklı şablonların
evrenine ilişkin belirsizliği ölçmez.

### Ek küme

[controlled_length_matched_supplement_v1](length_matched_supplement.md)
içinde **140 kayıt, 70 farklı kök, 35 ayrık kök çifti ve 70 bağlamlı
karşılaştırma** vardır. [Çift manifestinde](../data/supplementary/controlled_length_matched_supplement_v1/matched_pairs.json)
her `matched_pair_id` iki bağlamı birleştirir. Her iki tarafın gerçek
`lemma_family_id`, lemma, hedef ve örnek kimlikleri korunur.

| Tür | Çift | Bağlamlı karşılaştırma | 2 → 3 açık ek |
| --- | ---: | ---: | --- |
| İsim | 18 | 36 | Noun+A3pl+Dat → Noun+A3pl+P1sg+Dat |
| Fiil | 17 | 34 | Verb+Past+A1sg → Verb+Neg+Past+A1sg |

Ek kümede isim ve fiil çiftlerinin sözcük NLL tahminleri ayrı raporlanır.
1→2 ek çifti yoktur. Her iki hedef her iki bağlamda eksiksiz bulunmalıdır.
Aynı kökün iki çiftte kullanılması veya yanlış bağlam üyeliği tasarım
hatasıdır ve analizi durdurur.

### İnsan incelemesi

[Çekirdekte](validation/controlled_human_review_2026-12-20.json) Ceren'in
228 kararı korundu. Hilal Ay sekiz dükkân ve dört köy kaydını onayladı.
[Ek kümede](../data/review_batches/controlled_length_matched_supplement_v1/decision.json)
Hilal Ay bütün 35 çifti iki bağlamıyla onayladı. Her örnekte bir gerçek
insan kararı yeterlidir. 240/240 ve 140/140 onay var, ret ve bekleyen
örnek yok. Eski 120+120 iş bölümü tarihsel kayıttır. İkinci toplu inceleme
istenmez. Gelecekte içerik değişirse yalnız etkilenen kararların geçerliliği
yeniden ele alınır.

## 4. Uzunluk, tokenizasyon ve kalan karıştırıcılar

Model girdisi aynen `prefix + target` olur. İnsan incelemesindeki cümle devamı
girdiye eklenmez. Aynı karşılaştırmada ön bağlam metni ve modele verilen
önceki token kimlikleri eşit olmalıdır. `leading_space_in_target_v1`
politikasında ön bağlamın sonundaki tek ASCII boşluğu hedefle birlikte
puanlanır. Karakter uzunluğu yalnız NFC hedefin Unicode kod noktası sayısıdır.
Baştaki ölçüm boşluğu bu sayıya girmez. Token sayısı tam girdide ölçülen
aralığa hizalanan hedef tokenlarının sayısıdır. Morfem sayısı ayrı tutulur.

İç sınırlar, son token hariç her hedef tokenının bitişinden dilsel hedefin
başlangıcı çıkarılarak bulunur. İki konum dizisinin eşitliği kontrol edilir.
İki tek tokenlı hedefte karşılaştırılacak iç sınır yoktur. Yalnız bir tarafta
sınır varsa eşleşme yoktur. Token sınırının morfem sınırı olduğu varsayılmaz.

| Tasarım özelliği | [Çekirdek](../results/analysis/cohort_design_v1/controlled/paired_summary.json) | [Ek küme](../results/analysis/cohort_design_v1/supplementary/paired_summary.json) |
| --- | ---: | ---: |
| Tek / iki tokenlı hedef | 120 / 120 | 0 / 140 |
| Karakter uzunluğu eşit | 10/180 | 70/70 |
| Token sayısı eşit | 88/180 | 70/70 |
| Her iki sayı eşit | 0/180 | 70/70 |
| Daha çok ekli hedef daha uzun | 170/180 | 0/70 |
| Aynı iç sınır / farklı / ikisinde de yok | 22 / 122 / 36 | 14 / 56 / 0 |

Çekirdekte karakter farkı 0, +2, +3, +4 için sayılar 10, 120, 36, 14'tür.
Eşit uzunluktaki on karşıtlık beş isim ailesinin tekil iyelik karşılaştırmasıdır.
Hepsinde token sayısı artar. 88 eşit tokenlı karşıtlık 24 aileden gelir.
Token geçişleri 1→1 için 36, 1→2 için 92, 2→2 için 52'dir. Uzunluğu ve
token sayısını aynı anda sabitleyen bir çekirdek tahmini üretilemez.

Her hedef için yüzey karakter ve token sayıları, göreli iç sınırlar,
gövde uzunluğu, açık ek sayısı ve seçili morfolojik yol birlikte raporlanır.
Örnek kimliğiyle eşleştirilen `analyses.jsonl` içinde `selected_analysis_index`
ile seçilen çözümlemenin `stem` alanı ve sıralı morfemleri kullanılır.
Gövde uzunlukları çekirdekte isimlerde 2–6, fiillerde 2–5, ek kümede
isimlerde 3–10, fiillerde 2–7 karakterdir. Gövde farkı dışlama nedeni
olarak kullanılmaz. Onaylı çiftlerin tamamı korunur.

**Gövde uzunluğu sistematik olarak değişir.** [Ek küme kayıtlarında](../data/supplementary/controlled_length_matched_supplement_v1/dataset.jsonl)
seçilen Zeyrek çözümlemesinin yüzey gövdesi (`design.stem_char_length`)
esas alınır. Sözlükteki mastar yazımının uzunluğu kullanılmaz. İki bağlamda
da aynı farkı doğrulayıp her çifti bir kez sayınca 18/18 isim ve 17/17 fiil
çiftinde üç ekli biçimin gövdesi **iki karakter daha kısadır** (Δ = −2).
Örneğin dokuzar karakterli *listelere* ve *notlarıma* için gövdeler *liste*
ve *not*tur. Fark sabit olduğundan bu tasarımda ek artışını gövde kısalmasından
istatistiksel olarak ayıracak çeşitlilik yoktur.

Her iki kümede bağımsız lemma veya yüzey sıklığı kaynağı yoktur.
Token kimliği sıklık ölçüsü olarak kullanılmaz. Tam yüzey ve token eşleşmesi
sözlüksel kimlik, anlam, sıklık, gövde uzunluğu, ek kimliği, token yolu
ve bağlama uygunluk farklarını gidermez. Çekirdekte de olumsuzluk, iyelik
ve çoğulluk dilbilgisel bilgiyi ve anlamı değiştirebilir.

## 5. Ölçüt hiyerarşisi ve konum tanıları

**Hilal Ay’ın onayladığı ölçüt sırası.** Ön bağlamı ve önceki gerçek hedef tokenlarını
koşul alan dağılımı `p_j`, gerçekleşen tokenı `t_j`, hedef token sayısını
`K` ile gösterelim. Teacher forcing altında tam girdinin j konumu için
`logits[0, j-1, :]` kullanılır. Logaritma doğaldır. Puan seçilen token
yoluna aittir. Alternatif bölümlemelerin olasılıkları toplanmaz.

| Rol | Ölçüt | Tanım ve yorum |
| --- | --- | --- |
| Birincil | Sözcük NLL, `word_nll` | `−Σⱼ ln pⱼ(tⱼ)` nat. Pozitif fark, daha çok ekli hedef yoluna daha düşük olasılık verildiğini gösterir. |
| Tamamlayıcı | Token başına NLL | `word_nll / K` nat/token. Toplamın uzunluğa duyarlılığını bağlama yerleştirir. |
| Tamamlayıcı | Öngörü entropisi | `Hⱼ = −Σᵥ pⱼ(v) ln pⱼ(v)` nat. Tam sözlükte her konumun değeri, hedef boyunca ortalama, ilk değer ve ilk konum sonrası ortalama saklanır veya diziden türetilir. |
| Tamamlayıcı | Hedef sırası | `1 +` hedefinkinden kesin olarak büyük ham logit sayısı. Eşitlikte sıra ortaktır. Token sıralarının ortalaması, dağılım ve medyanla yorumlanır. Büyük sıra daha düşük tercih gösterir. |

NLL gerçekleşen hedefe duyarlıdır. Entropi aynı anda bütün olası sonraki
tokenlara verilen olasılıkların yayılımını özetler. Model başka bir tokena
çok yüksek olasılık verirse entropi düşükken seçilen hedefin NLL'si yüksek
olabilir. Entropiden doğruluk, dilbilgisellik, kalibrasyon veya epistemik
belirsizlik sonucu çıkarılmaz. Pilotun entropi odağı korunur. Hedefe özgü
karşılaştırma sorusu, ana deneyde sözcük NLL önceliğinin gerekçesidir.

- Aynı önceki token dizisi ve sabit model ilk konumda aynı dağılımı verir.
  İlk token seçimi NLL ve sırayı değiştirebilir. İlk entropi farkının
  beklenen değeri sıfırdır. Sayısal sapmalar sıfıra zorlanmaz.
  `shared_prefix_entropy` içinde karşılaştırılabilen ve eksik sayılar,
  sıfırdan farklı farklar ve en büyük mutlak sapma incelenir. Sapmada
  hizalama, ön bağlam kimlikleri ve hesaplama ortamı kontrol edilir.
- Tek tokenlı hedefte ortalama entropi ilk değerdir. Sonraki konum özeti
  tanımsızdır (`null`). Tek→tek karşıtlıkta hedefe özgü entropi çıkarımı
  yapılmaz. 1→2 karşılaştırmasında ortalamaların farklı sayıda konumu
  içerdiği belirtilir.
- Ek kümede her hedefte K = 2. Token başına NLL ve farkı sözcük NLL ve
  farkının tam yarısıdır. Bunlar bağımsız doğrulama sağlamaz. İkinci
  dağılım ilk gerçek hedef tokenına koşullanır. İlk entropiler eşitse
  `ΔH_ortalama = ΔH_ikinci / 2`. İlk token kimliği de aynıysa ikinci
  dağılım da ortaktır. İlk ve sonraki değerler ayrı gösterilir.

## 6. Önerilen analiz ve eksik ölçüm kuralları

[Analiz uygulaması](cohort_analysis.md) ve [246 testin kaydı](validation/cohort_analysis_2026-12-20.json)
teknik hazırlığı belgeler. Aşağıdaki tercihler resmî değerlendirme bekliyor.

1. **Kapsam.** Her kümede tür, aile veya çift, karşıtlık, bağlam, ek sayısı
   ve token sayısına göre planlanan, onaylanan, denenen ve geçerli sayıları
   raporla. Tasarımda her yönlü bağlam karşıtlığını bir kez say.
   Metrik satırları paydayı çoğaltmaz.
2. **Fark.** Her metrik için bağlam içinde `d = M(çok ekli) − M(az ekli)`.
   Birim özeti `u = (d₁ + d₂) / 2`. Tam birimlerin her biri eşit ağırlık
   alır. Raporlanan ortalama `Σu / n` olur. Birim farklarını, medyanı,
   dağılımı, n ve dışlamaları da göster. Çekirdeğin altı karşıtlığını ve ek
   kümenin iki karşıtlığını ayrı raporla. Birincil çekirdek özetleri tüm
   uygun aileleri kapsayan `all` tabakasındadır. En büyük farkı seçme.
3. **Tamlık.** Çekirdekte her tür × karşıtlık × metrik × token tabakasında
   iki bağlamın planlı farkları gereken aileyi birlikte oluşturur. Ek kümede
   iki bağlamdaki dört ölçüm tam çifti oluşturur. İlgili farklardan biri
   hatalı, denenmemiş veya tanımsızsa birimin tamamını o özetten çıkar.
   Diğer geçerli karşıtlıkları ve metrikleri koru. Tek bağlamla tamamlama
   veya değer atama yapma. Eksik birimlerin seçici kaybı tahmini değiştirebilir.
4. **Hata kaydı.** Eksik tasarım üyesi, yinelenen kimlik, onay, hash veya
   şema uyuşmazlığı doğrulamayı durdurur. Geçerli sonuç arşivinde hizalama,
   bağlam penceresi ve hesaplama hatalarını, denenmeyen kimlikleri ve
   yapısal olarak tanımsız ölçütleri ayır. Sonlu olmayan değerleri kabul
   etme. Kısmi arşiv özetini eksikleriyle etiketle. Tam deney sayma.
5. **Yeniden örnekleme.** Her özet için n tam birimden yerine koyarak n
   birim çek, ortalamayı hesapla. [Çekirdek kodu](../scripts/analyze_controlled_pairs.py)
   tam kök ailesini, [ek küme kodu](../scripts/analyze_supplementary_pairs.py)
   tam eşleştirilmiş kök çiftini örnekler. Birim ortalaması iki bağlamı her
   çekimde birlikte taşır. Tekil kayıtlar veya bağlamlar ayrı çekilmez.
   **5.000 tekrar, başlangıç tohumu 20261213, %95 yüzdelik aralık** önerilir.
   Sıralı ortalamaların %2,5 ve %97,5 noktalarında doğrusal enterpolasyon
   uygulanır. Çekirdek kodu tohum, tür, karşıtlık, metrik ve tabakadan sabit
   alt tohum türetir. Ek küme sıralı çift kimliklerinde her özeti aynı
   başlangıç tohumuyla başlatır.
6. **Yorum.** Çekirdekte tek karşıtlık için en çok 15 aile, ek kümede
   isimlerde 18 ve fiillerde 17 çift bulunur. Birim yoksa tahmin, ikiden
   azsa aralık yoktur. Küçük n ve ortak şablonlar aralıkları kararsız
   kılabilir. Tekrar sayısı bağımsız birim sayısını artırmaz. Aralıklar
   seçilen birimlerin değişkenliğini betimler. Rastgele bir Türkçe
   örneklemi, başka model veya yeni bağlamlar için güvence vermez.

**Duyarlılık.** Çekirdekte aynı token sayısı, tek→tek, çok→çok ve karma
geçişler ayrı gösterilir. Bu tabakalar örtüşebilir. Mevcut 90 aile ×
karşıtlık birleşiminde token geçişi iki bağlamda da aynıdır. Token sayısı
eklenmenin bir sonucu da olabilir. Tabakalama incelenen soruyu değiştirir.
Karakter farklarını betimsel tut. Ek kümede iç sınırı iki bağlamda da
eşleşen yedi fiil çiftini (V03, V04, V08, V12, V14, V15, V17) birim
tablosunda işaretle. Bu özelliğe göre dışlama yapma. İsimlerde karşılık
gelen alt grup boştur. Sınır eşleşmesine özel ayrı bir bootstrap mevcut
kodun çıktısı değildir.

Otomatik anlamlılık testi, aralığın sıfırı dışlamasına dayalı karar,
nedensellik iddiası veya birincil regresyon planlanmıyor. Olumlu, olumsuz
ve belirsiz bulgular birlikte raporlanır. Ayar değişiklikleri ve sonuçlar
görüldükten sonra eklenen analizler gerekçeleriyle keşifsel olarak ayrılır.

## 7. Tek referans ortamı ve koşu öncesi zorunlu kontrol

Hilal'in seçtiği tek tercih **NVIDIA GeForce RTX 3060 Laptop GPU** ve
Experiment 002 ile uyumlu ortamdır. Bu tercih protokolün bütünüyle birlikte
ortak incelemeye sunulur. İkinci GPU, CPU yedeği veya farklı cihazlardan
aynı deneyde sonuç birleştirme planlanmıyor.

| Alan | Korunacak profil |
| --- | --- |
| Model ve tokenizer | `nafie-ai/nafie-473M`, ikisi için de `20477766abe4ca9e5ef3ef8891164a346887bba8` |
| Ortam | Windows 11 (10.0.26200), Python 3.13.5, PyTorch 2.14.1+cu126, CUDA çalışma zamanı 12.6 |
| Paketler | Transformers 5.22.1, tokenizers 0.23.3, huggingface_hub 2.4.0, safetensors 0.8.0 |
| Sayısal profil | `single_cuda_fp16_logsoftmax_fp32_v1`, tek dizi, batch 1, CUDA FP16 ileri geçiş ve logitler, FP32 log-softmax |
| Ölçüm | `model_result.v3`, `nafie_teacher_forced_uncertainty_v1`, 65.536 öğenin tamamı, ilk hedef için de nedensel kaydırma −1 |
| Girdi | Hızlı tokenizer, özel token ekleme, dolgu ve kırpma kapalı. En çok 1.024 konum. Sıcaklık dönüşümü, top-k/top-p veya örnekleme yok. |

20 Aralık'taki **çıkarımsız** kontrolde yukarıdaki cihaz ve yazılım sürümleri,
6.441.926.656 bayt GPU belleği ve CUDA kullanılabilirliği
[Experiment 002 ortam kaydıyla](../experiments/experiment_002_nafie_morphology_uncertainty/metadata.json)
uyumluydu. [Yükleyicinin](../src/turkish_llm_morphology/models/nafie.py)
yedi yerel dosya için beklediği SHA-256 değerleri doğrulandı. Mevcut sürücü
621.47 ve cuDNN sürüm kodu 91002. Arşivde aynı ayrıntıda sürücü, cuDNN ve
seçilen attention kernel kaydı bulunmadığından bu alanlar için tarihsel
eşitlik iddiası yok. Koşuda sürücü, CUDA/cuDNN, SDPA ve hassasiyet ayarlarını
kaydet. Çalıştırıcının otomatik kaydetmediği alanları ortam kaydına ekle.
Uyumsuzlukta profili sessizce değiştirmeden dur ve farkı belgele.

**Her gerçek koşuda, ilk adaydan önce** aynı yüklenmiş model, tokenizer ve
v3 ayarlarıyla [dört özgün pilot girdisini](../scripts/run_morphology_baseline.py)
yeniden ölç. Bunlar tarihsel kontrol değerleridir.

| Kimlik | Hedef | Token | Word NLL | Token başına NLL |
| --- | --- | ---: | ---: | ---: |
| morph-v1-001 | geldim | 1 | 5.2880983353 | 5.2880983353 |
| morph-v1-002 | geldik | 1 | 9.1152467728 | 9.1152467728 |
| morph-v1-003 | gelmedim | 2 | 7.9363057613 | 3.9681528807 |
| morph-v1-004 | gelmedik | 2 | 11.6550559998 | 5.8275279999 |

`historical_four_strict` gereğince kimlik, hedef ve token sayısı tam eşleşir,
sonuç başarılı ve geçerli olmalıdır. Her iki NLL alanı ayrı ayrı
`math.isclose(abs_tol=1e-4, rel_tol=1e-5)` ile sınanır. Dört kontrolün
dördü geçmezse hiçbir aday ölçülmez. Başarısızlığı sakla, nedeni araştır,
yeni denemeyi ayrı dizinde başlat. Önceki başarı veya ortam eşleşmesi bu
kontrolün yerini tutmaz. Toleranslar ve tarihsel değerler korunur.

[RTX 4070 Laptop tanıları](gpu_baseline_repeat.md) 13 ve 19 Aralık'ta 0/4
geçiş ve iki denemede de 36 denenmemiş kayıt gösterdi. Ayrı
[iki süreçli tanıda](../experiments/baseline_drift_2026_12_13_rtx4070/comparison.json)
yerel sonuçlar 40/40 tam eşleşti, arşiv toleransındaki sayı 0/40 ve en büyük
mutlak sözcük NLL farkı 0,0171191692 nattı.
[Kernel denemeleri](../experiments/baseline_numerics_2026_12_13_rtx4070/diagnostic.json)
kök nedeni belirlemedi. Cihazlar arası sayısal sapma açık kalır. Tek profil
önerisi kabul edilirse 4070'de yeniden üretim ayrı bir tanı işi olarak sürer.
Bu cihaz ana ölçüm için kullanılamaz.

## 8. Kabulden ölçüme geçiş

1. Hilal Ay ve Ceren aynı nihai metni değerlendirir. Karar, belge sürümü,
   UTF-8 LF üzerinden SHA-256 ve saat dilimli gerçek karar zamanı ilişkilendirilir.
   Metin değişirse eski hash yeni belgeye taşınmaz. Yöntem değişiklikleri
   gerekçeleriyle sürümlenir. Veri onayları korunur.
2. [Mevcut çekirdek ayarları](../configs/controlled_experiment.v1.json)
   tarihsel v0.6 taslağına bağlıdır. Kabulden sonra ayrı yürütme ayarlarında
   geçerli belge yolu, sürüm, hash, iki açık kabul, ölçüt ve tek profil
   bağlanır. Bu metnin varlığı çalıştırma izni vermez.
3. Her veri sürümünü kendi üretim, morfoloji, tokenizasyon, karşıtlık,
   insan kararı ve hash kontrollerinden geçir. Her biri için ayrı dondurma
   kararı ve sabit girdi manifesti gerekir. Çekirdek yedi dosyalıdır.
   Ek kümenin sekiz girdisine `sha256.json` da dahildir. Ek küme için
   bu sözleşmeyi kullanan, aynı referans kontrolünü uygulayan bir deney
   çalıştırıcısı henüz yoktur. [Mevcut çalıştırıcı](controlled_experiment.md)
   yalnız çekirdek içindir.
4. İlgili koşu için hazırlık denetimi başarılı olduktan sonra ortamı ve
   token kimliklerini doğrula, dört kontrolü uygula. Yeni dizinde kaynak
   sürümü, girdi ve çıktı hash'leri, ayarlar, kontroller, v3 kayıtları
   ve hatalar saklanır. JSONL ile CSV eşitliği, kayıt bağları, kapsama,
   sonlu NLL ve entropi sınırları, sıralar ve hizalamalar doğrulanır.
5. [Ayrı analiz yollarını](cohort_analysis.md) yalnız doğrulanmış arşivlerle
   çalıştır. Sonuç tabloları, belirsizlikler, başarısızlıklar ve sınırlılıklar
   birlikte yayıma hazırlanır. Öncelik tekrar üretilebilir proje raporudur.
   Zorunlu makale şablonu veya bildirilmiş tarih baskısı yoktur.
   Dersin konu onayı için kanıt paylaşılmamıştır.

## Sürüm izi

v0.6, pilot bulgularını ve çekirdek tasarımın ilk önerisini korur. v0.7
gerçekleşen iki ayrı adayın kapsamını, iki tahmin hedefini, gövde uzunluğu
farkını, analiz birimlerini ve tek referans koşulunu ilk kez birlikte
tanımlar. [Karar kaydı](protocol_decisions_v0.7.md) teknik hazırlık ile
insan kararlarını ayrı izler. Bu sürümün durumu **taslak** olarak kalır.
