# Başlangıç doğrulaması — İP1

Kontrol tarihi: **13 Aralık 2026**. İlgili issue:
[İP1 / #3](https://github.com/hillalay/turkish-morph-uncertainty/issues/3).
Makine tarafından okunabilir kayıtlar: [ilk CPU kontrolü](validation/baseline_check_2026-12-13.json)
ve [gerçek GPU tekrar denemesi](validation/gpu_baseline_2026-12-13.json).

## Sonuç ve sınır

Bu sayfa **13 Aralık kontrolünün tarihsel kaydıdır**. 19 Aralık'ta Python
kurulumunun taşınması nedeniyle `.venv` Python 3.13.3 ile onarıldı; kurulu
CUDA paketleri korundu ve analiz extra'sı kuruldu. Hilal'in v3 entropy/rank
hattı ile Experiment 002 artık main'de mevcut. Güncel test/analiz ve arşiv
bayt doğrulaması [19 Aralık kaydındadır](integration_check_2026-12-19.md).
Aşağıdaki 123 test ve 57 dosya karşılaştırması yalnız 13 Aralık'a aittir.

**Güncel test çalıştırması 123/123 başarılı; hata 0, atlanan 0.** İlk ortam
kontrolündeki 116 teste yedi tanı/karşılaştırma güvenliği testi eklendi.
[Güncel test kaydı](validation/issue3_drift_tests_2026-12-13.json) önceki kontrolü
yeniden etiketlemez. Mevcut 40 örneğin morfoloji/veri
kontrolleri, insan onayı manifesti ve kayıtlı baseline çıktılarının tutarlılığı
başarılıdır. `pip check` bozuk bağımlılık bildirmedi.

CUDA kurulumu tamamlandı ve doğrulanmış model RTX 4070 üzerinde çalıştırıldı.
İlk dört örnekte NLL hesaplaması başarılı, fakat eski referanslarla karşılaştırma
**0/4**: mutlak farklar yaklaşık **0,001285–0,002621 nat**. Bunlar mevcut
`abs_tol=1e-4`, `rel_tol=1e-5` toleransını aştığından deney otomatik durdu;
36 örnek denenmedi. **40 örneklik baseline tekrarı tamamlanmış değildir.**

Sonraki ayrı tanı çalışmasında iki yeni Python sürecinin her birinde 40 ölçüm
tamamlandı: yerel sonuçlar 40/40 aynı, eski arşiv toleransına uyan kayıt 0/40.
Bu tanı ilk deneyi başarılı saymaz; ayrıntıları ve ayrı komutları GPU raporundadır.

[Ayrıntılı GPU raporu](gpu_baseline_repeat.md) farkları ve tanı kontrolünü açıklar.
Hilal'in kaynak kodu, verileri ve eski deneyini kapsayan 57 dosyanın bayt özetleri
deneme öncesi/sonrası aynıdır. Bu kontrol tarihinde entropy uygulanmamıştı. A4 sayısal farkın
çözümü için açık kalır; İP1 ayrıca literatür ve protokol incelemesi gerektirir.

## Ortam envanteri

Proje için ayrı `.venv` oluşturuldu; temel Anaconda ortamına paket kurulmadı.

| Bileşen | Bu kontroldeki sürüm / durum |
| --- | --- |
| Python | 3.13.9 |
| İşletim sistemi | Windows 11, `10.0.26300` |
| GPU envanteri | NVIDIA GeForce RTX 4070 Laptop GPU, 8188 MiB VRAM |
| NVIDIA sürücüsü | 610.91 |
| PyTorch | **2.14.1+cu126**, CUDA 12.6; `torch.cuda.is_available()` true |
| Transformers | 5.22.1 |
| Tokenizers | 0.23.3 |
| Hugging Face Hub | 2.4.0 |
| Safetensors | 0.8.0 |
| Zeyrek / NLTK | 0.1.3 / 3.9.2 |
| jsonschema | 4.26.0 |

İlk CUDA kurulumu disk alanı yetersizliğinden tamamlanamadı; ilk test kontrolü
CPU PyTorch ile yapıldı. Bu tarihsel kontrolün JSON kaydı korunur. Kullanıcı
disk alanı açtıktan sonra kurulum öncesi yaklaşık 21,1 GB boş alan ölçüldü;
CUDA paketi `--no-cache-dir` ile kuruldu ve CPU paketi değiştirildi.
Yedi dosyalık sabit model snapshot'ının tamamı yüklemeden önce SHA-256 ile
doğrulandı. Gerçek CUDA tensor işlemi beklenen `14.0` sonucunu verdi.

## Çalıştırılan kontroller

| Kontrol | Sonuç |
| --- | --- |
| İlk CUDA ortamı unittest kontrolü | 116 test, 0 hata/başarısızlık, 0 atlama; yaklaşık 9,72 sn |
| Tanı güvenliği testleri dahil önceki unittest takımı | 119 test, 0 hata/başarısızlık, 0 atlama; yaklaşık 22,82 sn |
| Tam pilot fark karşılaştırması testleri dahil son unittest takımı | 123 test, 0 hata/başarısızlık, 0 atlama; yaklaşık 15,53 sn |
| Gerçek Zeyrek veri üretim kontrolü | 40/40 şema ve morfoloji geçerli; dosyalar yeniden yazılmadı |
| İnsan inceleme kabul kapısı | 40/40 kayıtlı onay geçerli; yeni insan onayı oluşturulmadı |
| Pilot veri CSV/JSONL karşılaştırması | Eşit |
| Kayıtlı baseline v2 sonuç doğrulaması | 40/40 geçerli |
| Örnek kimlikleri ve içerik hash'leri | 40/40 eşleşiyor, tekrar/eksik sonuç yok |
| Alternatif morfolojik analizler | 79 analiz korunuyor; sonuçlardaki veri alanları dataset ile eşit |
| Deney CSV/JSONL karşılaştırması | Eşit |
| Arşiv içindeki dört NLL referansı | 4/4 tutarlı; ilk CPU kontrolünde arşivden doğrulandı |
| GPU'da yeniden hesaplanan dört NLL referansı | 0/4 tolerans içinde; 4 hesaplama başarılı, kalan 36 denenmedi |
| Betimsel istatistikleri sonuçlardan tekrar hesaplama | Metadata ile eşleşiyor |
| Paket bağımlılıkları | `No broken requirements found.` |

Testler, geçici dosyaları repo içindeki `.cache/verification_tmp` altında
oluşturdu. Sentetik logits/model fixture'ları kullanan birim testleri ile gerçek
model denemesi ayrı kontrollerdir. Test gövdeleri değiştirilmedi.

## Dosya özetleri ve Windows satır sonları

Deney metadata'sındaki 11 dosya özeti incelendi: **1 dosya doğrudan bayt özetiyle,
10 dosya CRLF → LF normalizasyonundan sonra** arşiv özetiyle eşleşti. JSONL/CSV
içerikleri, onay manifestindeki kayıt hash'leri ve sonuç sayıları ayrıca doğrulandı.
Veri ve eski sonuç dosyaları bu kontrol için değiştirilmedi.

Dolayısıyla anlamsal/kayıt tutarlılığı geçerlidir; bu checkout için tüm ham bayt
özetlerinin arşivle birebir aynı olduğu söylenemez. Yeni deney kendi gerçek
girdi baytlarının hash'lerini kaydetmeli; önceki özetler değiştirilmemelidir.
Satır sonu politikasının kalıcı biçimde düzenlenmesi gerekirse arşivlenmiş karma
satır sonları dikkate alınmalı; topluca dönüştürme yapılmamalıdır.

## Tekrar çalıştırma

Temel kurulum mevcut README'dedir. Güncel CUDA ortamının ek paketleri:

```powershell
.venv/Scripts/python.exe -m pip install --no-cache-dir torch==2.14.1+cu126 --index-url https://download.pytorch.org/whl/cu126
.venv/Scripts/python.exe -m pip install --no-cache-dir transformers==5.22.1 tokenizers==0.23.3 huggingface-hub==2.4.0 safetensors==0.8.0
```

CUDA paketinin kaynağı [resmi PyTorch paket dizinidir](https://download.pytorch.org/whl/cu126/torch/).
Model çalıştırmak ayrıca doğrulanmış yerel snapshot gerektirir; deney komutu
[GPU tekrar raporundadır](gpu_baseline_repeat.md). Veri ve arşiv kontrolleri model
ağırlığı gerektirmeden çalıştırılabilir:

```powershell
.venv/Scripts/python.exe -B scripts/build_dataset.py --check --require-reviewed
.venv/Scripts/python.exe -B scripts/validate_dataset.py dataset data/pilot/morphology_pilot_dataset.jsonl --morphology
.venv/Scripts/python.exe -B scripts/check_baseline_artifacts.py
.venv/Scripts/python.exe -m pip check
```

Testlerin geçici dosyalarını aynı şekilde repo içinde tutmak için:

```powershell
$verificationTemp = Join-Path (Get-Location) '.cache/verification_tmp'
New-Item -ItemType Directory -Path $verificationTemp -Force | Out-Null
$env:TEMP = $verificationTemp
$env:TMP = $verificationTemp
.venv/Scripts/python.exe -B -m unittest discover -s tests -v
```

Arşiv denetim betiğinin varsayılan JSON raporu `.cache/baseline_artifact_audit.json`
altına yazılır. Kontrolün tarihli özeti bu belgeyle birlikte `docs/validation/`
altında saklanır. Betik şema veya dosya okuma hatasında başarısız olur; beklenmeyen
hash farkını yalnız satır sonu dönüşümü gibi kabul etmez.

## Sonraki işler

1. [Literatür ön taramasını](literature_review.md), doğrudan benzer Türkçe
   çalışmalarını da kapsayacak şekilde yöntem okumalarıyla tamamlamak.
2. [Protokol taslağındaki](research_protocol.md) metrik, grup ve analiz kararlarını
   iki ekip üyesiyle değerlendirmek. [Makale iskeleti](../paper/outline.md) açıldı.
3. GPU tekrarında toleransı aşan sayısal farkın nedenini netleştirmek; eski
   makinenin kernel/hesaplama ayarlarıyla karşılaştırmak. Tolerans ve arşiv
   referansları bu denemede değiştirilmedi.
4. Fark giderildiğinde baseline'ı yeni bir deney dizininde tamamlamak. Başarılı
   40 örnek ve karşılaştırma olmadan A4 tamamlandı işaretlenmeyecek.
