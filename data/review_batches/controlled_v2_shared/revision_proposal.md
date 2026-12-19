# Ret kararları için düzeltme önerisi

Durum: Sokak/köy değişiklikleri AI önerisidir; henüz kabul edilmedi.
Ceren aşağıdaki dört yeni sev cümlesini sohbet üzerinden uygun buldu.
Hilal incelemesi bekleniyor. PR #15 içindeki özgün 233 onay ve 7 ret korunur.

## Hazırlanan ayrı aday sürüm

`data/main/controlled_v2_sev_revision/` yalnız sev grubunun ilk bağlamını değiştirir.
Plan: `data/design/controlled_main_plan.sev_revision.v1.json`.
Kararlar ve aktarım kanıtı: `data/review_batches/controlled_v2_sev_revision/`.
Yeni durumda 237 onay ve 3 ret vardır; veri dondurulmadı.
Değişmeyen 236 kaydın tam içeriği yalnız dataset_version hariç karşılaştırıldı;
eski kararları, inceleyenleri ve tarihleri korundu. Dört yeni bağlam için Ceren'in
bu sohbetteki onayı kaydedildi. Tokenizer ve morfolojik analiz yeniden çalıştırıldı;
model çıkarımı yapılmadı. Eski veri ve eski karar tablosu değiştirilmedi.

Doğrulama:

```powershell
.\.venv\Scripts\python.exe scripts/build_controlled_dataset.py --plan data/design/controlled_main_plan.sev_revision.v1.json --output-dir data/main/controlled_v2_sev_revision --check
```

## Sokak ve köy aileleri

Öneri: `sokak` yerine `dükkan`, `köy` yerine `çiftlik` kökünü değerlendirin.
Sahiplik yorumunu belirginleştirmek amaçlanır. Yeni köklerin yazımı, Zeyrek
analizleri ve tokenizer çıktıları ayrıca doğrulanmalıdır; henüz doğrulanmadı.
Her kökün iki bağlamdaki dört biçimi birlikte değişir: toplam 16 yeni örnek.
Yeni biçimlerin ek sayıları 1/2/2/3 olarak kalacak şekilde tasarlanır.

| Yeni aile | Dört hedef biçim | Bağlam 1 | Bağlam 2 |
| --- | --- | --- | --- |
| dükkan | dükkana / dükkanlara / dükkanıma / dükkanlarıma | Sabah erkenden **hedef** gittim. | Bir süre sonra **hedef** ulaştım. |
| çiftlik | çiftliğe / çiftliklere / çiftliğime / çiftliklerime | Sabah erkenden **hedef** gittim. | Bir süre sonra **hedef** ulaştım. |

Kök değiştirmek tek seçenek değildir. Hilal mevcut sokak/köy örneklerini
doğal bulabilir veya ortak bağlam önerebilir. Çoğul hedef, aynı anda birden
fazla konumda bulunmayı gerektirmez; ret gerekçeleri evrensel dilbilgisi
hatası olarak sunulmamalıdır. Yeni kökler de çoklu yere ulaşma konusundaki
itirazı tek başına çözmez; yeni cümleler insan tarafından değerlendirilmelidir.

## Sev ailesinin ilk bağlamı

Önerilen ortak bağlam: `Deneyince bu oyunu ` + hedef + `.`

1. Deneyince bu oyunu **sevdi**.
2. Deneyince bu oyunu **sevdim**.
3. Deneyince bu oyunu **sevmedi**.
4. Deneyince bu oyunu **sevmedim**.

Bu öneride hedefler ve ek sayıları korunur; yalnız ilk bağlamdaki dört
örneğin prefix alanı değişir. `severdi` biçimine geçmek zaman/görünüş ve
ek yapısını değiştireceği için aynı deney hücresinin doğrudan düzeltmesi değildir.

## Yeni sürüm hazırlama

- Önce iki araştırmacı önerilen cümleleri ve ortak doğallık ölçütünü değerlendirir.
- Öneri kabul edilirse mevcut plan ve aday sürümünün üzerine yazmadan yeni sürüm üretilir.
- Tüm öneriler kabul edilirse toplam 20 örnek değişir: 16 yeni kök örneği, 4 yeni bağlam örneği. Şu anda yalnız 4 yeni bağlam uygulandı.
- Analiz, token hizalaması, kapsam ve örnek kimlik/provenans bağları yeniden doğrulanır.
- Değişen örneklerin eski onayları taşınmaz; yeni insan incelemesi beklenir.
- Diğer 220 örneğin kararları yalnız içerikleri değişmediyse korunabilir.
- Veri dondurma ve ana deney bundan sonra, protokol ve GPU koşulları da sağlanınca yapılır.
