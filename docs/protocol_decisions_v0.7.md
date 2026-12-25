# Araştırma kararları — v0.7

21 Aralık 2026 · [İnceleme metni](research_protocol_v0.7.md) ·
[Ortak inceleme formu](protocol_review.md) · [Bağımlılıklar](project_plan.md)

**v0.7 resmen kabul edildi (2/2).** Hilal Ay ve Ceren aynı tam metni
onayladı. [İki kabulün dayanakları](protocol_review.md) K4 altında kayıtlıdır.
Veri sürümleri ve ölçüm hazırlığı ayrı izlenir.

## Hilal Ay'ın bildirdiği kararlar

| No | Karar ve kapsam | Kanıt ve sınır |
| --- | --- | --- |
| H1 | Örnek başına bir insan incelemesi yeterli. Değişen veya tartışmalı içerik birlikte ele alınır. Eski 120+120 ataması sona erdi. | [İnceleme politikası](paired_analysis_and_shared_review.md). Mevcut kayıtlar için ikinci toplu tur yok. |
| H2 | Çekirdekte sözlük lemması *dükkân* ve onaylanan yüzey biçimleri korunur. Hilal sekiz dükkân ve dört köy kaydını onayladı. | [12 karar](../data/review_batches/controlled_v2_dukkan_koy_revision/hilal_decisions.csv) ve [doğrulama](validation/controlled_human_review_2026-12-20.json). Ceren'in 228 kararıyla 240/240 onay. |
| H3 | Uzunluk ve token sayısı eşleşen ayrı 2→3 tasarımı seçildi. Hilal N01–N18 ve V01–V17 çiftlerini iki bağlamıyla onayladı. 1→2 eklenmez. İç sınır eşitliği zorunlu tutulmaz. | [Toplu inceleme kararı](../data/review_batches/controlled_length_matched_supplement_v1/decision.json) ve [doğrulama](validation/length_matched_supplement_2026-12-20.json). 140/140 Hilal Ay onayı. |
| H4 | Hilal, Experiment 002 ile ortam uyumu ve özgün toleranslar koşuluyla RTX 3060 Laptop'ı tek referans olarak tercih etti. | [Önceki profil](../experiments/experiment_002_nafie_morphology_uncertainty/metadata.json) ve [protokol §7](research_protocol_v0.7.md). Bu tercih yeni bir koşuda 4/4 geçiş sağlamaz. |
| H5 | Öncelik anlaşılır proje raporu. Tarih baskısı ve zorunlu makale şablonu bildirilmedi. | [İş planı](project_plan.md). Konu onay kaydı paylaşılmadı. |
| H6 | Hilal Ay ana soruyu ve RQ1–RQ4 çerçevesini onayladı. “Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?” | Hedef şaşırtıcılığı ve dağılım belirsizliği ayrı incelenir. Altı çekirdek karşıtlığı ortak sorunun alt gruplarıdır. |
| H7 | Hilal Ay birincil ölçüt olarak word NLL'yi, tamamlayıcı olarak token başına NLL, öngörü entropisi ve hedef sırasını onayladı. | Her çekirdek karşıtlığı ve ek kümedeki iki sözcük türü ayrı tahmin edilir. Bu karar bootstrap ayarlarını veya tam belgeyi onaylamaz. |

İki kümede de bekleyen örnek ve ret sıfırdır. Kararların kaynağı güncel
`review.json` dosyalarıdır. İlk dağıtım tablosu, boş inceleme şablonu ve
önceki `pending.csv` dosyaları güncel durum sayılmaz.

## Kabul edilen yöntem kararları (T1–T4)

| No | Karar | Bilimsel gerekçe |
| --- | --- | --- |
| T1 | Ana ölçüt word NLL. Token başına NLL, ilk/sonraki/ortalama entropi ve hedef sırası tamamlayıcı. | [Pilot](../results/analysis/experiment_002_nafie_morphology_uncertainty/pilot_scientific_report.md) ortak bağlamda ilk entropinin hedefi ayıramadığını gösterdi. Ek kümede token başına NLL deterministik olarak toplamın yarısıdır. |
| T2 | Çekirdekte altı tür içi karşıtlığı, ek kümede iki eşleştirilmiş karşıtlığı ayrı raporla. | [Tasarım sonuçları](cohort_analysis.md). Çekirdekte 0/180 ortak eşleşme var. Ek kümede 70/70 eşleşse de tüm çiftlerde gövde farkı −2. Ortak tahmin veya nedensel açıklama yok. |
| T3 | Önce iki bağlamın farklarını ortala. Tam aile veya tam çift düzeyinde eşit ağırlık ve 5.000 bootstrap çekimi, tohum 20261213, %95 yüzdelik aralık kullan. | Birimler az ve bağlamlı satırlar bağımlı. Eksik birimi ilgili özetten gerekçesiyle çıkar. Otomatik anlamlılık testi yok. |
| T4 | Token tabakalarını ve gövde, yüzey, iç sınır tanılarını göster. Bağımsız sıklık verisi bulunmadığını belirt. | Yedi iç sınır eşleşmesinin tamamı fiil çiftlerinde. Sınır eşitliğine göre yeni bir ana alt küme seçilmez. |

## Ortak kararlar

| No | Kapsam | Karar ve durum |
| --- | --- | --- |
| K1 | Soru, morfoloji kapsamı, pilot ve iki tahmin hedefi (T2) | İki araştırmacı da sıfır eki kapsam dışında bırakan tasarımı kabul etti. Pilot betimseldir. Çekirdek ve ek küme ayrı analiz edilir (D5). |
| K2 | Ölçütler, eksik birimler, tabakalar, örnekleme ve yorum sınırları (T1, T3, T4) | İki araştırmacı da birincil ölçüt olarak word NLL’yi ve tam aile veya tam çift düzeyindeki 5.000 tekrarlı bootstrap yöntemini kabul etti. |
| K3 | Tek referans ortamı (H4) | İki araştırmacı da RTX 3060 Laptop profilini kabul etti. Dört özgün kontrol ve toleranslar korunur. RTX 4070 sapması ayrı izlenir. |
| K4 | v0.7 tam metni · UTF-8 LF SHA-256 `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1` | 2/2 · [Ceren](protocol_review.md#cerenin-yazılı-kabulü) `2026-12-20T19:17:59+03:00`, [Hilal Ay](protocol_review.md#hilal-ayın-yazılı-kabulü) `2026-12-21T18:06:55+03:00`. B9 ve D5 tamamlandı. |
| K5 | Çekirdek ve ek küme için ayrı dondurma kararları | 21 Aralık 2026’da [E6a](../data/releases/protocol_v0.7/core/manifest.json) ve [E6b](../data/releases/protocol_v0.7/supplement/manifest.json) ayrı ayrı donduruldu. [Bağımsız doğrulama](validation/protocol_v0.7_freeze_2026-12-21.json) iki sürüm için de geçti. |

## Uygulama ve yürütme engelleri

| No | Engel | Hangi adımı bekletir ve nasıl giderilir? |
| --- | --- | --- |
| U1 | [Çekirdek ayarı](../configs/core_experiment.v0.7.json) | Giderildi. İki kabul ve E6a hash’i doğrulandı. Eski v0.6 ayarı korundu. |
| U2 | [Ek küme çalıştırıcısı](../scripts/run_supplementary_experiment.py) | Giderildi. Sekiz girdi ve E6b eşleştirmeleri [ayrı ayarla](../configs/supplement_experiment.v0.7.json) doğrulandı. |
| U3 | Gerçek koşunun ortam ve referans kontrolü | [Hazırlıkta 4/4 geçti](experiment_preparation_v0.7.md). İlk adaydan önce her koşuda aynı modelle yeniden doğrulama zorunlu. |
| U4 | RTX 4070 sayısal sapmasının nedeni bilinmiyor. | [Cihazlar arası tekrar üretim](gpu_baseline_repeat.md) iddiası açık kalır. K3 uyarınca 4070 tanısını çözmek 3060 koşusunun önkoşulu olmaz. |

[246 test ve bağımsız yeniden üretim](validation/cohort_analysis_2026-12-20.json)
analiz kodu ve tasarım raporları için kanıttır. İki araştırmacının onayı,
veri dondurma ve gerçek koşunun sayısal kontrolleri ayrı kayıtlardır.
