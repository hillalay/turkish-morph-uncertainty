# Araştırma kararları — v0.7

20 Aralık 2026 · [İnceleme metni](research_protocol_v0.7.md) ·
[Ortak inceleme formu](protocol_review.md) · [Bağımlılıklar](project_plan.md)

Aşağıdaki kayıt, hangi konuda kimin karar verdiğini ve sonraki adım için
hangi kanıtın eksik olduğunu gösterir. **Ceren v0.7 tam metnini onayladı (`30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1`, `2026-12-20T19:17:59+03:00`); Hilal Ay’ın aynı tam metin üzerindeki nihai kabulü bekleniyor (1/2).**

## Hilal Ay'ın bildirdiği kararlar

| No | Karar ve kapsam | Kanıt ve sınır |
| --- | --- | --- |
| H1 | Örnek başına bir insan incelemesi yeterli. Değişen veya tartışmalı içerik birlikte ele alınır. Eski 120+120 ataması sona erdi. | [İnceleme politikası](paired_analysis_and_shared_review.md). Mevcut kayıtlar için ikinci toplu tur yok. |
| H2 | Çekirdekte sözlük lemması *dükkân* ve onaylanan yüzey biçimleri korunur. Hilal sekiz dükkân ve dört köy kaydını onayladı. | [12 karar](../data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv) ve [doğrulama](validation/controlled_human_review_2026-12-20.json). Ceren'in 228 kararıyla 240/240 onay. |
| H3 | Uzunluk ve token sayısı eşleşen ayrı 2→3 tasarımı seçildi. Hilal N01–N18 ve V01–V17 çiftlerini iki bağlamıyla onayladı. 1→2 eklenmez. İç sınır eşitliği zorunlu tutulmaz. | [Toplu inceleme kararı](../data/review_batches/controlled_length_matched_supplement_v1/decision.json) ve [doğrulama](validation/length_matched_supplement_2026-12-20.json). 140/140 Hilal Ay onayı. |
| H4 | Hilal, Experiment 002 ile ortam uyumu ve özgün toleranslar koşuluyla RTX 3060 Laptop'ı tek referans olarak tercih etti. | [Önceki profil](../experiments/experiment_002_nafie_morphology_uncertainty/metadata.json) ve [taslak §7](research_protocol_v0.7.md). Bu tercih yeni bir koşuda 4/4 geçiş sağlamaz. |
| H5 | Öncelik anlaşılır proje raporu. Tarih baskısı ve zorunlu makale şablonu bildirilmedi. | [İş planı](project_plan.md). Konu onay kaydı paylaşılmadı. |
| H6 | Hilal Ay ana soruyu ve RQ1–RQ4 çerçevesini onayladı. “Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?” | Hedef şaşırtıcılığı ve dağılım belirsizliği ayrı incelenir. Altı çekirdek karşıtlığı ortak sorunun alt gruplarıdır. |
| H7 | Hilal Ay birincil ölçüt olarak word NLL'yi, tamamlayıcı olarak token başına NLL, öngörü entropisi ve hedef sırasını onayladı. | Her çekirdek karşıtlığı ve ek kümedeki iki sözcük türü ayrı tahmin edilir. Bu karar bootstrap ayarlarını veya tam belgeyi onaylamaz. |

İki kümede de bekleyen örnek ve ret sıfırdır. Kararların kaynağı güncel
`review.json` dosyalarıdır. İlk dağıtım tablosu, boş inceleme şablonu ve
önceki `pending.csv` dosyaları güncel durum sayılmaz.

## H6–H7 kararlarının uygulanması (T1–T2) ve teknik öneriler (T3–T4)

| No | Öneri | Bilimsel gerekçe |
| --- | --- | --- |
| T1 | Ana ölçüt word NLL. Token başına NLL, ilk/sonraki/ortalama entropi ve hedef sırası tamamlayıcı. | [Pilot](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md) ortak bağlamda ilk entropinin hedefi ayıramadığını gösterdi. Ek kümede token başına NLL deterministik olarak toplamın yarısıdır. |
| T2 | Çekirdekte altı tür içi karşıtlığı, ek kümede iki eşleştirilmiş karşıtlığı ayrı raporla. | [Tasarım sonuçları](cohort_analysis.md). Çekirdekte 0/180 ortak eşleşme var. Ek kümede 70/70 eşleşse de tüm çiftlerde gövde farkı −2. Ortak tahmin veya nedensel açıklama yok. |
| T3 | Önce iki bağlamın farklarını ortala. Tam aile veya tam çift düzeyinde eşit ağırlık ve 5.000 bootstrap çekimi, tohum 20261213, %95 yüzdelik aralık kullan. | Birimler az ve bağlamlı satırlar bağımlı. Eksik birimi ilgili özetten gerekçesiyle çıkar. Otomatik anlamlılık testi yok. |
| T4 | Token tabakalarını ve gövde, yüzey, iç sınır tanılarını göster. Bağımsız sıklık verisi bulunmadığını belirt. | Yedi iç sınır eşleşmesinin tamamı fiil çiftlerinde. Sınır eşitliğine göre yeni bir ana alt küme seçilmez. |

## Ortak karara açık maddeler

| No | Hilal Ay ve Ceren'in değerlendireceği konu | Durum ve beklenen kayıt |
| --- | --- | --- |
| K1 | Soru, sınırlı morfoloji kapsamı, sıfır ekin dışarıda kalması, pilotun konumu, ana ve ek tahmin hedefleri (T2) | Hilal’in çerçeve kararı H6’da; Ceren v0.7 tam metnini onayladı (2026-12-20T19:17:59+03:00). İki tam metin kabulü tamamlandığında D5 kapanır. |
| K2 | Ölçüt önceliği, entropi tanıları, eksik birimler, tabakalar, örnekleme ve yorum sınırları (T1, T3, T4) | Hilal için ölçüt sırası H7’de; Ceren v0.7 tam metniyle ölçüt sırasını, 5.000 tekrarlı bootstrap ayarlarını (tohum 20261213) ve yorum sınırlarını onayladı. Hilal’in teknik ayrıntı ve tam metin kabulü bekleniyor. |
| K3 | Tek RTX 3060 Laptop profili ve çözülemeyen RTX 4070 sapmasının ayrı tanı olarak izlenmesi (H4) | Ceren tek RTX 3060 Laptop profilini ve 4070 ayrımını onayladı (2026-12-20T19:17:59+03:00); Hilal’in tercihi H4’te, tam metin kabulü bekleniyor. Özgün dört kontrol ve toleranslar korunur. |
| K4 | Aynı protokol metni üzerinde nihai iki karar | 1/2 tamamlandı: Ceren v0.7 tam metnini onayladı (`30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1`, `2026-12-20T19:17:59+03:00`). Hilal Ay’ın aynı metin üzerindeki tam kabulü bekleniyor. |
| K5 | Çekirdek ve ek küme için ayrı dondurma kararları | İkisi de bekliyor. K4 sonrasında her biri kendi girdi manifestiyle kaydedilir. |

## Uygulama ve yürütme engelleri

| No | Engel | Hangi adımı bekletir ve nasıl giderilir? |
| --- | --- | --- |
| U1 | [Çekirdek ayarı](../configs/controlled_experiment.v1.json) v0.6, taslak, inceleyen listesi boş, belge ve sürüm hash alanları boş. | Çekirdek ölçümü. K4 sonrasında kabul edilmiş metne bağlı ayrı yürütme ayarı oluşturulur. K5 ile çekirdek manifesti sabitlenir ve hazırlık başarılı olmalıdır. |
| U2 | Ek kümenin deney çalıştırıcısı ve ona ait yürütme ayarı henüz yok. | Ek küme ölçümü. Sekiz girdi, çift manifesti, inceleme, ayrı sürüm, v3 sonuç bağları ve aynı dört kontrol için destek ve test gerekir. Çekirdeğin bağımsız hazırlığını engellemez. |
| U3 | Gerçek koşunun ortam ve referans kontrolü bekliyor. | Her koşu. Sürücü, cuDNN ve SDPA ayrıntılarını da kaydet. Dört özgün karşılaştırmadan biri başarısızsa adaylara geçme. |
| U4 | RTX 4070 sayısal sapmasının nedeni bilinmiyor. | [Cihazlar arası tekrar üretim](gpu_baseline_repeat.md) iddiası açık kalır. K3 kabul edilirse 4070 tanısını çözmek 3060 koşusunun önkoşulu olmaz. |

[246 test ve bağımsız yeniden üretim](validation/cohort_analysis_2026-12-20.json)
analiz kodu ve tasarım raporları için kanıttır. İki araştırmacının onayı,
veri dondurma ve gerçek koşunun sayısal kontrolleri ayrı kayıtlardır.
