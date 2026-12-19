# Nafie morfoloji pilotu — bilimsel değerlendirme

Experiment 002'de onaylı 40 örneğin tamamı ölçüldü. Pilot, sabit Nafie revizyonunda NLL, predictive entropy ve target rank'ın birlikte ve izlenebilir biçimde üretilebildiğini gösteriyor. Araştırma tasarımı açısından en önemli sonuç, ortak tokenlaşmış bağlamda ilk-token entropy'nin hedef biçimleri ayıramaması. Alt gruplarda değişen korelasyonlar, ana veri setinde POS, ek sayısı, token sayısı, lemma ve bağlamın birlikte planlanması için bir gerekçe sağlıyor.

## Deney ve doğrulama

Nafie-473M ve tokenizer, `20477766abe4ca9e5ef3ef8891164a346887bba8` revizyonunda sabitlendi. Experiment 002, Windows 11 üzerinde RTX 3060 Laptop GPU, CUDA 12.6, Python 3.13.5 ve PyTorch 2.14.1+cu126 ile çalıştırıldı. V3 ölçüm profili FP16 forward, FP32 log-softmax, causal `i-1` konumu ve 65.536 tokenlık çıktı sözlüğü kullanıyor. Baştaki ayırıcı boşluk hedef ölçüm aralığına dahil. [Experiment 002 metadata](../../../experiments/experiment_002_nafie_morphology_uncertainty/metadata.json) · [Ölçüm sözleşmesi](../../../docs/data_contract.md#model-sonucu-v3)

İki deneyin kayıtlı girdi ve sonuç hash'leri, örnek kimlikleri, şema ve config kimlikleri ile CSV/JSONL eşitliği yeniden doğrulandı. Experiment 002'nin kapsamı 40 başarılı, 0 hizalama hatası, 0 hesaplama hatası ve 0 denenmemiş örnek. Experiment 001 ile `token_count`, sıralı `token_logprobs`, `word_nll` ve `token_normalized_nll` 40 örneğin tamamında tam eşleşti. Analiz tablosu, istatistikler, korelasyonlar, prefix ve lemma grupları arşivden bellekte tekrar hesaplanarak kayıtlarla karşılaştırıldı. Üç EDA girdisinin ve 27 kayıtlı EDA çıktısının SHA-256 özeti eşleşti. [Experiment 001](../../../experiments/experiment_001_nafie_morphology/experiment_report.md) · [Örnek bazında doğrulama](validation.json) · [EDA metadata](analysis_metadata.json)

## Metrikler ve gözlenen dağılımlar

- **Sözcük NLL**, teacher forcing altında gerçekleşen hedef tokenların negatif log-olasılıklarının toplamı. Hedef token yolu uzadıkça toplama daha fazla terim giriyor. Pilot ortalaması 8,2147 nat, medyanı 9,0304 nat.
- **Token-normalize NLL**, aynı toplamın hedef token sayısına bölümü. Ölçülen token başına ortalama sürprizi özetliyor. Pilot ortalaması 6,9703 nat/token, medyanı 6,0279 nat/token.
- **Predictive entropy**, hedef konumundan önce modelin tüm çıktı sözlüğüne dağıttığı olasılığın belirsizliği. Gerçekleşen tokenın olasılığına ek olarak alternatiflerin dağılımını da kullanıyor. Örnek başına ortalama entropy'nin pilot ortalaması 4,4535 nat, medyanı 4,4696 nat. Düşük entropy, modelin yüksek güvenle başka bir tokenı tercih etmesiyle bir arada görülebilir.
- **Target rank**, gerçekleşen tokenın ham logit sırası. Birinci sıra en üst tercihi, eşit logits değerleri ortak sırayı gösteriyor. Sözcük başına ortalama rank değerlerinin pilot ortalaması 962,825, medyanı 54,25. Ham sıraların sağa çarpıklığı nedeniyle medyan ve dağılım ortalamayla birlikte okunmalı. Sıra, alternatifler arasındaki olasılık farklarının büyüklüğünü taşımaz. [Betimsel istatistikler](descriptive_statistics.json) · [Rank dağılımı](figures/target_rank_distribution.svg)

Tablodaki değerler gözlem başına hesaplanan metriklerin grup ortalamasıdır.

| Grup | n | Sözcük NLL, nat | Token-normalize NLL, nat/token | Ortalama predictive entropy, nat | Ortalama target rank |
| --- | ---: | ---: | ---: | ---: | ---: |
| Genel | 40 | 8,2147 | 6,9703 | 4,4535 | 962,83 |
| İsim | 20 | 9,6546 | 8,6761 | 4,1088 | 1509,30 |
| Fiil | 20 | 6,7747 | 5,2645 | 4,7982 | 416,35 |
| Tek token | 31 | 7,3882 | 7,3882 | 4,4262 | 1213,32 |
| İki token | 9 | 11,0614 | 5,5307 | 4,5478 | 100,00 |

Bu örneklerde fiillerde ortalama entropy daha yüksekken gerçekleşen hedeflerin NLL'si ve ortalama sırası daha düşük. İki tokenlı örneklerin toplam NLL'si daha yüksek, token başına NLL'si daha düşük. Bu karşılaştırmalar, dağılım belirsizliği, gerçekleşen hedefin olasılığı ve hedefin sırasının farklı soruları yanıtladığını gösteriyor. [Betimsel istatistikler](descriptive_statistics.json)

### Ek sayısı ve metrikler

Her hücre Pearson / Spearman katsayısını gösteriyor. Bunlar gözlem düzeyinde hesaplanan keşifsel özetlerdir. Aynı lemma ve bağlamdaki kayıtlar bağımlı kümeler olarak değerlendirilmelidir.

| Grup | n | Sözcük NLL | Token-normalize NLL | Ortalama entropy | Ortalama rank |
| --- | ---: | ---: | ---: | ---: | ---: |
| Genel | 40 | 0,1231 / 0,0445 | −0,2417 / −0,2144 | 0,3447 / 0,3897 | −0,1717 / −0,1497 |
| İsim | 20 | 0,2215 / 0,0378 | −0,1598 / −0,1920 | 0,4306 / 0,5510 | −0,0675 / −0,1025 |
| Fiil | 20 | 0,7088 / 0,7022 | 0,3734 / 0,4825 | 0,0991 / 0,0516 | 0,0600 / 0,4876 |
| Tek token | 31 | −0,2041 / −0,2362 | −0,2041 / −0,2362 | 0,3580 / 0,4120 | −0,0719 / −0,1374 |
| İki token | 9 | 0,1939 / 0,1494 | 0,1939 / 0,1494 | 0,5577 / 0,3601 | −0,5942 / 0,0398 |

Sözcük NLL token kayıplarını toplar. Token-normalize NLL ise toplamı örneğin token sayısına böler. Bu pilotta ek sayısı ile token sayısının Pearson/Spearman katsayıları 0,5549 / 0,5220. Dolayısıyla gözlemden gözleme değişen payda, örneklerin NLL sıralamasını ve ek sayısıyla hesaplanan katsayıyı değiştirebilir. Sabit token sayısında normalizasyon tüm değerleri aynı pozitif katsayıyla ölçekler. Tek ve iki token gruplarında iki NLL ölçüsünün aynı korelasyonu vermesi bu özelliğe uyuyor. Fiillerdeki pozitif katsayılar ve tek tokenlı gruptaki negatif katsayı, tüm örnekleri bir araya getiren tek bir özetin kapsamını gösteriyor. [Korelasyon tablosu](correlations.csv)

## Ortak bağlam, lemma ve entropy'nin kapsamı

Model ilk hedef tokenından önce yalnızca önceki tokenları koşul olarak kullanıyor. Sabit model, tokenizer ve ölçüm politikası altında aynı bağlam token dizisi aynı sonraki-token dağılımını tanımlar. Hedef biçimi değiştirmek o dağılımın entropy'sini değiştirmez. NLL ve rank ise aynı dağılımda seçilen hedef token değiştiğinde değişebilir. Bu nedenle ortak bağlam, ilk entropy için tekrarlı hedef ölçümleri oluşturmak yerine NLL ve rank ile hedefe özgü karşılaştırma yapmaya elverişli bir blok sağlar.

Pilotta 32 farklı metinsel prefix var. Bunların 6'sı toplam 14 örnekte tekrar ediyor. Altı grubun tamamında ilk-token entropy tam eşit. Ortak token ID'leri, sabit tokenizer ve doğrulanmış hizalamanın izole bağlamı tam dizinin başlangıcıyla eşleştirmesinden çıkarılıyor. Arşivdeki doğrudan kanıt token indisleri ve karakter aralıklarıdır. Örneğin `Dün akşam eve ` bağlamında `geldim` ve `geldik` ilk entropy'si 4,4696 nat. NLL değerleri 5,2881 ve 9,1152 nat, target rank değerleri 24 ve 258. [Prefix analizi](prefix_analysis.json)

Tek tokenlı 31 hedefin tamamında ortalama entropy ilk entropy ile tam eşit. Dolayısıyla bu örneklerde ortalama entropy, o hedef biçimin morfolojik yapısına özgü bir puan olarak yorumlanamaz. Farklı prefix'lerdeki tek tokenlı hedefleri karşılaştırmak, bağlamların hedef token görülmeden önceki belirsizliğini karşılaştırır. İki tokenlı dokuz örnekte ikinci dağılım, teacher forcing ile verilmiş ilk hedef tokenına da koşullanır. Bu dokuz örnekte ilk entropy ortalaması 4,7053, sonraki entropy ortalaması 4,3902 nat. Örnek bazında sonraki eksi ilk entropy farkı −3,3226 ile +3,4165 nat arasında. Ortalama fark −0,3151 nat ve gözlenen farklar iki yönlü. [Token konumu tanıları](prefix_analysis.json) · [İlk ve ortalama entropy grafiği](figures/first_vs_mean_entropy.svg)

On lemma ailesinin her birinde dört farklı çekimli biçim var. Örneğin `ev` ailesinde bir ekli `evden`, `eve` ve `evde` için sözcük NLL 3,2388–12,6343 nat arasında. Aynı ek sayısı altında görülen bu yayılım, biçim ve bağlam bilgisi korunmadan ek sayısının tek başına yeterli bir özet olmadığını gösteriyor. Bir lemma içindeki biçimlerin ortak sözlüksel özellikleri ve tekrarlanan bağlamlar, bağımsız gözlem sayısının satır sayısıyla eşit kabul edilmemesini gerektiriyor. [Lemma analizi](lemma_analysis.json)

## Yorum sınırları ve pilotun katkısı

- **Koşullu POS dengesi.** Toplamlar 20 isim ve 20 fiil. Bir, iki ve üç ekli hücreler isimlerde 15 / 4 / 1, fiillerde 2 / 11 / 7. Üç ekli isim hücresinin tek gözlemi, POS ve ek düzeyinin gözlenen veri içinde birbirinden ayrılmasını sınırlıyor. [POS × ek sayısı grafiği](figures/pos_affix_distribution.svg)
- **Token sayısı ve karakter uzunluğu.** Dokuz iki-tokenlı hedefin altısı fiil, üçü isim. Hedefler 3–12 karakter aralığında. Tek tokenlılar 3–9, iki tokenlılar 8–12 karakter. Ek sayısı ile karakter uzunluğunun Pearson/Spearman katsayıları 0,5439 / 0,5453. Karakter uzunluğu, token parçalanması ve ek sayısı aynı gözlemlerde birlikte değişebiliyor. [Korelasyonlar](correlations.json) · [Karakter uzunluğu grafiği](figures/word_length_vs_nll.svg)
- **Bağlam ve sıklık.** Ortak prefix dışındaki karşılaştırmalarda bağlamın beklentisi değişiyor. Bu arşivde güvenilir bir dış sözcük sıklığı değişkeni yok. Lemma veya biçim sıklığının payı bu ölçümlerden ayrıştırılamaz. Özellikle ortak prefix dışındaki yüksek ve düşük NLL örneklerinin yorumunda bu sınır geçerli. [Analiz tablosu](analysis_dataset.csv)
- **Örnek ve model kapsamı.** Kırk örnek, on lemma ailesi ve tek model/tokenizer revizyonu incelendi. Pilot, ölçüm hattının çalıştığını, hangi metriklerin hangi koşulda hedef biçimleri ayırt edebildiğini ve ana veri tasarımında hangi hücrelerin güçlendirilmesi gerektiğini gösteriyor. Katsayılar bağımsız bir ek etkisi, istatistiksel anlamlılık veya başka Türkçe dil modellerine taşınabilecek bir sonuç için kanıt sağlamıyor. [Keşifsel analiz](exploratory_analysis.md)

## Issue #5 için ana veri önerileri

1. **POS × ek sayısı hücrelerini planlayın.** Her hücre için hedeflenen ve elde edilen kayıt, farklı lemma ailesi ve geçerli ölçüm sayısını izleyin. Öncelikle üç ekli isim ve bir ekli fiil hücrelerinin kapsanabilirliğini değerlendirin. Dilbilgisel olarak uygun olmayan hücreleri gerekçesiyle belgeleyin. Sıfır ekli kontrolün kapsamını Issue #3 ile kararlaştırın.
2. **Ortak bağlamlı karşılaştırma blokları kurun.** Dilbilgisel ve anlamsal açıdan uygun hedefleri aynı bağlamda eşleştirin. Bağlam şablonu ve karşılaştırma grubu kimliklerini kaydedin. Aynı tokenizer altında gerçek bağlam token dizisini doğrulayın. Ortak bağlamda hedefe duyarlı karşılaştırmalar için NLL ve rank adaydır. İlk entropy'yi bağlam düzeyinde, sonraki entropy'yi yalnızca uygun çok tokenlı hedeflerde değerlendirme seçeneklerini Issue #3'te tartışın.
3. **Lemma çeşitliliğine ve token dağılımına bütçe ayırın.** Aynı birkaç kökten daha fazla biçim üretmenin yanında, karşılaştırmaları taşıyacak farklı lemma aileleri ve bağlam şablonları seçmeyi değerlendirin. Tek/çok token sayılarını ve karakter uzunluğu aralıklarını POS × ek hücresinde raporlayın. Aynı lemma ve bağlamdan gelen bağımlı gözlemlerin analizini Issue #3 ile planlayın.
4. **Sıklık, hizalama ve insan incelemesini izlenebilir yapın.** Güvenilir bir sıklık kaynağı bulunursa lemma ve yüzey biçimi düzeyini, kaynağı ve eksik değer kurallarını protokolde tanımlayın. Yeni kayıtlar için hizalama ve gerçek insan incelemesi durumunu saklayın. Nihai bütçeyi hücrelerin uygulanabilirliği, farklı kök ve bağlam sayısı, token dağılımı ve inceleme kapasitesiyle birlikte değerlendirin.

Bunlar veri tasarımı önerileridir. Kesin örnek sayısı, birincil ve yardımcı metriklerin seçimi, sıfır ekli kontrol ve bağımlı gözlemlerin analiz yöntemi Issue #3 ile ortak karara bağlıdır. [Araştırma protokolü](https://github.com/hillalay/turkish-morph-uncertainty/issues/3) · [Ana veri seti](https://github.com/hillalay/turkish-morph-uncertainty/issues/5)

## Issue #4 kabul kriterleri

| # | Kabul kriteri | Durum | Doğrulama |
| --- | --- | --- | --- |
| 1 | Entropy testleri ve regresyonlar geçer, yeni sonuçlar doğrulayıcıdan geçer. | **PASS** | 155 test geçti. Gerçek koşudaki 40 v3 model sonucu ortak doğrulayıcıdan geçti. |
| 2 | Entropy toleransla `0..ln(V)` aralığında, hedef token sayısı ve ortalamalar tutarlıdır. | **PASS** | 49 token entropy değeri 0,9187–7,5776 nat aralığında. `ln(65536)=11,09035` nat ve üst sınır toleransı `1e-5` nat. Dizi uzunlukları eşleşti ve kayıtlı entropy ortalamalarının yeniden hesaplanan ortalamalardan en büyük farkı sıfır. |
| 3 | Eski NLL referansları belgelenmiş toleransta korunur. | **PASS** | Dört tarihsel referans mutlak `1e-4` ve göreli `1e-5` toleransla geçti. Ayrıca dört kayıtlı NLL alanı Experiment 001 ve 002 arasında 40/40 tam eşleşti. |
| 4 | 40 girdinin her biri ölçülür veya açık hatayla kaydedilir. | **PASS** | 40 onaylı kimliğin her biri bir kez mevcut ve başarılı. Hizalama hatası, hesaplama hatası ve denenmemiş kayıt sayıları ayrı ayrı sıfır. |
| 5 | Yeni deney çıktıları, ortam bilgisi, tanı tabloları ve pilot raporu vardır. | **PASS** | Experiment 002 arşivi, ortam metadata'sı, analiz tablosu, betimsel istatistikler, 360 korelasyon kaydı, 11 grafik, prefix ve lemma tanıları ile bu rapor mevcut. Kayıtlı pilotta çözülmemiş ölçüm sorunu bulunmadı. |

Bu değerlendirme pilotun teknik kabulüne aittir. GitHub'daki Issue #4 açık ve Issue #3'ün metrik ve protokol kararlarına bağlıdır. Issue #5'in ana veriyi dondurma kararı ekip değerlendirmesiyle alınır. [Issue #4 kabul koşulları](https://github.com/hillalay/turkish-morph-uncertainty/issues/4) · [Issue #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3)

## Git izlenebilirliği

Mevcut 32 analiz dosyası `13b2633` commit'inde Git tarafından izleniyor. Bu rapor çalışma ağacında yeni ve Git'e eklenebilir durumda. Analiz dizininde `.gitignore` nedeniyle dışlanan dosya bulunmadı. Tam test paketi aynı çalışma ağacında `python -B -m unittest discover -s tests -q` ile çalıştırıldı. Pilot deney ve veri dosyaları arşivdeki halleriyle korundu.
