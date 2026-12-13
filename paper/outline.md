# Türkçede Çekim Eki Sayısı ile Dil Modeli Tahmin Belirsizliği Arasındaki İlişki

**Proje raporu taslağı — final teslimi değildir.** `paper/` yolu ilerideki makale
sürümünü de barındırabilir. Kullanıcının 13 Aralık açıklamasına göre tarih baskısı
ve zorunlu makale şablonu yoktur; önce araştırma raporu tamamlanır.
Yazarlar: Hilal Ay ve Ceren (`cerentolunay`; tam yazar künyesi tamamlanacak).

## Özet

Araştırma sorusu, veri kapsamı, NLL/entropy ayrımı, ana deneyin gerçek bulguları
ve sınırlılıklar tek paragrafta yazılacak. Ana deney henüz yapılmadığından bulgu
ve istatistiksel anlamlılık iddiası burada üretilmeyecek.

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
raporlayan ölçüm hattı ile kök/bağlam içi karşılaştırmalardır. Ana veri ve entropy
deneyi henüz tamamlanmadığından bu bölüm bir katkı hedefini anlatır; elde
edilmiş yeni bir bulgu veya yayın özgünlüğü iddiası içermez.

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

### 3.2. Morfoloji ve ek sayımı

Zeyrek adapter'ı, seçili bağlamsal analiz ve açık çekim segmentleriyle sayım;
sıfır morfem, kök ses olayı ve kapsam dışı yapılar açıklanacak.

### 3.3. Model, hizalama ve ölçümler

Model `nafie-ai/nafie-473M`, sabit revizyon
`20477766abe4ca9e5ef3ef8891164a346887bba8` ile değerlendirilir. Mevcut
`leading_space_in_target_v1` politikası hedefin başındaki boşluğu ölçülen
diziye dahil eder. Tek, padsiz dizide CUDA FP16 forward ve FP32 log-softmax
kullanılır. Hedef tokenı `j`, teacher forcing altında `logits[j-1]` ile ölçülür.

Toplam NLL hedef tokenlarının negatif log olasılıklarının toplamı, token
başına NLL bunun token sayısına bölümüdür. Planlanan entropy, her hedef konumunda
tam sözlük dağılımından `-sum(p * log(p))` ve bu değerlerin ortalamasıdır;
uygulaması İP2 kapsamındadır. Aynı önceki tokenlar için ilk hedef dağılımı hedefin
yazılışından bağımsızdır; tek tokenlı hedeflerde entropy bu kontrolü aşan bir
morfoloji etkisi gibi sunulmayacaktır.

### 3.4. Kontrollü karşılaştırma ve analiz

[Protokol v0.3](../docs/research_protocol.md) kök/bağlam içi önceden tanımlı
çiftleri, POS ve karşıtlık türlerini ayrı raporlamayı önerir. Bağlam farkları
önce kök içinde ortalanacak; kökler eşit ağırlıkla özetlenecektir. Ana veri
için önerilen belirsizlik hesabı kök ailesi düzeyinde 5.000 yeniden örnekleme,
seed `20261213` ve %95 percentile aralığıdır. Bu yöntem henüz uygulanmadı;
protokolün ekip incelemesi ve ana veri dondurma kararı bekleniyor.

Token ve karakter sayıları çiftlerle birlikte verilecek; tek/çok tokenlı ve
aynı token sayılı çiftler ayrıca özetlenecektir. Sıklık kontrol edilmiş değildir.
Eksik bir üyesi olan çift birincil analize alınmayacak, eksik ve hatalı kayıtların
sayıları saklanacaktır. Bu kararlar yeni ana deney sonuçlarına bakılarak seçilmedi.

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

İP2 tamamlandığında gerçek sonuçlar ve metrik tanıları eklenecek.

### 4.3. Ana deney

İP4 tamamlandığında dondurulmuş veri, ölçüm kapsama oranı, hata dağılımları,
etki büyüklükleri ve uygun belirsizlik aralıkları eklenecek.

## 5. Tartışma ve sınırlılıklar

NLL/entropy ayrımı; tek/çok token farkı; bağlam, kök ve sıklık etkileri;
tek-model kapsamı, seçici hizalama başarısı ve ek sayısının temsil sınırı.
Gözlemsel ilişkiden nedensellik çıkarılmayacak.

## 6. Sonuç

Gerçek ana bulgu, araştırma sorusuna yanıt ve uygulanabilir gelecek işler.
Bu bölüm ana deneyden sonra tamamlanacak.

## Kaynakça ve tekrar üretim eki

Kaynakların yayın bilgileri, nihai ortam sürümleri, veri/model kimlikleri,
kurulum/deney/analiz komutları ve şekil/tablo üretimi eklenecek.

## Katkı kaydı

Ortak planlama öncesi repodaki morfoloji, veri, model entegrasyonu, testler ve
ilk deney çalışmalarının tamamı Hilal Ay'a aittir. Sonraki katkılar ilgili
commit ve iş paketlerinden doğrulanarak makalenin katkı açıklamasına işlenecek.
