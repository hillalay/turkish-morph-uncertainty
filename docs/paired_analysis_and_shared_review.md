# Paylaşılan inceleme ve çift analizi

19 Aralık 2026. PR #13 main'e birleştirildi. Kullanıcı, kalan 240 adayın insan
incelemesini Ceren ve Hilal'in paylaşacağını belirtti. **Bu iş bölümü onay
verildiği anlamına gelmez: 0 onaylı, 240 bekleyen kayıt vardır.**

## Her kişiye 120 kayıt

[İnceleme paketi](../data/review_batches/controlled_v2_shared/review_packet.md)
30 kökün her birinde sekiz cümleyi, seçili morfem yolunu, alternatif analiz
sayısını ve hedef token sayısını bir arada gösterir. Cümle devamı yalnız
incelemeye yardımcıdır; ölçüm girdisine eklenmez.

| Kişi | Kök ailesi | İsim / fiil kaydı | Karar tablosu |
| --- | ---: | ---: | --- |
| Ceren | 15 | 64 / 56 | [ceren.csv](../data/review_batches/controlled_v2_shared/ceren.csv) |
| Hilal Ay | 15 | 56 / 64 | [hilal.csv](../data/review_batches/controlled_v2_shared/hilal.csv) |

Bir kökün iki bağlamdaki dört biçimi aynı kişidedir. Bölümleme birbirini
tekrarlamaz; iki tablo birlikte 240 kaydın tamamını kapsar. Kişi ataması
`assignment.json` içindedir; CSV'de inceleyen adı/tarihi otomatik doldurulmaz.

AI ön incelemesinde **24 kayıt** için dikkat notu hazırlandı: kamusal mekân
köklerindeki iyelikli biçimlerin bağlamda sahiplik/aidiyet doğallığı ve `sev`
kökünün ikinci bağlamındaki “şehirle ilk karşılaşma” ifadesi. Bunlar kesin hata
veya otomatik dışlama değildir. Diğer 216 kayıtta özel not olmaması da insan
incelemesinin tamamlandığı anlamına gelmez. Alternatiflerin teknik korunması
ile bağlamsal seçimin doğruluğu ayrı kontrol edilir. Henüz veri değiştirilmedi.

Tabloların kopyalarında yalnız `status`, `reviewer`, `reviewed_at`, `notes`
hücreleri doldurulur. Dosyayı UTF-8, virgül ayraçlı CSV olarak koruyun.
Onay/ret gerçek inceleyen ve saat dilimli tarih gerektirir;
ret gerekçesi yazılır. Sütunlar, kimlik, metin ve hash hücreleri korunur.

```powershell
Copy-Item data/review_batches/controlled_v2_shared/ceren.csv .cache/ceren_decisions.csv
Copy-Item data/review_batches/controlled_v2_shared/hilal.csv .cache/hilal_decisions.csv
# Her kişi kendi kopyasında gerçek kararlarını doldurduktan sonra:
.venv/Scripts/python.exe -B scripts/shared_controlled_review.py merge --csv .cache/ceren_decisions.csv
.venv/Scripts/python.exe -B scripts/shared_controlled_review.py merge --csv .cache/hilal_decisions.csv
```

Eksik diğer kişi satırları mevcut gerçek kararlarıyla korunur. Bir kararın
sessizce silinmesi/değişmesi, eski içerik hash'i ve yabancı/yinelenen kimlikler
reddedilir. Kopya hâlâ boşsa içe aktarma hiçbir onay üretmez. İnsan kararları
`data/main/controlled_v2_draft/review.json` dosyasına atomik yazılır.
Kaydedilen onay değiştirilmek istenirse önceki açık karar korunarak inceleme
kaydı ayrıca düzeltilmelidir; eski boş tablo bunun üzerine yazılamaz.

Teknik tekrar üretim:

```powershell
.venv/Scripts/python.exe -B scripts/shared_controlled_review.py prepare --check
```

## Metrik ve donanım önerisi

Teknik taslak v0.6'da ana hedefe duyarlı ölçüt **word NLL**, tamamlayıcı
ölçütler token başına NLL, ortalama predictive entropy ve target rank olarak
önerildi. İlk-token ve sonraki-token entropy ayrıca raporlanır. Aynı prefix'te
tek tokenlı hedefin entropy'si hedef biçimini ayıramadığı için entropy'yi tek
başına ana hedef-morfoloji puanı olarak kullanmak uygun değildir. Bu değişiklik
başlığı veya entropy analizini kaldırmaz; ölçütlerin yanıt verdiği soruları
ayırır. Öneri pilot tanılarından sonra, ana sonuçlar görülmeden yazıldı.
Ekip protokol kabulü hâlâ `draft` durumundadır; iki kişi adına kabul yazılmadı.

Varsayılan ana deney GPU'su, Experiment 002'nin 40/40 eski NLL eşleşmesini
sağladığı **RTX 3060 Laptop GPU** olarak seçildi. 19 Aralık'ta onaylı pilot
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

Çıktılar çift bazlı CSV, aile ortalamaları/eksikleri ve aralıklarını içeren JSON,
üç ana metrik için altı PNG/SVG dosyası ve izlenebilir analiz metadata'sıdır.
Yeni bir metrik veya grafik eklemek mevcut karşılaştırmanın bootstrap çekimlerini
değiştirmez. Eksik/hatalı deney de yalnız doğrulanmış ölçülmüş çiftleri ve açık
eksik kapsamı gösterebilir; bitmiş deney ile tam ölçüm aynı şey değildir.

Analiz, ortak inceleme ve sıkılaştırılan sonuç-tokenizasyon kontrolleri test
edildi. Test ölçümleri sentetiktir; 240 adayda yeni NLL/entropy sonucu üretilmedi.
Eski 40 örnek ve iki yayımlanmış pilot deneyi değişmedi.

**215 test başarılı; 0 hata/atlama.** Gerçek CLI ile paket yeniden üretimi,
taslak deney hazırlığı ve kopya veri üzerinde boş kısmi CSV içe aktarması
doğrulandı; 240 bekleyen karar değişmedi. 19 Aralık GPU tekrarının ilk dört
NLL alanı 13 Aralık yerel tekrarındaki dört kayıtla tam eşleşti; ikisi de eski
RTX 3060 referans toleransını geçemedi. Kök neden hâlâ açık.
[Makine kaydı](validation/paired_analysis_shared_review_2026-12-19.json).
