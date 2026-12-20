# İnsan incelemesi ve çift analizi

20 Aralık 2026 · **240 onay, 0 ret, 0 bekleyen kayıt**.
Her örnek için bir gerçek insan incelemesi yeterlidir. Değişen veya
tartışmalı örnekler birlikte değerlendirilir. [Eski 120+120 ataması](../data/review_batches/controlled_v2_shared/assignment.json)
tarihsel kayıttır. Hilal'in ikinci bir 120 kayıtlık grubu incelemesi gerekmez.

| İnceleyen | Onay | Kapsam |
| --- | ---: | --- |
| Ceren | 228 | Sev sürümünden taşınan kararlar, özgün tarih ve notlarıyla korundu |
| Hilal Ay | 12 | Ortak incelemede kabul edilen sekiz dükkân ve köyün ikinci bağlamındaki dört kayıt |

Hilal Ay [12 cümlelik paketi](../data/review_batches/controlled_v2_dukkan_koy_revision/review_packet.md)
inceledikten sonra 12 kaydın tümünü açıkça onayladı. Kayıt zamanı
`2026-12-20T16:36:57.046485+03:00` tüm grup için ortaktır.
[İlk boş tablo](../data/review_batches/controlled_v2_dukkan_koy_revision/pending.csv) ve paketin başlığı
inceleme öncesine aittir. [Hilal Ay'ın kararları](../data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv)
ayrı saklanır. Güncel durum [review.json](../data/main/controlled_v2_dukkan_koy_revision/review.json)
ve [son doğrulama kaydında](../docs/validation/controlled_human_review_2026-12-20.json) yer alır.
Bu kararlar iki araştırmacının [v0.7 protokol incelemesinden](protocol_review.md) ayrıdır.

## Kararları bağımsız kopyada doğrulama

[İlk geçişi yeni dizinlerde üretin](controlled_main_dataset.md#tekrar-üretim-ve-inceleme).
Ardından yalnız bu kopyaya kayıtlı kararları aktarın. Yeni ad veya tarih üretilmez.

```powershell
$plan = 'data/design/controlled_main_plan.dukkan_koy_revision.v1.json'
$data = '.cache/rebuild/data'
$csv = 'data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv'
.venv/Scripts/python.exe -B scripts/shared_controlled_review.py --plan $plan --dataset-dir $data merge --csv $csv
.venv/Scripts/python.exe -B scripts/build_controlled_dataset.py --plan $plan --output-dir $data --check --require-reviewed
(Get-FileHash "$data/review.json").Hash -eq (Get-FileHash 'data/main/controlled_v2_dukkan_koy_revision/review.json').Hash
```

Kısmi içe aktarma diğer kararları korur. İçerik, kimlik veya hash değişikliği
ve mevcut kararın üzerine yazılması reddedilir. İleride metin değişirse yeni
sürüm ve etkilenen örnekler için yeni inceleme gerekir.

## Metrik ve donanım önerisi

Teknik taslak v0.6'da ana hedefe duyarlı ölçüt **word NLL**, tamamlayıcı
ölçütler token başına NLL, ortalama predictive entropy ve target rank olarak
önerildi. İlk-token ve sonraki-token entropy ayrıca raporlanır. Aynı prefix'te
tek tokenlı hedefin entropy'si hedef biçimini ayıramadığı için entropy'yi tek
başına ana hedef-morfoloji puanı olarak kullanmak uygun değildir. Bu değişiklik
başlığı veya entropy analizini kaldırmaz; ölçütlerin yanıt verdiği soruları
ayırır. Öneri pilot tanılarından sonra, ana sonuçlar görülmeden yazıldı.
Ekip protokol kabulü hâlâ `draft` durumundadır; iki kişi adına kabul yazılmadı.

Teknik taslakta ana deney GPU'su, Experiment 002'nin 40/40 eski NLL eşleşmesini
sağladığı **RTX 3060 Laptop GPU** olarak önerildi. 19 Aralık'ta onaylı pilot
RTX 4070'de gerçek modelle yeniden denendi: ilk dört ölçüm başarılı fakat
referans karşılaştırması 0/4; kalan 36 örnek denenmedi. En büyük mutlak fark
yaklaşık 0,002621 nat. Eski tolerans ve değerler korunuyor. Bu yeni kayıt
[ayrı deney dizinindedir](../experiments/experiment_001_repeat_2026_12_19_rtx4070/experiment_report.md).
Yeni ortamda GPU sapmasının giderildiği veya nedeninin kanıtlandığı söylenemez.

## Ana analiz kodu

[analyze_controlled_pairs.py](../scripts/analyze_controlled_pairs.py), bitmiş
ana deneyin girdi ve çıktı SHA-256 değerlerini, dondurulmuş veri/insan kararlarını,
kalıcı dört eski referansı, v3 kimliklerini, tam v2 kayıt bağlarını ve CSV/JSONL
eşitliğini kontrol eder. Başarılı görünen bir metadata, onaysız verinin analiz
edilmesine yetmez. Devam eden veya referansları geçmemiş deney reddedilir.

```powershell
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.cache/matplotlib'
.venv/Scripts/python.exe -B scripts/analyze_controlled_pairs.py --experiment-dir experiments/experiment_003_controlled_morphology --output-dir results/analysis/experiment_003_controlled_morphology
```

Bu komut **gelecekte gerçek ana deney oluştuktan sonra** kullanılacaktır; bugün
bu isimde ölçülmüş ana sonuç yoktur. Yeni analiz dizini kullanılır; kaynak veri
ve deney dizinlerinin içine veya mevcut çıktının üzerine yazılmaz.

Yöntem:

1. Her önceden tanımlı karşıtlık için yüksek ekli eksi düşük ekli metrik farkı
   alınır. NLL, token başına NLL, ortalama/ilk/sonraki entropy ve rank ayrıdır.
2. POS ve karşıtlık türleri karıştırılmaz. Bağlam farkları önce kök ailesi
   içinde ortalanır; aileler eşit ağırlıkla birleştirilir.
3. Bir metrik/karşıtlık/token tabakasında planlanan bir çift eksik/hatalı veya
   tanımsızsa o aile o özette eksik sayılır; diğer bağlamla sessizce doldurulmaz.
   Dışlanan aile/çift kimlikleri ve hata/denenmemiş/tanımsız sayıları korunur.
4. Kök ailesi düzeyinde 5.000 bootstrap, seed `20261213`, %2,5–97,5 percentile
   aralığı kullanılır. Tek ailede popülasyon aralığı verilmez; az ailede aralığın
   kararsızlığı belirtilir. Bağlamlar bağımsız satırlar gibi örneklenmez.
5. Bütün çiftlere ek olarak aynı token sayısı, tek→tek, çok→çok ve karma token
   tabakaları gösterilir. Tek tokenın sonraki-token entropy'si **null** kalır.
   Sonuçlar nedensel etki veya çoklu karşılaştırmalar için anlamlılık iddiası
   olarak sunulmaz. CLI ile farklı seed/tekrar kullanımı keşifsel etiketlenir.

[Güncel analiz](cohort_analysis.md) tasarım karşıtlıklarını ve uzunlukları
ölçümden önce ayrı raporlar. Ölçüm sonrası çift bazlı CSV, aile ortalamaları,
eksikler, aralıklar, üç metrik için özet ve aile grafikleri ile SHA-256
kayıtları üretilir.
Yeni bir metrik veya grafik eklemek mevcut karşılaştırmanın bootstrap çekimlerini
değiştirmez. Eksik/hatalı deney de yalnız doğrulanmış ölçülmüş çiftleri ve açık
eksik kapsamı gösterebilir; bitmiş deney ile tam ölçüm aynı şey değildir.

Analiz, ortak inceleme ve sıkılaştırılan sonuç-tokenizasyon kontrolleri test
edildi. Test ölçümleri sentetiktir; 240 adayda yeni NLL/entropy sonucu üretilmedi.
Eski 40 örnek ve iki yayımlanmış pilot deneyi değişmedi.

**19 Aralık tarihli ilk taslak kontrolünde 215 test geçti.** Gerçek CLI ile paket yeniden üretimi,
taslak deney hazırlığı ve kopya veri üzerinde boş kısmi CSV içe aktarması
doğrulandı. O tarihteki boş manifest korundu. 19 Aralık GPU tekrarının ilk dört
NLL alanı 13 Aralık yerel tekrarındaki dört kayıtla tam eşleşti; ikisi de eski
RTX 3060 referans toleransını geçemedi. Kök neden hâlâ açık.
[Makine kaydı](validation/paired_analysis_shared_review_2026-12-19.json).
