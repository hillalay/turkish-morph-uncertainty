# İki kümenin ayrı eşleştirilmiş analizleri

Bu sayfadaki sayılar **tasarımı** betimler. İki adayın da insan incelemesi
tamamlandı. [E6a ve E6b](protocol_review.md) ayrı donduruldu. Bu aşamada model ölçümü,
etki tahmini veya deneysel güven aralığı yoktur.

| Tasarım | Bağımsız birim | Kayıt | Karşıtlık | Eşit karakter | Eşit token | İkisi de eşit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Çekirdek](../results/analysis/cohort_design_v1/controlled/paired_summary.json) | 30 kök ailesi | 240 | 180 | 10 | 88 | 0 |
| [Ek küme](../results/analysis/cohort_design_v1/supplementary/paired_summary.json) | 35 ayrık kök çifti | 140 | 70 | 70 | 70 | 70 |

Her fark **daha çok açık ek taşıyan biçim eksi daha az ek taşıyan biçim**
olarak hesaplanır. Karakter sayısı NFC biçimindeki hedefin Unicode kod
noktası sayısıdır. Ölçüme katılan baştaki boşluk dışarıda kalır. İç sınırlar,
son token hariç her tokenın bitişinden dilsel hedefin başlangıcı çıkarılarak
bulunur. Konum dizileri karşılaştırılır. İki hedef de tek tokenlıysa iç sınır
alanı CSV'de boş kalır (özette `neither`). Yalnız birinde sınır varsa
eşleşme yoktur. Token sayısının eşitliği sınırların eşitliğini gerektirmez.

## Çekirdek

[Karşıtlıklar](../results/analysis/cohort_design_v1/controlled/design_pairs.csv) ·
[Uzunluklar](../results/analysis/cohort_design_v1/controlled/target_lengths.png) ·
[Eşleşmeler](../results/analysis/cohort_design_v1/controlled/matching.png)

Aynı ailede karşılaştırılan 120 isim ve 60 fiil karşıtlığının 170'inde
daha çok ek taşıyan hedef daha uzundur. Karakter farkı 0, +2, +3 ve +4
olan karşıtlık sayıları sırasıyla 10, 120, 36 ve 14'tür. Eşit uzunluklu
10 karşıtlık beş isim ailesinin tekil iyelik karşılaştırmalarıdır.
Bunların tümünde token sayısı bir artar. Eşit token sayılı 88 karşıtlık
24 aileden gelir. 36 karşıtlık 1→1, 92 karşıtlık 1→2, 52 karşıtlık 2→2
geçişidir. İç sınır 22 karşıtlıkta eşleşir. Bu tasarımda aynı anda hem
uzunluğu hem token sayısını sabit tutan bir alt küme yoktur.

Ölçüm olduğunda her POS, karşıtlık türü, metrik ve token tabakasında önce
aile içindeki bağlam farkları ortalanır. Sonra aileler eşit ağırlık alır.
O tabakadaki planlı karşıtlıklardan biri eksikse aile ilgili özetten çıkarılır.
[Çekirdek yönteminin ayrıntıları](paired_analysis_and_shared_review.md)
geçerlidir. Karakter eşleşmesi bu aşamada betimsel olarak raporlanır.

## Ek küme

[Karşıtlıklar](../results/analysis/cohort_design_v1/supplementary/design_pairs.csv) ·
[Uzunluklar](../results/analysis/cohort_design_v1/supplementary/target_lengths.png) ·
[Eşleşmeler](../results/analysis/cohort_design_v1/supplementary/matching.png)

[Manifestteki](../data/supplementary/controlled_length_matched_supplement_v1/matched_pairs.json)
18 isim çifti çoğul iyeliği, 17 fiil çifti birinci tekil kişide olumsuzluğu
karşılaştırır. Geçiş her zaman 2→3 ektir. Her iki bağlamda da iç sınırı
eşleşen yedi çiftin tamamı fiildir. Bu özellik yüzünden dışlanan çift yoktur.
Gerçek kök aileleri ayrı kalır. Farklı köklerin sıklığı, anlamı, uzunluğu,
bağlama uygunluğu ve eklerin kimliği sonuçları etkileyebilir. Eşleşme,
ek sayısının nedensel etkisini belirlemez.

Her çift için iki farklı ortak bağlam ve her iki biçim zorunludur. Eksik
veya tutarsız tasarım analizi durdurur. Ölçümde ise her metrik için
`(fark_a + fark_b) / 2` hesaplanır. Bağlamlardan biri ölçülemediyse
o metrikte çiftin tamamı dışlanır. Kimlik ve nedenler
`excluded_incomplete_pairs` içinde, iki örneğin durumu CSV'de görünür.
İsimler ve fiiller ayrı özetlenir. Çift ortalamaları eşit ağırlık alır.

**Geçici öneri** olarak, her tekrarda tam çift sayısı kadar çift kimliği
yerine koyarak çekilir. Bir kimlik iki bağlamı da içeren aynı ortalamayı
taşır. Çiftler sıralanır ve her POS/metrik için aynı başlangıç değeriyle
çekim başlatılır. Varsayılan 5.000 tekrar ve `20261213` tohumu ile %95
aralık, ortalamaların %2,5 ve %97,5 yüzdelikleri arasında doğrusal
enterpolasyonla hesaplanır. İki tam çiftten azsa aralık verilmez.
Bağlamlar veya örnekler tek tek çekilmez. Otomatik anlamlılık testi yoktur.
Kümeler tek tahminde birleştirilmez.

## Ölçütler ve yorum

Word NLL birincil ölçüt adayıdır. Token başına NLL, öngörü dağılımının
entropisi ve gerçek tokenın ortalama sırası tamamlayıcıdır. Ek kümede tüm
hedefler iki tokenlıdır. Token başına NLL, word NLL'nin yarısıdır.
Bu iki ölçüt aynı bulgunun bağımsız doğrulamaları sayılamaz.

Ortak önek ilk token için aynı dağılımı verir. İlk konum farkı sıfıra
zorlanmaz. `shared_prefix_entropy` sıfırdan farklı her değeri ve en büyük
mutlak sapmayı gösterir. İlk token ile sonraki tokenların ortalaması ayrı
raporlanır. Tek tokenlı hedefte ikinci ölçüt tanımsızdır. İki tokenlı
eşleşmelerde ilk konum eşitse ortalama entropi farkı ikinci konumdaki
farkın yarısıdır. Entropi model dağılımındaki belirsizliği ölçer.
Doğruluk ya da dilbilgisellik puanı olarak yorumlanamaz.

## Çevrimdışı yeniden üretim

Depo kökünde analiz bağımlılıkları kurulu ortam ve yeni çıktı dizinleri kullanın.

```powershell
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.cache/matplotlib'
.venv/Scripts/python.exe -B scripts/analyze_controlled_pairs.py --design-only --output-dir .cache/design-core
.venv/Scripts/python.exe -B scripts/analyze_supplementary_pairs.py --design-only --output-dir .cache/design-supplement
```

Her dizinde `design_pairs.csv` bağlam başına yönlü karşıtlıkları,
`paired_summary.json` benzersiz karşıtlık sayılarını ve betimsel istatistikleri
içerir. Hedef istatistiklerinde her örnek bir kez sayılır. Karşıtlıklar
metriklere açılmadan önce sayılır. `analysis_metadata.json` kaynak, girdi
ve üretilen dosyaların SHA-256 değerlerini taşır. Grafikler PNG ve SVG
biçimindedir. `--no-figures` çizimi kapatır.

İleride doğrulanmış ölçümler için ilgili komutta `--design-only` yerine
`--experiment-dir <deney-dizini>` kullanılır. Ek kümede geçici ayarlar
`--bootstrap-repetitions 5000 --seed 20261213 --confidence 0.95` ile
değiştirilebilir. Farklı ayarlar keşifsel olarak işaretlenir. Ölçümlü yol
ayrıca `pair_differences.csv`, birim ortalamaları, dışlamalar, aralıklar
ve üç metrik için birim dağılımı ile özet grafikleri üretir.

Her iki yol da ölçüm için sonlanmış deney kaydı, dondurulmuş girdi
manifesti, onaylı örnekler, v3 sonuçları, CSV/JSONL tutarlılığı ve dört
tarihsel referansın özgün toleransları geçmesini gerektirir. Ek kümenin
girdi manifesti sekiz dosyayı kapsar (`sha256.json` dahil). Onay kararı
inceleme sırasındaki girdilerle tekrar doğrulanır. Ek küme için bu biçimi
üreten ayrı bir deney çalıştırıcısı henüz yoktur. Testlerdeki sentetik
ölçümler yalnız geçici dizinlerde kullanılır.

[Protokol v0.7](research_protocol_v0.7.md) için iki araştırmacının kabulü,
ölçütler, analiz tercihleri, hesaplama ortamı ve ayrı veri dondurma
kararları bekleniyor. RTX 3060 Laptop tarihsel kontrolü geçmelidir.
RTX 4070 sapması açık kalmaktadır.

[Doğrulama kaydı](validation/cohort_analysis_2026-12-20.json) 246 testin
sonucunu, değişmeyen inceleme manifestlerini ve farklı bir Python hash
tohumuyla aynı baytları veren 14 dosyanın yeniden üretimini belgeler.
