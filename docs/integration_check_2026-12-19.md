# 19 Aralık 2026 — uzak çalışma ve yerel doğrulama

Hilal Ay'ın `main` üzerindeki PR #9–#10 çalışmaları yerel İP1 dalına alındı.
Uzak kaynak commit'i `5682302ca44a1a5ced5a1fd112de1118b85293d9`; önceki yerel
çalışma `329c255` yedek dalda korundu. Entropy/rank hattı, v3 sözleşme,
Experiment 002 ve pilot analizleri Hilal'in katkılarıdır. Bu kayıt yeni bir
GPU çıkarımı veya ekip protokol onayı değildir.

## Ortam ve kontroller

- Taşınmış Python kurulumu nedeniyle çalışmayan `.venv`, mevcut paketleri
  koruyarak Python **3.13.3** ile onarıldı. PyTorch **2.14.1+cu126** ve CUDA
  kullanılabilirliği korundu. `pip check` bağımlılık sorunu bildirmedi.
- Analiz extra'sı kuruldu: Matplotlib **3.11.2**. Ortam sürümleri ve test
  sonuçları [makine kaydındadır](validation/integration_2026-12-19.json).
- Birleşik takımda **162 test başarılı; hata, başarısızlık ve atlanan yok**.
  Önceki tarihli 116/119/123 ve Hilal'in 155 test kayıtları yeniden yazılmadı.
- `analyze_results.py` yeni `.cache/pilot_analysis_2026_12_19` dizininde 40
  başarılı, 0 hatalı, 0 denenmemiş örnek ve 40/40 NLL eşleşmesi doğruladı.
- `explore_results.py` aynı yeni dizinde 40 satırdan **27 çıktı dosyası**
  üretti; bunların 22'si 11 grafiğin PNG/SVG karşılıklarıdır. Model yüklenmedi.
- Manifestlerdeki **39 dosyanın SHA-256** değeri doğrulandı. Git checkout
  filtreleri `core.autocrlf=true` ve `false` için aynı kayıtlı baytları verdi.
  Arşivdeki betimsel istatistikler, korelasyonlar, prefix ve lemma tanıları
  bellekte yeniden hesaplanıp birebir karşılaştırıldı.
- Tarihsel `regression_138.json` içindeki Windows komutunun ters bölü işaretleri
  JSON kurallarına göre kaçırıldı. Tarihsel test sayısı ve sonuçlar korunmuştur.

## Satır sonları ve SHA-256

İlk test çalıştırması Windows `core.autocrlf=true` dönüşümünden dolayı arşiv
hash kontrollerinde durdu. Katı doğrulama doğru davrandı: hiçbir tolerans,
referans veya hash yeniden hesaplanıp arşive yazılmadı.

Manifestlerdeki gerçek baytlar iki türdür: pilot review JSON'u ile kayıtlı
SVG'ler **CRLF**; veri/analiz JSONL, CSV, JSON, rapor ve deney metadata'sı
**LF** kullanır. `.gitattributes` bu tarihsel farkı platformdan bağımsız
tanımlar. Çalışma kopyasındaki dönüşüm, yalnız eski manifestteki SHA-256 ile
eşleşen temsil doğrulandıktan sonra geri alındı. Veri ve iki yayımlanmış deneyin
Git içerikleri değişmedi.

Eski bir checkout'ta aynı hatayla karşılaşılırsa önce kişisel değişiklikleri
`git status` ile kontrol edin. **Aşağıdaki komut yalnız belirtilen arşivlerde
korunacak yerel değişiklik yoksa** uygulanır; bu yollardaki çalışma kopyasını
index'ten geri yazar. `.gitattributes` içeren commit checkout edilmiş olmalıdır:

```powershell
git status --short
git checkout-index --force -- data/pilot/morphology_pilot_dataset.jsonl data/pilot/morphology_pilot_analyses.jsonl data/pilot/morphology_pilot_review.json experiments/experiment_001_nafie_morphology/metadata.json experiments/experiment_001_nafie_morphology/results.jsonl experiments/experiment_001_nafie_morphology/results.csv experiments/experiment_002_nafie_morphology_uncertainty/metadata.json experiments/experiment_002_nafie_morphology_uncertainty/results.jsonl experiments/experiment_002_nafie_morphology_uncertainty/results.csv
```

Analiz arşivinde de dönüşüm varsa yalnız o dizinin izlenen dosyalarını aynı
şekilde yenileyin veya `.gitattributes` içeren sürümü yeni dizine clone edin.
Yeni clone'da ek düzeltme gerekmemelidir. Hash kontrolünü devre dışı bırakmayın.

## Güncel kalan işler ve arayüz kararı

İP2'nin uygulama ve pilot çıktıları hazırdır. #3 ve #4, protokolün iki kişilik
inceleme kararı, ana metrik/tasarım seçimi ve RTX 4070 referans/profil politikası
henüz kaydedilmediği için otomatik kapatılmadı. RTX 3060 Experiment 002'nin
başarılı olması farklı donanımdaki sapmanın nedenini kanıtlamaz.

Sonraki geliştirme #5 kapsamında sürümlü grup alanları, kök/bağlam karşıtlıkları
ve insan incelemesine sunulacak ana veri adaylarıdır. Ardından ana deney,
grup bağımlılığını gözeten analiz ve final raporu gelir. 240 kayıt bir tasarım
adayıdır; onaylanmış veri veya dersin zorunlu sayısı değildir.

**Arayüz ana teslim için gerekli değildir.** Mevcut rapor, tablolar ve grafikler
araştırma sonucunu sunar. İstenirse final raporundan sonra kayıtlı sonuçları
okuyan bir görüntüleyici eklenebilir; yeni zorunlu issue veya servis kurulmadı.
