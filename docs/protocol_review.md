# Protokol v0.7 inceleme kaydı

**20 Aralık 2026 · Taslak · Ceren tam metni onayladı (1/2 nihai kabul); Hilal Ay’ın tam metin kabulü bekleniyor**

[İncelenecek metin](research_protocol_v0.7.md) · [Karar kaydı](protocol_decisions_v0.7.md) ·
[Tarihsel v0.6](research_protocol.md) · [İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3)

İnceleme kopyasının SHA-256 değeri (UTF-8, LF)
`30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1`

Bu değer incelenecek kopyayı tanımlar. Çalıştırma ayarlarına kabul kaydı
girilmedi. Metinde değişiklik yapılırsa özeti yenileyin ve iki kararın
aynı nihai metni kapsadığını doğrulayın.

## v0.6'dan bu yana

- İlk bütçe önerisi yerini gerçekleşen çekirdek ve ek tasarımlara bıraktı.
  [Çekirdek](controlled_main_dataset.md) 240/240 onaylıdır. Ceren 228,
  Hilal Ay 12 kaydı onayladı. [Ek kümede](length_matched_supplement.md)
  140/140 kayıt Hilal Ay tarafından onaylandı. İkinci toplu veri incelemesi yoktur.
- Çekirdekte aile içi, ek kümede kökler arası iki farklı tahmin hedefi
  tanımlandı. [Analiz kodu ve tasarım raporları](cohort_analysis.md)
  hazır. Tam yüzey eşleşmesi gövde uzunluğunu eşitlemiyor.
- Word NLL önceliği v0.6'daki öneriyi sürdürür. Entropinin ilk ve sonraki
  konumları, iki tokenlı ölçütlerin bağımlılığı ve birim düzeyindeki
  eksik veri kuralları açıklandı. Pilot sonuçları ve [on kaynaklık okuma
  kapsamı](literature_review.md) korunuyor.
- RTX 3060 Laptop tek tercih olarak belgelendi. 4070 sapması hâlâ açık.
  [Experiment 002](../experiments/experiment_002_nafie_morphology_uncertainty/experiment_report.md)
  arşivi 40/40 NLL eşleşmesini gösterir. Güncel ortam denetimi çıkarımsızdır.

## Ceren’in nihai incelemesi

**Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?**

Hilal Ay, RQ1–RQ4 çerçevesini ve ölçüt sırasını onayladı. Altı çekirdek
alt grubunun sözcük NLL farkları ayrı verilir. Ek kümenin isim ve fiil
çiftleri de ayrı özetlenir. Ceren’in kararı yukarıdaki SHA-256 ile tanımlanan
tam metne ilişkin olmalıdır. İstatistiksel ayrıntılar hâlâ öneridir.

| Başlık | İnceleme sorusu |
| --- | --- |
| K1 · Tasarım | Çekirdeğin altı ayrı karşıtlığı ve ek kümenin iki ayrı 2→3 karşılaştırması, sıfır ekin dışarıda kaldığı kapsam ve pilotun sınırlı rolü uygun mu? |
| K2 · Ölçütler | Sözcük NLL önceliği, tamamlayıcı token başına NLL, entropi ve sıra ile ilk/sonraki konum ayrımı uygun mu? |
| K2 · Analiz | İki bağlamı koruyan tam aile ve tam çift bootstrap'ı, 5.000 tekrar, 20261213 tohumu, %95 yüzdelik aralık, dışlamalar ve duyarlılık özetleri uygun mu? |
| K2 · Sınırlar | Sıklık, gövde farkı, bağlam, ek kimliği ve küçük birim sayısı nedeniyle genelleme sınırları yeterli mi? |
| K3 · Ortam | Tek RTX 3060 Laptop profili, zorunlu 4/4 kontrol ve 4070 tanısının ayrı tutulması uygun mu? |

## K4 · Gerçek protokol kararları

| Ekip üyesi | v0.7 kararı | İncelenen sürüm ve hash | Saat dilimli karar zamanı |
| --- | --- | --- | --- |
| Hilal Ay | Araştırma çerçevesi ve ölçüt sırası onaylandı (H6–H7). Tam metin kabulü ayrıca kaydedilecek. | v0.7 §§1, 3, 5 | — |
| Ceren | Kabul (tam metin: K1–K3; çekirdek/ek ayrımı, gövde uzunluğu farkı Δ = −2, birincil ölçüt word NLL + 5.000 tekrarlı bootstrap ve tek referans ortam RTX 3060 Laptop / 4070 ayrımı onaylandı) | v0.7 · `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1` | `2026-12-20T19:17:59+03:00` |

Her kişi kabul veya değişiklik isteğini kapsamıyla açıkça bildirir. Yalnız
gerçek karar ve zaman kaydedilir. Önceki tasarım görüşmeleri, kod katkısı,
örnek onayları veya GPU tercihi bu tabloya protokol kabulü olarak aktarılmaz.
İki açık kabul aynı metne bağlandığında B ve D5 için bilimsel karar
belgelenebilir. Bir değişiklik talebi varsa önce ilgili madde çözümlenir.

## K5 ve uygulama sırası

1. Kabul edilen belgeyi ve iki kararı yürütme ayarına bağlayın. Şu an
   [çekirdek ayarları](../configs/controlled_experiment.v1.json) v0.6
   taslağını gösteriyor. Hazırlık denetiminin kodu 2. Eksik olanlar kabul
   durumu, belge hash'i, iki karar, dondurulmuş sürüm ve manifest hash'idir.
2. [İş planındaki](project_plan.md) E6 adımını her küme için ayrı kaydedin.
   Ek kümenin çalıştırıcısı ayrıca uygulanıp doğrulanmalıdır.
3. İlgili sürüm hazır olduğunda aynı koşuda özgün toleranslarla 4/4 referansı
   geçmeden hiçbir aday ölçülmez. Her iki veri kümesi halen taslak adaydır.
   Bu form herhangi bir GitHub işini kapatmaz.
