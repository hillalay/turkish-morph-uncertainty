# Karakter uzunluğu ve token sayısı eşleştirilmiş ek veri

21 Aralık 2026 · `controlled_length_matched_supplement_v1` · **140/140 insan onayı** · [E6b sürümü donduruldu](../data/releases/protocol_v0.7/supplement/manifest.json)

[İnceleme paketi](../data/supplementary/controlled_length_matched_supplement_v1/review_packet.md) ·
[Karşılaştırmalar](../data/supplementary/controlled_length_matched_supplement_v1/matched_pairs.json) ·
[Üretim planı](../data/design/controlled_length_matched_supplement_v1.json) ·
[Doğrulama kaydı](validation/length_matched_supplement_2026-12-20.json)

## Araştırma sorusu ve kapsam

[Çekirdek veri](controlled_main_dataset.md) aynı kökteki çekimleri karşılaştırır.
180 karşıtlığın 170'inde ek sayısı yüksek hedef daha uzundur. Eşit uzunluklu
10 karşıtlığın tamamında token sayısı değişir. Bu nedenle aynı karakter ve
token sayısındaki hedefleri incelemek için ayrı bir veri kümesi hazırlandı.

Ek kümede her çiftin iki farklı kökü bulunur. İki hedefin karakter ve token
sayıları, sözcük türü ve bağlam içindeki prefix token kimlikleri eşittir.
Her çift iki bağlamda incelenir. Ölçüm metni yalnız `prefix + target` olur.
Hedefin ardından gelen cümle devamı insan incelemesine yardımcı olur.

| Kapsam | Çift | Kök | Bağlamlı karşıtlık | Kayıt | Aynı iç sınırı taşıyan çift |
| --- | ---: | ---: | ---: | ---: | ---: |
| İsim · N01–N18 | 18 | 36 | 36 | 72 | 0 |
| Fiil · V01–V17 | 17 | 34 | 34 | 68 | 7 |
| Toplam | 35 | 70 | 70 | 140 | 7 |

- İsimlerde çoğul ve yönelme durumu sabit kalır. `Noun+A3pl+Dat` ile
  `Noun+A3pl+P1sg+Dat` karşılaştırılır. Örneğin N01'de *listelere* ve
  *notlarıma* dokuzar karakter, ikişer tokendır.
- Fiillerde geçmiş zaman ve birinci tekil kişi sabit kalır.
  `Verb+Past+A1sg` ile `Verb+Neg+Past+A1sg` karşılaştırılır.
  Örneğin V11'de *seyrettim* ve *izlemedim* dokuzar karakter, ikişer tokendır.
- Tüm çiftlerde açık çekim eki sayısı 2'den 3'e çıkar. 1→2 adayları bu
  sürümün kapsamı dışındadır. Her kök yalnız bir çiftte bulunur.

## Veri sözleşmesi ve insan kararları

[Ayrı şema](../data/schema/dataset.length_matched.v1.schema.json) v1 örneğine ve v2'nin tokenizasyon
alanına referans verir. [Üretici](../scripts/build_length_matched_supplement.py) gerçek Zeyrek 0.1.3
çıktılarından tek bir lemma, POS ve morfem yolu seçer. Yüzey segmentleri ile
token kimliklerini incelemedeki değerlerle karşılaştırır. Tam kanıt, alternatif
çözümlemeler ve seçili indeks saklanır. Örneğin V12'de *yıkamadım* için
`yıka+ma+dı+m` seçilir. `yık+ama+dı+m` yetersizlik okuması da korunur.

| [Sürüm dizinindeki](../data/supplementary/controlled_length_matched_supplement_v1/) dosya | İçerik |
| --- | --- |
| `dataset.jsonl` | 140 örnek, gerçek kök kimlikleri, tasarım, karakter uzunlukları, token kimlikleri ve konumları |
| `matched_pairs.json` | 35 çiftin iki bağlamdaki 70 yönlü karşılaştırması, üyeler, eşleşme bilgileri ve inceleme durumu |
| `analyses.jsonl` | Zeyrek'in her örnek için ürettiği tüm analizler ve iç örneğin hash'i |
| `summary.json` | Kapsam, ek ve uzunluk dağılımları, iç sınır ve insan onayı sayıları |
| `review.json` | Tam kayıt hash'lerine ve kanonik karşılaştırma manifestine bağlı 140 karar |
| `review_packet.md` | İki bağlamda tüm cümleler, seçili ve alternatif analizler, token kimlikleri ve sınırlar |
| `metadata.json` | LF ile hesaplanmış kaynak hash'leri, paket sürümleri, sabit tokenizer kimliği ve ayarları |
| `sha256.json` | Diğer yedi dosyanın gerçek baytları üzerinden SHA-256 değerleri |

`matched_pair_id` iki bağlamı bağlar. Örneğin `N01-a` ve `N01-b` ayrı
`comparison_id` değerleridir. `lm-n01-lower` ve `lm-n01-higher` iki farklı
`lemma_family_id` değeridir. Her bağlamda iki farklı örnek kimliği kullanılır.
Çekirdek verinin dört üyeli grupları ve çalıştırıcısı değiştirilmedi.

Hilal Ay her iki hedefi ve her iki bağlamı inceledikten sonra 35 çiftin
tamamını açıkça onayladı. [İnsan kararının kaynağı](../data/review_batches/controlled_length_matched_supplement_v1/decision.json)
kayıt zamanını, çift kimliklerini ve incelenen içeriklerin hash'lerini saklar.
Üretim sırasında yeni bir karar veya tarih oluşturulmaz. Plan, tam kayıtlar,
analiz kanıtı veya inceleme durumu eklenmeden önceki karşılaştırmalar değişirse
aktarım durur. `review.json` içindeki `groups_sha256` mevcut inceleme
doğrulayıcısının kullandığı `{"groups": matched_pairs}` nesnesinin kanonik
hash'idir. Bu hash ile dosyanın doğrudan bayt hash'i farklıdır.

## Çevrimdışı doğrulama

Sabit Nafie tokenizer önbelleği ve metadata'daki paket sürümleri gerekir.
İlk komut kayıtlı paketi salt okunur denetler. İkinci komut bağımsız üretim
için daha önce kullanılmamış bir dizin bekler. Model ağırlıkları yüklenmez.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.venv/Scripts/python.exe -B scripts/build_length_matched_supplement.py --check
.venv/Scripts/python.exe -B scripts/build_length_matched_supplement.py --output-dir .cache/supplement_rebuild
.venv/Scripts/python.exe -B scripts/build_length_matched_supplement.py --output-dir .cache/supplement_rebuild --check
```

## Yorum sınırları ve açık kararlar

Karakter sayısı NFC hedefteki Unicode kod noktalarını sayar. Ölçüm boşluğu
buna dahil değildir. İç sınır, ilk tokenın hedef içinde bittiği konumdur.
V03, V04, V08, V12, V14, V15 ve V17'de bu sınır da eşleşir. Diğer 28 çift
tasarımda kalır. İç sınır eşitliği duyarlılık analizinde kullanılabilir.

Üç ekli hedefin yüzey gövdesi 35 çiftin tamamında iki ekli hedefinkinden
iki karakter daha kısadır. Seçili çözümlemenin `stem_char_length` alanı
iki bağlamda da bu farkı verir. Kök, sözcük sıklığı, anlam, bağlama
uygunluk ve morfem kimliği de yorumları sınırlar. Token kimliklerinden sıklık
çıkarılmaz. `frequency_controlled=false`. Nedensel bir ek sayısı etkisi
iddia edilemez. Ortak prefix ilk-token dağılımını sabitler. İki tokenlı
hedeflerin ortalama entropy farkı, sayısal sapmalar dışında ikinci token
konumundaki entropy farkının yarısıdır. Token başına NLL de word NLL'nin
yarısıdır.

Kabul edilen yeniden örnekleme birimi çekirdekte kök ailesi, ek kümede
iki bağlamı ve iki kökü birlikte taşıyan tam eşleştirilmiş çifttir.
Her çiftin bağlam farkları önce kendi içinde ortalanmalı, sonra çiftler eşit
ağırlıkla ve POS ayrı tutularak özetlenmelidir. Eksik çiftler raporlanmalıdır.
İki kümenin satırları bağımsız gözlemler gibi toplanmaz. [Ayrı analiz kodu ve tasarım
sonuçları](cohort_analysis.md) hazırlandı. [Ek küme çalıştırıcısı](../scripts/run_supplementary_experiment.py)
[hazırlık denetiminden](experiment_preparation_v0.7.md) geçti.

[Kabul edilen v0.7](protocol_review.md) kapsamında word NLL ana ölçüttür.
[Dondurulan sekiz girdi](../data/releases/protocol_v0.7/supplement/inputs/)
`sha256.json` dosyasını da içerir. Tek referans ortamı RTX 3060 Laptop
tarihsel referans kontrolüne tabidir.
RTX 4070 sapması açıktır. Bu aşamada model ölçümü yapılmadı.
