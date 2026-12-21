# Protokol v0.7 inceleme kaydı

**21 Aralık 2026 · v0.7 resmen kabul edildi · 2/2**

Hilal Ay ve Ceren aynı tam metni onayladı. K1–K4 tamamlandı.

[Kabul edilen metin](research_protocol_v0.7.md) · [Karar kaydı](protocol_decisions_v0.7.md) ·
[Tarihsel v0.6](research_protocol.md) · [İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3)

Kabul edilen kopyanın SHA-256 değeri (UTF-8, LF)
`30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1`

Her iki kabul de bu özete bağlıdır. Belgedeki “taslak” ibaresi inceleme
anındaki durumu gösterir. Belgeyi aynen korumak için nihai durum burada
kaydedildi. Metin değişirse bu kabuller yeni sürüme taşınmaz.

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

## İncelemenin kapsamı

**Türkçede çekimsel morfolojik yapı karmaşıklaştıkça sabit bir dil modelinin tahmin davranışı ve belirsizliği nasıl değişmektedir?**

İki araştırmacı RQ1–RQ4 çerçevesini ve ölçüt sırasını onayladı. Altı çekirdek
alt grubunun sözcük NLL farkları ayrı verilir. Ek kümenin isim ve fiil
çiftleri de ayrı özetlenir. İki kabul de aşağıdaki K1–K3 maddelerinin
tamamını ve istatistiksel ayrıntıları kapsar.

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
| Hilal Ay | Kabul (tam metin, K1–K3). Araştırma soruları, deney tasarımı, iki veri kümesinin rolleri, ölçüt hiyerarşisi, istatistiksel yöntem ve tek referans ortamı RTX 3060 Laptop dahil. | v0.7 · `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1` | `2026-12-21T18:06:55+03:00` |
| Ceren | Kabul (tam metin: K1–K3; çekirdek/ek ayrımı, gövde uzunluğu farkı Δ = −2, birincil ölçüt word NLL + 5.000 tekrarlı bootstrap ve tek referans ortam RTX 3060 Laptop / 4070 ayrımı onaylandı) | v0.7 · `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1` | `2026-12-20T19:17:59+03:00` |

### Hilal Ay’ın yazılı kabulü

Hilal Ay’ın doğrudan ilettiği nihai karar için tabloda saat dilimli kayıt
zamanı kullanıldı. Önceki H6–H7 kararları kendi kapsamlarıyla korunuyor.

> Research Protocol v0.7'nin tamamını, aşağıdaki SHA-256 hash ile tanımlanan sürüm üzerinden nihai olarak kabul ediyorum.
>
> SHA-256:
> `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1`
>
> Araştırma soruları, deney tasarımı, veri setlerinin rolleri, ölçüt hiyerarşisi, istatistiksel analiz yöntemi ve RTX 3060 Laptop'ın tek referans ortamı olarak belirlenmesi dahil protokolün tamamını onaylıyorum.

### Ceren’in yazılı kabulü

K4’teki karar ve karar zamanı [ilk kayıtta](https://github.com/hillalay/turkish-morph-uncertainty/commit/a857f16db3123655185f8b2b745a4f5dddecbd5d)
yer alıyor. Ceren’in iletilen mesajı `2026-12-21T18:04:00+03:00` tarihinde
bu kararın dayanağı olarak aynen kayda eklendi. Mesajın gönderim zamanı
ayrıca bildirilmedi.

> Protokol v0.7'yi inceledim. Çekirdek ve ek kümenin ayrı soruları yanıtlaması, gövde uzunluğu farkının (Δ = −2) açıkça belirtilmesi, birincil ölçüt olarak word NLL + 5.000 tekrarlı bootstrap seçimi ve tek referans ortam olarak RTX 3060 Laptop'un (4070'in sapma nedeniyle ana ölçümden ayrılması) belirlenmesi benim açımdan uygun. Benim adıma nihai protokol kabulünü işleyip hash'i alabiliriz.

## K5 · Dondurulan veri sürümleri

21 Aralık 2026’da iki ayrı sürüm yukarıdaki v0.7 hash’ine bağlandı.
[Dondurma öncesi kayıt](validation/protocol_v0.7_pre_freeze_2026-12-21.json)
ile [bağımsız doğrulama](validation/protocol_v0.7_freeze_2026-12-21.json)
tüm girdilerde eşleşti.

| Adım | Dondurulan sürüm | Girdi | İnsan onayı | Karşılaştırma |
| --- | --- | ---: | ---: | --- |
| E6a | [core-v0.7-fc1b4aca0402](../data/releases/protocol_v0.7/core/manifest.json) | 7 | 240/240 | 180 yönlü karşıtlık |
| E6b | [supplement-v0.7-99c3dc203ccc](../data/releases/protocol_v0.7/supplement/manifest.json) | 8 | 140/140 | 70 bağlamlı karşılaştırma |

Her sürümün `inputs/` dizini onaylanmış dosyaların birebir kopyasıdır.
Eski taslak etiketleri korunur. Sürüm durumunu `manifest.json` belirler.
`input_sha256` her dosyanın baytlarını, `manifest_sha256` bu eşlemenin
kanonik JSON gösterimini doğrular. Manifest dosyasının kendi SHA-256 değeri
doğrulama kaydında ve testte sabittir. `pending.csv` tarihsel kanıttır.
Güncel kararlar `review.json` içindedir.

Yerel kopyalar salt okunurdur. Git bu niteliği yeni çalışma dizinlerine taşımaz.
Her kullanım öncesi depo kökünde aşağıdaki denetimi çalıştırın. Uyuşmazlıkta
durun. Değişiklikler için yeni sürüm ve ayrı doğrulama gerekir.

```powershell
python -B -m unittest discover -s tests -p test_frozen_v07.py -v
```

## Deney hazırlığı

[Çekirdek ve ek küme ayarları](experiment_preparation_v0.7.md) iki kabule
ve ilgili dondurulmuş sürüme bağlandı. RTX 3060 Laptop üzerinde yalnızca
dört tarihsel pilot girdisi puanlandı. Her gerçek koşuda 4/4 geçiş yeniden
zorunludur. Bu form herhangi bir GitHub işini kapatmaz.
