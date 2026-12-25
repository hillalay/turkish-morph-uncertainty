# Turkish Morph Uncertainty

**Türkçede çekim eki sayısı ile dil modelinin tahmin belirsizliği arasındaki ilişki**

Bu README projenin yaşayan raporudur: araştırmanın gerekçesini, kullanılan yöntemi,
tamamlanan çalışmaları, mevcut bulguları ve final teslimine kadar kalan işleri
bir arada tutar. Öncelikli teslim anlaşılır ve tekrar üretilebilir bir proje
raporudur. Ekip isterse bu içerik daha sonra akademik makale biçimine getirilebilir.
13 Aralık açıklamasına göre tarih baskısı ve zorunlu makale şablonu yoktur.

## Ekip ve çalışma geçmişi

Proje **Hilal Ay ve Ceren (`cerentolunay`) tarafından iki kişilik bir ekip olarak**
yürütülmektedir. Bu ortak planlama aşamasından önce repoda bulunan araştırma,
morfoloji, veri hazırlama, model entegrasyonu, testler ve deney çalışmalarının
**tamamı Hilal Ay'a aittir**. Aşağıdaki mevcut uygulama ve ilk deney sonuçları bu
çalışmalara dayanır. Bundan sonraki geliştirme ve araştırma işleri ekipçe yürütülür;
katkılar ilgili issue, commit ve raporlarda izlenir.

Bu rapor 20 Aralık 2026 tarihinde güncellendi. Hilal'in 14 Aralık tarihli entropy
uygulaması ve Experiment 002'si, 18 Aralık'ta birleşen PR #10 ile `main` üzerindedir.
Ölçüm, betimsel/keşifsel analiz ve pilot raporu hazırdır. Ana veri ve ana deney
henüz tamamlanmadı. İlk ortak doğrulamada **116/116 test geçti; atlanan yok**,
40 örneklik veri ve arşiv sonuçları kontrol edildi. CUDA ortamı kuruldu; RTX 4070
tekrarında ilk dört NLL değeri eski referans toleransını aştığından kalan 36 örnek
çalıştırılmadı. RTX 4070'de tam tekrar üretimi henüz doğrulanmadı. Ortam ve sınırlar
[başlangıç doğrulamasında](docs/baseline_check.md), farklar
[GPU tekrar raporunda](docs/gpu_baseline_repeat.md) kayıtlıdır.
[10 kaynaklık literatür değerlendirmesi](docs/literature_review.md),
[protokol v0.7](docs/research_protocol_v0.7.md),
[karar kaydı](docs/protocol_decisions_v0.7.md) ve giriş/ilgili çalışmalar/yöntem içeren
[proje raporu taslağı](paper/outline.md) projenin yöntemini belgeler. İki araştırmacı da
v0.7’yi kabul etti. Ana deney henüz başlamadı.

Kernel ve sayısal fark tanısı testleri eklendikten sonraki
13 Aralık çalıştırması **123/123 başarılı, 0 atlanan** sonuç verdi. Bu sayı eski 116 test
ile yedi yeni tanı güvenliği/karşılaştırma testini kapsar;
[tarihli test kaydı](docs/validation/issue3_drift_tests_2026-12-13.json)
gerçek model tekrarının yerine geçmez.

19 Aralık bütünleştirmesinde **162/162 test geçti; hata ve atlanan yok**.
Arşivden çevrimdışı analiz 40/40 NLL eşleşmesini doğruladı; 11 grafik yeniden
üretildi. Satır sonu kaynaklı SHA-256 sorunu `.gitattributes` ile giderildi.
[Güncel doğrulama kaydı](docs/integration_check_2026-12-19.md).

Ek sayısal tanıda 40 kaydın tamamı iki ayrı Python sürecinde yeniden ölçüldü:
yerel sonuçlar **40/40 aynı**, eski arşiv toleransına uyan kayıt **0/40**.
En büyük NLL farkı yaklaşık 0,0171 nat; bu tanı eski baseline kabulünü geçmez.
[Pilot tasarım denetimi](docs/validation/pilot_design_audit_2026-12-13.json)
31/40 hedefin tek tokenlı olduğunu ve isimlerde aynı kök/prefix çift adayı
bulunmadığını gösterdi. Bu sınırlılığı ele alan iki tasarımın
[ortak kabulü](docs/protocol_review.md) 21 Aralık 2026’da tamamlandı.

## Özet: neden bu çalışmayı yapıyoruz?

Türkçede aynı kök farklı çekim ekleriyle çok sayıda biçimde kullanılabilir:
`gel+di+m`, `gel+me+di+m`, `ev+de`, `ev+ler+imiz+den`. Dil modeli bu biçimleri
kendi tokenizer'ının belirlediği parçalara ayırır; bu parçalar dilbilgisel eklerle
birebir örtüşmek zorunda değildir. Bu çalışma, çekim eki sayısı ile modelin
tahmin davranışı arasındaki ilişkiyi, token parçalanması ve bağlamı da dikkate
alarak incelemeyi amaçlar.

**Temel araştırma sorusu:** Türkçe isim ve fiil çekimlerinde açık çekim eki
sayısı ile modelin tahmin belirsizliği ve hedef biçimin şaşırtıcılığı nasıl
ilişkilidir? Sözcük uzunluğu, token sayısı, kök ve bağlam dikkate alındığında
gözlenen ilişki nasıl değişir?

Ek sayısı morfolojik yapının sınırlı bir göstergesidir. Çalışma, tüm morfolojik
karmaşıklığı tek bir sayıyla açıkladığını veya ek sayısının belirsizliğe neden
olduğunu iddia etmez. İlişkinin yönü deney sonuçlarından belirlenecektir.

## Kapsam ve ölçümler

İlk deney kapsamı tek sözcüklü hedeflerde **basit fiil çekimleri** ve **isim durum
ekleridir**. Mevcut veri en az bir açık çekim eki gerektirir; türetim zincirleri,
ek-fiil, klitikler ve çok sözcüklü hedefler bu sürümde kapsam dışıdır. Sıfır ekli
kontrol grubuna geçiş ayrıca deney ve şema tasarımı gerektirir.

| Ölçüm | Ne anlatır? | Durum |
| --- | --- | --- |
| `affix_count` | Seçili morfolojik çözümlemedeki açık çekim eki sayısı | Uygulandı |
| `token_count` | Ölçülen hedef dizisinin model tarafından kaç tokena ayrıldığı | Uygulandı |
| `word_nll` | Ölçülen hedef token dizisinin toplam negatif log olabilirliği | Uygulandı |
| `token_normalized_nll` | Aynı NLL'nin hedef token sayısına bölümü | Uygulandı |
| Token başına predictive entropy | Her hedef konumunda tüm sonraki-token dağılımının belirsizliği | Uygulandı; Experiment 002, v3 sonuçlar |
| Ortalama predictive entropy | Hedef token konumları boyunca entropy ortalaması | Uygulandı; tek/çok token tanıları mevcut |
| Target rank | Gerçekleşen tokenın ham logit sırası; en yüksek 1, eşitlikte ortak sıra | Uygulandı; yardımcı tanı |

NLL, gerçekleşen hedefin ne kadar şaşırtıcı olduğunu; predictive entropy ise
modelin olası devamlar arasında ne kadar kararsız olduğunu ölçer. Birbirlerinin
yerine kullanılmazlar. Doğal logaritma kullanılır; birim nattır.

## Nasıl çalışıyoruz? Adım adım yöntem

1. **Bağlam ve hedef hazırlanır.** Her örnek `prefix` ve `target` içerir. Model
   girdisi metin değiştirilmeden `prefix + target` olarak kurulur.
2. **Gerçek morfolojik çözümlemeler alınır.** Zeyrek adapter'ı lemma, sözcük türü,
   morfemler ve dilbilgisel özellikleri çıkarır. Alternatif analizler korunur;
   bağlama uygun analiz açıkça seçilir ve insan tarafından incelenir.
3. **Ek sayısı hesaplanır.** Seçili çözümlemede yüzeyde gerçekleşmiş bağlı çekim
   segmentleri sayılır. Örneğin `geldim = gel+di+m` için 2 ek vardır. Sıfır
   morfemler ve kökteki ses değişimleri ayrı ek sayılmaz.
4. **Tokenizer sınırları doğrulanır.** İlk beş örnekte yalnız kelimeyi kapsayan
   katı politika 0/5; baştaki boşluğu hedefe dahil eden politika 5/5 başarı
   vermiştir. Mevcut `leading_space_in_target_v1` politikası tam metni koruyup
   ölçülen aralığı açıkça kaydeder. Geniş morfoloji pilotunda hizalama 40/40'tır.
5. **Hazır model üzerinde teacher forcing yapılır.** Nafie-473M, gerçek bağlam ve
   hedef tokenlarıyla tek bir padding içermeyen dizi üzerinde değerlendirilir.
   Her hedef tokenı kendinden önceki konumun logits dağılımından ölçülür.
6. **NLL hesaplanır ve sonuç doğrulanır.** Hedef token log olasılıkları toplanır;
   şema, kimlik, aralık ve sayısal tutarlılık kontrolleri çalıştırılır. Hizalama
   hataları ve hesaplama hataları ayrı kaydedilir.
7. **Entropy ve rank hesaplanır.** Tam sözlük dağılımından entropy ve hedefin
   sırası hesaplanır. Experiment 002'de 40/40 kayıt v3 doğrulamasından geçti;
   eski dört NLL alanı Experiment 001 ile 40/40 birebir eşleşti.
8. **Kontrollü ana deney yapılacak.** Kök/bağlam grupları tasarlanıp veri
   büyütülecek; isim ve fiiller ayrı incelenecek. Sonuçlar token sayısı ve sözcük
   uzunluğu ile birlikte analiz edilerek akademik makaleye aktarılacaktır.

**Ölçümün anlamı:** Mevcut NLL, kelimenin başındaki boşluk dahil seçilen hedef
token yolunu ölçer. Yalnız boşluksuz kelimenin olasılığı veya aynı metni üreten
tüm token yollarının toplam olasılığı değildir. Token sayısı ek sayısı değildir.

**Entropy için kritik kontrol:** Aynı prefix altında ilk hedef tokenının
dağılımı, hedef kelime değişse de aynıdır. Tek tokenlı hedefte ortalama entropy
de bu değerdir. Dolayısıyla bu koşulda hedefin ek sayısına bağlı bir entropy farkı
beklenmez. Sonraki tokenlar, bağlam değişiklikleri ve tokenizasyonun etkisi
protokolde ayrıştırılacaktır; ortalama entropy sözcük düzeyindeki tüm olası
çekimlerin ortak entropisi olarak yorumlanmayacaktır.

## Hilal'in tamamladığı çalışmalar

| Adım | Tamamlanan iş | Kod / kanıt |
| --- | --- | --- |
| 1 | Morfoloji ve model modülleri arasında veri sözleşmesi; sürümlü JSON şemaları ve doğrulayıcı | [Veri sözleşmesi](docs/data_contract.md), [şemalar](data/schema/), [doğrulayıcı](scripts/validate_dataset.py) |
| 2 | Beş örneklik ilk tokenizer/forward/NLL pilotu ve hedef sınırı politikası | [Forward raporu](docs/nafie_forward_probe.md), [NLL belgesi](docs/token_nll.md), [hizalama kodu](src/turkish_llm_morphology/token_boundary.py) |
| 3 | Gerçek Zeyrek analizlerine dayalı morfoloji adapter'ı, özellik çıkarımı ve ek sayımı | [Morfoloji modülü](src/turkish_llm_morphology/morphology/), [teknik açıklama](docs/morphology_pilot.md) |
| 4 | 10 lemma × 4 biçimden 40 örneklik veri; 20 fiil, 20 isim; 79 alternatif analiz | [Canonical veri](data/pilot/morphology_pilot_dataset.jsonl), [ham analizler](data/pilot/morphology_pilot_analyses.jsonl) |
| 5 | 40 kaydın tamamının bağlamsal insan incelemesi ve içerik hash'lerine bağlı onayları | [İnceleme listesi](docs/morphology_pilot_review.md), [onay manifesti](data/pilot/morphology_pilot_review.json) |
| 6 | Sabit Nafie revizyonuyla NLL ölçümü, kalıcı sonuç kaydı ve deney metadata'sı | [NLL kodu](src/turkish_llm_morphology/token_nll.py), [deney betiği](scripts/run_morphology_baseline.py) |
| 7 | 40 örneklik ilk baseline, kayıpsız CSV/JSONL çıktıları ve betimsel istatistikler | [Experiment 001](experiments/experiment_001_nafie_morphology/), [deney raporu](experiments/experiment_001_nafie_morphology/experiment_report.md) |
| 8 | Veri, morfoloji, hizalama, NLL ve deney akışını kapsayan regresyon testleri | [Testler](tests/); deney raporunda 116 başarılı test kayıtlı |
| 9 | Predictive entropy, target rank ve geriye uyumlu v3 sözleşmesi | [Ölçüm kodu](src/turkish_llm_morphology/token_nll.py), [v3 sözleşmesi](src/turkish_llm_morphology/result_contract.py) |
| 10 | 40/40 başarılı entropy pilotu, betimsel/keşifsel analiz ve 11 grafik | [Experiment 002](experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md), [bilimsel pilot raporu](results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md) |

Morfoloji pilotunun ek sayısı dağılımı 1 ek için 17, 2 ek için 15, 3 ek için 8
örnektir. 23 kayıtta birden fazla çözümleme bulunur; hiçbir alternatif analiz
sessizce silinmemiştir. Onaylanan kayıt sayısı 40, bekleyen kayıt sayısı 0'dır.

## Mevcut deney sonuçları

24 Kasım 2026 tarihli kayıtlı baseline'da model
`nafie-ai/nafie-473M`, model/tokenizer revizyonu
`20477766abe4ca9e5ef3ef8891164a346887bba8` olarak sabittir.
Tek dizilik CUDA/FP16 forward ve FP32 log-softmax kullanılmıştır.

| Grup | Örnek sayısı | Ortalama toplam NLL | Ortalama token başına NLL |
| --- | ---: | ---: | ---: |
| Tümü | 40 | 8.214675 | 6.970266 |
| İsim | 20 | 9.654618 | 8.676069 |
| Fiil | 20 | 6.774732 | 5.264462 |
| 1 ek | 17 | 8.710577 | 8.319856 |
| 2 ek | 15 | 6.093759 | 5.636161 |
| 3 ek | 8 | 11.137602 | 6.603831 |

40/40 kaydın hizalama, v2 sonuç doğrulaması ve sonlu NLL kontrolleri başarılıdır;
başarısız veya denenmemiş kayıt yoktur. Kaynak değerler, dağılımlar ve ortam
bilgisi [deney raporunda](experiments/experiment_001_nafie_morphology/experiment_report.md)
ve [metadata dosyasında](experiments/experiment_001_nafie_morphology/metadata.json)
saklanmaktadır.

Bu tablo **betimsel bir pilot bulgusudur**; kontrollü ana deneyin yerini tutmaz.
Experiment 002'de entropy ve rank da ölçüldü. Ortalama predictive entropy
4,4535 nat; ek sayısı ile genel Spearman katsayısı 0,3897'dir. Alt gruplar ve
bağlam/token bağımlılıkları nedeniyle bu katsayı bağımsız ek etkisi veya nedensellik
kanıtı değildir. 31 tek tokenlı hedefte ortalama entropy ilk-token entropy'ye
eşittir; altı tekrarlanan prefix grubunda ilk entropy tam eşleşmiştir.
Ölçümler ve sınırlar [bilimsel pilot raporundadır](results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md).

## Kalan işler ve iki kişilik çalışma düzeni

[Güncel kontrollü veri](docs/controlled_main_dataset.md) 30 kök ailesi,
60 grup ve 180 karşıtlık içerir. **240 örneğin tamamı onaylandı.**
Ceren'in 228 kararı korundu. Hilal Ay ortak inceleme sonunda sekiz dükkân ve
dört köy kaydını onayladı. Ret veya bekleyen kayıt yok. [Çekirdek sürümü](data/releases/protocol_v0.7/core/manifest.json)
donduruldu. Ana deney yapılmadı.
[Denetim ve kalan işler](docs/controlled_revision_audit.md) ·
[Son inceleme kaydı](docs/validation/controlled_human_review_2026-12-20.json)

[Uzunluğu eşleştirilmiş ek küme](docs/length_matched_supplement.md)
35 farklı kök çiftiyle 140 kayıt içerir. Hilal Ay 18 isim ve 17 fiil
çiftinin iki bağlamını da onayladı. Tüm karşıtlıklarda hedeflerin karakter
ve token sayıları eşittir. [Ek sürüm](data/releases/protocol_v0.7/supplement/manifest.json)
çekirdekten ayrı donduruldu.
[İnceleme paketi](data/supplementary/controlled_length_matched_supplement_v1/review_packet.md) ·
[Doğrulama](docs/validation/length_matched_supplement_2026-12-20.json)

[İki kümenin ayrı analizleri](docs/cohort_analysis.md) karakter ve token
eşleşmelerini model ölçümü olmadan gösterir. Çekirdekte 180 karşıtlığın
hiçbirinde iki sayı birlikte eşleşmez. Ek kümede 70 karşıtlığın tamamında
eşleşir. Kabul edilen v0.7, iki kümeyi ayrı analiz eder.

**İP4 hazırlığı tamamlandı.** [F0 ve F1 kaydında](docs/experiment_preparation_v0.7.md)
iki ayrı çalıştırıcı, ortak v3 ölçüm profili ve RTX 3060 Laptop üzerinde
4/4 referans geçişi belgelenmiştir. Çekirdek ve ek küme ölçümleri başlamadı.
Her koşuda ilk örnekten önce dört referans yeniden sınanır.

```powershell
.venv/Scripts/python.exe -B scripts/run_core_experiment.py
.venv/Scripts/python.exe -B scripts/run_supplementary_experiment.py
```

Her örnekte bir gerçek insan incelemesi yeterlidir. Eski 120+120 ataması
yürürlükten kalktı. Hilal için ikinci bir toplu inceleme gerekmiyor.
Değişen veya tartışmalı cümleler birlikte değerlendirilir.
[Hilal Ay'ın 12 kararı](data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv)
ve [incelemenin doğrulanması](docs/paired_analysis_and_shared_review.md)
kayıtlıdır. Veri onayı, iki araştırmacının protokol kabulünden ayrıdır.

v0.7’de word NLL ana ölçüttür. Entropy, token başına NLL ve rank
tamamlayıcıdır. Ana ölçümün tek referans ortamı RTX 3060 Laptop’tır. RTX 4070'nin gerçek
19 Aralık tekrarında eski referanslar 0/4 geçti; eski tolerans genişletilmedi.

Kalan çalışma beş iş paketiyle izlenir. Tamamlanmış Hilal çalışmalarını yeniden
yapılacak iş olarak açmak yerine yeni paketlerde başlangıç kanıtı olarak kullanırız.
Her pakette birden fazla alt görev, çıktı ve kabul koşulu bulunur. GitHub issue ve yerel bağımlılık bağlantıları aşağıdaki paketlerde kayıtlıdır.

| Paket | Amaç ve teslim | Önkoşul |
| --- | --- | --- |
| [İP1 — Araştırma protokolü ve başlangıç doğrulaması](https://github.com/hillalay/turkish-morph-uncertainty/issues/3) | Literatür, mevcut ortam/sonuç kontrolü, metrik ve karşılaştırma kararları; makalenin giriş/yöntem iskeleti | Yok |
| [İP2 — Entropy ölçümü ve genişletilmiş pilot](https://github.com/hillalay/turkish-morph-uncertainty/issues/4) | Sürümlü entropy çıktısı, testler ve mevcut 40 örnekte NLL+entropy pilotu | İP1'in metrik/protokol kararları |
| [İP3 — Kontrollü ana veri seti](https://github.com/hillalay/turkish-morph-uncertainty/issues/5) | Kök/bağlam grupları, sürümlü veri ve insan incelemesi; veri sürümünün dondurulması | Tasarım için İP1; son kabul için İP2 pilotu |
| [İP4 — Ana deney ve istatistiksel analiz](https://github.com/hillalay/turkish-morph-uncertainty/issues/6) | Doğrulanmış ana deney, tekrar üretilebilir tablo/grafikler ve sınırlılık incelemesi | İP2 ve İP3 |
| [İP5 — Akademik makale ve final teslim paketi](https://github.com/hillalay/turkish-morph-uncertainty/issues/7) | Güncel hedef: bulgularla tamamlanmış proje raporu, kaynakça ve tekrar üretim kılavuzu; makale biçimi isteğe bağlı | Sonuç bölümleri ve kapanış için İP4 |

İP2 pilotu değerlendirildi. Protokol ve hesaplama profili kabul edildi.
[İki sürümün doğrulaması](docs/validation/protocol_v0.7_freeze_2026-12-21.json) geçti. Başlangıç bütçesi 200–300 örnekti. 240 aday
istatistiksel yeterlilik garantisi sağlamaz. İP5'in giriş, ilgili çalışmalar
ve yöntem taslağı hazır. Sonuçlar İP4 sonrasında yazılacak.

Ayrıntılı alt görevler ve kabul koşulları [proje iş planındadır](docs/project_plan.md).
Kullanıcı tarih baskısı olmadığını belirtti; çalışma kabul koşullarına göre ilerler.

## Nasıl sonuçlar almayı öngörüyoruz?

Beklenen çıktı, ek sayısı ile ölçümlerin ilişkisini kontrollü karşılaştırmalarla
gösterebilen bir analizdir; ilişkinin yönü konusunda önceden verilmiş bir hüküm yoktur.

| Olası bulgu | Nasıl yorumlayacağız? |
| --- | --- |
| Daha fazla ekle daha yüksek NLL/entropy gözlenmesi | Kök, bağlam, uzunluk ve tokenizasyon dikkate alındığında ilişkinin sürüp sürmediğini inceleyeceğiz. |
| NLL ile entropy'nin farklı yönde değişmesi | Hedefin şaşırtıcılığı ile dağılım belirsizliğinin farklı özellikler olduğunu tartışacağız. |
| Farkın token sayısı veya bağlamla birlikte açıklanması | Morfoloji ve tokenizasyonun katkılarını ayırabildiğimiz ölçüde raporlayacağız. |
| Belirgin veya tutarlı bir ilişki bulunamaması | Belirsizlik aralıkları, veri kapsamı ve metrik sınırlılıklarıyla birlikte sonucu sunacağız. |

Ana deneyde etki büyüklükleri, uygun belirsizlik aralıkları ve isim/fiil ayrımları
raporlanacaktır. Aynı kök veya şablondan gelen örnekler bağımsız gözlem kabul
edilmeyecektir. Yeterli grup yoksa istatistiksel iddialar betimsel düzeyde tutulur.
Farklı tokenizerlarla elde edilen ham entropy veya token başına NLL değerleri
doğrudan aynı ölçek kabul edilmez.

## Kurulum ve tekrar üretim

Paket Python 3.10 ve üzerini gerektirir. Morfoloji pilotunun kayıtlı doğrulama
ortamı Python 3.13.5, Zeyrek 0.1.3 ve NLTK 3.9.2'dir. Mevcut `.venv` varsa
yeniden oluşturmayın; yoksa ilk komutla oluşturun.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[morphology]"
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/python.exe scripts/build_dataset.py --check --require-reviewed
.venv/Scripts/python.exe scripts/validate_dataset.py dataset data/pilot/morphology_pilot_dataset.jsonl --morphology
```

Temel veri sözleşmesi için `python -m pip install -e .` yeterlidir; morfoloji
extra'sı model çalışma ortamını kurmaz. PyTorch yoksa tensor testlerinin bir kısmı
atlanabilir; test sayısı ve atlamalar birlikte kontrol edilmelidir.

Model deneyleri ayrıca CUDA uyumlu PyTorch/Transformers ortamı ve doğrulanmış
Nafie snapshot'ının yerel önbellekte bulunmasını gerektirir. Mevcut yükleyici
otomatik indirme veya CPU'ya geçiş yapmaz. Ayrıntılar [NLL belgesinde](docs/token_nll.md)
ve [model yükleme raporundadır](docs/nafie_forward_probe.md).

Hazır model ortamında 40 örneklik mevcut baseline'ı tekrar çalıştırmak için her
seferinde yeni bir çıktı dizini seçin:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.venv/Scripts/python.exe -B scripts/run_morphology_baseline.py --output-dir experiments/experiment_001_repeat
```

Bu komut yalnız NLL baseline'ını çalıştırır. Pilot veri
`morphology_pilot_dataset.jsonl`, bunun kayıpsız CSV karşılığı `pilot_dataset.csv`
dosyasıdır. Tarihsel `pilot_dataset.jsonl` ayrı, beş örneklik ilk pilottur.

Entropy + rank pilotunu tekrar çalıştırmak için aynı komuta
`--include-uncertainty` ekleyin ve yeni bir çıktı dizini seçin. Mevcut arşivi
model yüklemeden analiz etmek ve grafikleri üretmek için:

```powershell
.venv/Scripts/python.exe -m pip install -e ".[analysis]"
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.cache/matplotlib'
.venv/Scripts/python.exe -B scripts/analyze_results.py --output-dir .cache/pilot_analysis
.venv/Scripts/python.exe -B scripts/explore_results.py --analysis-dir .cache/pilot_analysis
```

Arşivler SHA-256 ile denetlenir. `.gitattributes`, tarihsel manifestlerdeki
LF/CRLF baytlarını platformdan bağımsız korur. Eski checkout'larda ayrıntılı
[satır sonu düzeltme adımlarını](docs/integration_check_2026-12-19.md) izleyin;
arşiv hash'lerini değiştirerek geçirmeyin. Analiz komutlarının seçenekleri ve
yeniden üretim ayrıntıları [analiz belgesindedir](docs/pilot_descriptive_analysis.md).

## Arayüze ihtiyacımız var mı?

**Ana teslim için hayır.** Bu çalışma bir araştırma projesidir: veri ve insan
incelemesi, ölçüm kodu, doğrulanmış deneyler, tablo/grafikler ve açıklayıcı rapor
ana çıktılardır. Ders için zorunlu bir web/masaüstü arayüzü belirtilmedi.
Mevcut 11 PNG/SVG grafik ve pilot raporu sunumda kullanılabilir.

| Kullanım | Şimdiki çözüm | Ek arayüz kararı |
| --- | --- | --- |
| Araştırma sonucunu anlatmak | Rapor + hazır grafikler | Gerekli değil |
| Deneyi yeniden üretmek | Sürümlü komutlar, JSONL/CSV ve doğrulayıcılar | Gerekli değil |
| Yeni veriyi insanın incelemesi | Mevcut CSV ve inceleme manifesti | İş yükü gerektirirse küçük yardımcı araç düşünülebilir |
| Sunumda örnek seçip metrik göstermek | Hazır tablolar; gerekirse sonradan salt okunur görüntüleyici | Ana deney/rapor sonrasında isteğe bağlı |

Canlı model servisi, kullanıcı hesabı, veritabanı ve web uygulaması ana kapsama
eklenmez. Arayüz, araştırma sorusunu veya ölçüm doğruluğunu tek başına güçlendirmez;
öncelik kontrollü veri ve raporun tamamlanmasıdır.

## Dosya rehberi ve final çıktısı

| Konum | İçerik |
| --- | --- |
| `src/turkish_llm_morphology/` | Morfoloji, token hizalama, model yükleme ve NLL |
| `scripts/` | Veri/deney komutları, çalışan betimsel analiz, korelasyon ve grafik üretimi |
| `data/pilot/` | Pilot veri, ham analizler ve insan onayları |
| `data/releases/protocol_v0.7/` | E6a ve E6b için ayrı sabit girdiler ve SHA-256 manifestleri |
| `data/design/` | Kontrollü ana veri adaylarının kök, biçim ve bağlam planı |
| `data/main/controlled_v2_dukkan_koy_revision/` | Güncel aday, gruplar, gerçek analizler ve inceleme manifesti |
| `data/review_batches/controlled_v2_dukkan_koy_revision/` | 12 kayıtlık karar tablosu ve inceleme paketi |
| `data/review_batches/controlled_v2_shared/` | Tarihsel 120+120 ataması ve Ceren'in birleşik kararları |
| `data/supplementary/controlled_length_matched_supplement_v1/` | Ayrı çapraz kök karşılaştırmaları, insan kararları ve hash manifesti |
| `data/schema/` | Veri ve model sonuç şemaları |
| `experiments/experiment_001_nafie_morphology/` | İlk 40 örneklik baseline'ın sonuçları, metadata'sı ve raporu |
| `experiments/experiment_002_nafie_morphology_uncertainty/` | Aynı 40 kayıtta v3 NLL, entropy ve rank pilotu |
| `results/analysis/experiment_002_nafie_morphology_uncertainty/` | Doğrulama, istatistikler, 11 grafik ve bilimsel pilot raporu |
| `tests/` | Mevcut otomatik kontroller |
| `docs/` | Veri sözleşmesi, yöntem ayrıntıları ve [iş planı](docs/project_plan.md) |
| `configs/` | Kontrollü deney için taslak JSON ayarları, iki boş YAML dosyası |

Final proje raporu; giriş, ilgili çalışmalar, veri ve yöntem, deneyler, bulgular,
tartışma, sınırlılıklar, sonuç ve kaynakça bölümlerini içerecektir. Şu anki README
proje durum raporudur; final makalesinin tamamlandığı anlamına gelmez. Literatür
kaynakları ve makale taslağı İP1'de hazırlanıp çalışma boyunca güncellenecektir.
