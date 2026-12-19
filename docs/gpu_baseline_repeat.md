# RTX 4070 üzerinde baseline tekrar denemesi

Tarih: **13 Aralık 2026**. Durum: **CUDA hazır, tam tekrar üretimi doğrulanmadı**.
İlgili görev [İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3),
iş planındaki A4 maddesidir.

Ek tanı güncellemesi: **iki ayrı Python işleminde 40/40 yerel sonuç eşleşti**.
Eski arşivle karşılaştırma halen **0/40 tolerans içinde**. Bu ek çalışma,
ilk dört referans kapısında duran özgün deneyin başarılı sayılması değildir.

## Kurulum ve çalışan kontroller

Kullanıcı disk alanı açtıktan sonra kurulum öncesinde yaklaşık 21,1 GB boş alan
ölçüldü. PyTorch `2.14.1+cu126`, CUDA 12.6 ile kuruldu. RTX 4070 Laptop GPU
üzerinde gerçek tensor hesabı beklenen `14.0` sonucunu verdi. Kurulum sonrası
116 testin tamamı geçti; hata ve atlama yok, süre yaklaşık 9,72 saniye.
`pip check` bozuk bağımlılık bildirmedi. Kurulum ve model indirmesi sonrasında
yaklaşık 13,8 GiB boş disk alanı kaldı.

Model `nafie-ai/nafie-473M`; sabit model/tokenizer revizyonu
`20477766abe4ca9e5ef3ef8891164a346887bba8`. Yedi snapshot dosyasının tamamı,
mevcut yükleyicideki SHA-256 değerleriyle doğrulandı. Eksik, beklenmeyen veya
uyumsuz ağırlık yok. Model CUDA FP16, log-softmax FP32; batch size 1 ve
`leading_space_in_target_v1` ölçüm politikası korundu.

## Deney sonucu ve durma nedeni

İlk dört örneğin hizalaması ve v2 sonuç şeması geçerli; NLL değerleri sonlu.
Token sayıları ve değerlendirme yapılandırması eski deneyle eşleşiyor.
Ancak dört NLL sonucu da mevcut `math.isclose(abs_tol=1e-4, rel_tol=1e-5)`
karşılaştırmasını geçemedi:

| Hedef | Token | Eski word NLL | RTX 4070 word NLL | Fark, nat |
| --- | ---: | ---: | ---: | ---: |
| geldim | 1 | 5,288098 | 5,290704 | +0,002605 |
| geldik | 1 | 9,115247 | 9,117852 | +0,002605 |
| gelmedim | 2 | 7,936306 | 7,937591 | +0,001285 |
| gelmedik | 2 | 11,655056 | 11,652435 | −0,002621 |

Mevcut deney betiğinin ilk dört referans kapısı çalıştı: **4 hesaplama başarılı,
0 hesaplama hatası, 36 örnek denenmedi; deney durumu `error`**. Buradaki hata
modelin yüklenememesi değil, sayısal referans karşılaştırmasının geçmemesidir.
Tolerans ve eski referans değerleri değiştirilmedi. Dört örnekten genel pilot
istatistiği veya araştırma sonucu çıkarılmaz.

Sonuçlar ayrı [deney dizinine](../experiments/experiment_001_repeat_2026_12_13_rtx4070/experiment_report.md)
yazıldı. [Makine kaydı](validation/gpu_baseline_2026-12-13.json) durumu
`NEEDS_REVIEW` olarak tutar. Kaynak kodu, veri, sonuçlar, testler ve eski deney
arşivini kapsayan **57 mevcut dosyanın** deneme öncesi/sonrası bayt özetleri aynı.
İlk [CPU kontrol kaydı](validation/baseline_check_2026-12-13.json) tarihsel kanıt
olarak korundu.

## Sayısal tanı kontrolü

Aynı modelin yeniden yüklenmesiyle ilk dört örnek varsayılan ayarlarda tekrar
hesaplandı: bu makinedeki ilk denemeye göre word NLL farkı **4/4 için sıfır**.
Bu, yalnız bu dört örneğin iki çalıştırması için gözlemdir; genel deterministik
çalışma garantisi değildir.

Ayrı bir tanı koşulunda `torch.nn.attention.sdpa_kernel(SDPBackend.MATH)` ile
attention'ın math uygulaması kullanıldı. Dört değer değişti, fakat eski
referans karşılaştırması yine **0/4** oldu. Bu koşul tamamlanmış yeni bir
baseline sayılmaz ve varsayılan model/ölçüm koduna uygulanmadı. Tam değerler
[tanı JSON'unda](validation/gpu_numerics_diagnostic_2026-12-13.json) kayıtlıdır.

### Genişletilmiş kernel tanısı

[Tekrar çalıştırılabilir tanı betiği](../scripts/diagnose_baseline_numerics.py)
ile altı koşul incelendi. Bu çalışma yalnız ilk dört referans içindir; 40
örneklik baseline kabulünü değiştirmez. [Tam kayıt](../experiments/baseline_numerics_2026_12_13_rtx4070/diagnostic.json)
PyTorch derlemesini, ortamı, ayarları, bütün metrikleri ve dosya özetlerini içerir.

| Koşul | Sonuç | Eski referans toleransı |
| --- | --- | --- |
| Varsayılan A ve B | İki çalıştırmanın dört sonuç yükü tam eşit | İkisinde de 0/4 |
| Yalnız math SDPA | Hesaplandı; NLL değişti | 0/4 |
| Yalnız efficient SDPA | Varsayılanla aynı NLL değerleri | 0/4 |
| Yalnız cuDNN SDPA | Uygun kernel yok; hesaplama yapılmadı | Değerlendirilemez |
| FP16 GEMM düşük hassasiyetli indirgeme kapalı | Varsayılanla aynı NLL değerleri | 0/4 |

CPU operator izi, varsayılan koşulda
`aten::_scaled_dot_product_efficient_attention` ve
`aten::_efficient_attention_forward` çağrılarını gösterdi. Bu bir hız ölçümü
değildir. cuDNN koşulunun `No available kernel` hatası tanı kaydında korunur;
başarılı bir deney gibi sayılmaz. İzlenen mevcut kaynak ve arşiv dosyaları
değişmedi; işlem sonundaki indirgeme ayarı eski değerine döndürüldü.

Hilal'in RTX 3060 ortamında aynı tanı betiğinin çıktısıyla karşılaştırma henüz
yapılmadı. Şu kanıt, tek başına GPU mimarisini veya bir kernel'i kök neden olarak
seçmeye yetmez. Tekrarlanabilir komut, her makinede kullanılmamış bir dizinle:

```powershell
.venv/Scripts/python.exe -B scripts/diagnose_baseline_numerics.py --output-dir experiments/baseline_numerics_new
```

Betiğin dizin üzerine yazmama, CUDA yokken model yüklememe ve beklenmedik hata
sonrasında işlem geneli indirgeme ayarını geri yükleme davranışları ayrıca test
edilir. Sentetik güvenlik testleri gerçek model ölçümlerinden ayrıdır.

PyTorch, farklı platformlarda bit düzeyinde aynı kayan noktalı sonuçları garanti
etmez; SDPA uygulamaları da seçilen kernel nedeniyle farklı sonuçlar üretebilir.
Bu genel bilgi, burada gözlenen farkın kesin nedenini kanıtlamaz.
Kaynaklar: [PyTorch 2.14 sayısal doğruluk notları](https://docs.pytorch.org/docs/2.14/notes/numerical_accuracy.html),
[SDPA belgesi](https://docs.pytorch.org/docs/2.14/generated/torch.nn.functional.scaled_dot_product_attention.html).

Eski RTX 3060 ile yeni RTX 4070 ortamlarının kernel/hesaplama ayrıntıları henüz
eşleştirilmedi. **Farkın kök nedeni açık**; yalnız GPU mimarisine bağlanamaz.
Sonraki teknik iş, bu ayrıntıları kaydetmek ve karşılaştırmaktır. Gerekirse yeni
hesaplama profili, ana deneyden önce gerekçeli ve sürümlü olarak değerlendirilir;
eski arşivin kabul eşiği bu denemenin sonucuna göre genişletilmez.

## Tekrar komutu

Kurulu CUDA ortamı ve doğrulanmış yerel model önbelleğiyle, kullanılmamış yeni
bir çıktı dizini seçin:

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_HOME = Join-Path (Get-Location) '.cache/huggingface'
$env:HF_MODULES_CACHE = Join-Path (Get-Location) '.cache/huggingface/modules'
.venv/Scripts/python.exe -B scripts/run_morphology_baseline.py --output-dir experiments/experiment_001_repeat_new
```

Bu komut ilk dört referans kapısını korur ve mevcut dizinlerin üzerine yazmaz.
Tam tekrar üretimi ve A4 kabulü, bütün 40 kaydın doğrulanmasını gerektirir.

## 40 kayıtta iki ayrı süreçle farkın karakterizasyonu

İlk dört referansın başarısızlığı araştırıldıktan sonra, farkın bütün pilottaki
boyutunu görmek için ayrı bir **tanı** betiği kullanıldı. Özgün baseline betiği,
ilk dört referans kapısı ve arşiv dosyaları değiştirilmedi. Bu tanı kabul testini
geçmiş bir baseline olarak etiketlenmez.

[Karşılaştırma kaydı](../experiments/baseline_drift_2026_12_13_rtx4070/comparison.json),
[ilk çalıştırma](../experiments/baseline_drift_2026_12_13_rtx4070/run_a/metadata.json)
ve [ikinci çalıştırma](../experiments/baseline_drift_2026_12_13_rtx4070/run_b/metadata.json)
ayrı saklanır. Model her süreçte yeniden yüklendi; aynı revizyon, paketler,
ölçüm politikası ve varsayılan hesaplama ayarları kullanıldı.

| Kontrol | Sonuç |
| --- | --- |
| Başarılı ölçüm | Her süreçte 40/40 |
| İki yerel sonuç yükünün tam eşitliği | 40/40; JSONL SHA-256 değerleri de aynı |
| Kayıt içeriği, hedef, token sayısı, hizalama ve yapılandırma eşitliği | Arşiv ve iki yeni çalıştırmada 40/40 |
| Eski NLL toleransında eşleşen kayıt | 0/40 |
| Eski arşive göre en büyük mutlak word NLL farkı | 0,0171191692 nat; `morph-v1-023` |
| Mutlak word NLL farklarının ortalaması | 0,0038843406 nat |
| İşaretli farkların ortalaması | +0,0010640753 nat |

Ortalama farkın küçük olması tekil kayıtlardaki başarısız karşılaştırmaları
ortadan kaldırmaz. İki yerel çalıştırmanın eşleşmesi de farklı donanım/yazılım
koşullarında eşitlik garantisi değildir. Kök neden halen kesinleşmedi; bu tanı
farkın kapsamını ve bu makinedeki iki çalıştırmanın tekrarlanabilirliğini kaydeder.

Tekrar üretmek için üç komutu sırayla, kullanılmamış çıktı yollarıyla çalıştırın:

```powershell
.venv/Scripts/python.exe -B scripts/characterize_baseline_drift.py measure --output-dir experiments/drift_new/run_a
.venv/Scripts/python.exe -B scripts/characterize_baseline_drift.py measure --output-dir experiments/drift_new/run_b
.venv/Scripts/python.exe -B scripts/characterize_baseline_drift.py compare --run-a experiments/drift_new/run_a --run-b experiments/drift_new/run_b --output experiments/drift_new/comparison.json
```

Hilal'in RTX 3060 ortamında da aynı betikle iki tanı çalıştırması yapılırsa
arşivle uyum, varsayılan backend ayarları ve PyTorch derlemesi karşılaştırılabilir.
Bu çalıştırma henüz yapılmadı. Tanı betiği, eksik/yinelenmiş kimlikleri ve
çalıştırmalar arasındaki yapılandırma farklarını reddeder. Yeni testler, yerel
eşitliğin eski referans uyumu diye sayılmamasını ayrıca doğrular.

## 19 Aralık güncel ortam kontrolü

Python 3.13.3 ile onarılmış mevcut ortamda onaylı pilot gerçek RTX 4070 modeliyle
tekrar denendi. [Yeni raporda](../experiments/experiment_001_repeat_2026_12_19_rtx4070/experiment_report.md)
ilk dört ölçüm başarılı, eski referans karşılaştırması yine **0/4**; 36 örnek
denenmedi. En büyük mutlak word NLL farkı yaklaşık **0,002621174 nat**.
Tolerans ve eski arşiv değerleri değiştirilmedi. Yeni denemenin dört kaydındaki
NLL alanları 13 Aralık yerel tekrarındaki dört kayıtla tam eşleşti;
[makine kaydı](validation/paired_analysis_shared_review_2026-12-19.json).
Bu tekrar ana deney değildir ve farklı donanımdaki sapmanın nedenini kanıtlamaz.

Ana deney taslağı, eski NLL sonuçlarını 40/40 yeniden üreten RTX 3060 Laptop
GPU'yu varsayılan olarak seçer. Bu tercih, 4070'yi eski referans kapısından
geçmiş saymaz; ana çalıştırıcı aynı dört referansı yine kontrol edecektir.
