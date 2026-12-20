# Kontrollü ana deney çalıştırıcısı — İP4 hazırlığı

20 Aralık 2026 · [#6](https://github.com/hillalay/turkish-morph-uncertainty/issues/6)

Taslak config [güncel 240 adaya](controlled_main_dataset.md) bağlı.
**240 onay, 0 bekleyen kayıt, 0 ret.** Gerçek ana deney çalıştırılmadı.
Örnek başına bir gerçek insan kararı yeterli. İki protokol kararı ayrıca gerekiyor.

## Hazır olan kod

[run_controlled_experiment.py](../scripts/run_controlled_experiment.py), eski
40 örneklik baseline betiğinden ayrıdır. Hilal'in `evaluate_sample`, v3 sonuç
sözleşmesi, snapshot doğrulayan model yükleyicisi, eski referans karşılaştırması
ve metadata yazıcısını kullanır. Eski kod/veri/deneyler değiştirilmedi.

Önce v2 adaylar gerçek Zeyrek/tokenizer ile yeniden doğrulanır. Grup manifesti,
inceleme kararları, kaynak/çıktı hash'leri ve paket sürümleri kontrol edilir.
Hazırlık modu model yüklemez, CUDA çıkarımı yapmaz ve deney dizini oluşturmaz.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.venv/Scripts/python.exe -B scripts/run_controlled_experiment.py
```

Varsayılan ayarlar [controlled_experiment.v1.json](../configs/controlled_experiment.v1.json)
dosyasındadır. Bu dosya özellikle **draft/candidate** bırakıldı; inceleyen
adları, onay tarihleri veya ortak kabul yazılmadı. Ayar hâlâ tarihsel v0.6
metnine bağlıdır. [V0.7 inceleme metni](research_protocol_v0.7.md) word NLL
ve RTX 3060 Laptop önerisini korur. [Karar kaydında](protocol_decisions_v0.7.md)
belirtilen kabullerden sonra yeni ayarda belge yolunu ve sürümü de güncelleyin.
Hazırlık kontrolü çıkış kodu `0` ile hazır, `2` ile bekleyen işler olduğunu,
`1` ile geçersiz girdi/çalışma hatasını bildirir. Bugünkü beklenen sonuç `2`'dir.

## Gerçek çalıştırma öncesinde gereken kayıtlar

1. [Veri incelemesi](controlled_main_dataset.md) tamamlandı. Güncel manifesti
   `--check --require-reviewed` ile doğrulayın. Aday değişirse önceki
   kararların geçerliliğini yeniden değerlendirin.
2. Protokolü ekipçe değerlendirin. Gerçek karar oluştuğunda config'te protokol
   sürümü, `status=accepted`, seçilen `primary_metric` ve iki farklı ekip
   üyesinin `reviewer`, saat dilimli `reviewed_at`, `decision=accepted`
   kayıtlarını girin. Bunlar teknik izin istemi değil, önceki protokolün
   gerçek araştırma kararlarının izidir. Bu araç kimse adına karar üretmez.
3. Kabul edilen protokol belgesinin UTF-8 LF ile normalize edilmiş SHA-256
   değerini `protocol.document_sha256` alanına yazın. Değişen belge eski
   kararla sessizce yürütülmez. Ana metrik seçimi NLL, token başına NLL veya
   ortalama entropy olabilir; diğer v3 metrikler de saklanır. Metrik seçimi
   yeni sonuçlara bakılarak sonradan değiştirilmemelidir.
4. `compute.allowed_gpu_names` alanına gerçekten seçilen GPU adını yazın.
   Model/tokenizer revizyonu, tek-dizi CUDA FP16/FP32 profili ve
   `historical_four_strict` politikası sabittir. Eski toleransları değiştiren
   veya referans kontrolünü atlayan seçenek yoktur.

Eksikler tamamlandıktan sonra yalnız **yeni** bir çalıştırma config'i yazılır:

```powershell
.venv/Scripts/python.exe -B scripts/run_controlled_experiment.py --config configs/controlled_experiment.v1.json --seal-to .cache/controlled_experiment.frozen.json
```

Bu işlem onay üretmez. Veri incelemeleri veya protokol kararları eksikse dosya
yazmadan durur; mevcut hedef dosyayı değiştirmez. Hazırsa yedi veri paketi
dosyasının gerçek bayt hash'lerini tek manifest kimliğine bağlar. Kaynak aday
dosyalarının tarihsel `draft` etiketleri ve kimlikleri yerinde değiştirilmez;
çalıştırma config'i hangi incelenmiş içeriğin dondurulduğunu belirtir.
İnceleme, veri veya grup dosyası sonradan değişirse bu manifest geçersizdir.

## Çıkarım ve eski referans kontrolü

```powershell
.venv/Scripts/python.exe -B scripts/run_controlled_experiment.py --config .cache/controlled_experiment.frozen.json --run --output-dir experiments/experiment_003_controlled_morphology
```

Bu komut bugün varsayılan taslak ayarla çalıştırılamaz. Hazır girdilerle:

- Yeni, özel bir deney dizini açılır; mevcut dizinin üstüne yazılmaz.
- CUDA ve seçilmiş GPU kontrol edilir; CPU'ya geçiş yapılmaz. Sabit snapshot
  mevcut yükleyiciyle doğrulanır. Çalışma zamanı tokenizer'ı bütün donmuş
  prefix/hedef ID'lerini yeniden üretmelidir.
- **Ana örneklerden önce** ilk dört tarihsel pilot örneği ölçülür. Kontrol
  sonuçları ayrı JSONL'ye yazılır. Değişmeyen `abs_tol=1e-4`, `rel_tol=1e-5`
  karşılaştırması geçmezse ana çıkarım başlamaz. Bilinen RTX 4070 sapmasının
  bu aşamada hâlâ durdurma nedeni olması beklenir; çözüldüğü iddia edilmez.
- Hedef NLL, entropy ve rank v3 olarak hesaplanır. Her satır, tam v2 adayın
  `controlled_record_sha256` değerine bağlanır; grup bilgileri kaybolmaz.
- Her kayıt veya açık hesaplama hatası diske hemen yazılır (`flush/fsync`).
  Kesinti halinde denenmemiş örneklerin kimlikleri metadata'da korunur.
- Kalıcı JSONL yeniden okunur; v3 şeması, sonuç kimliği, NLL/entropy koşulları,
  yinelenen/yabancı kimlikler, kayıt hash'leri ve CSV/JSONL eşitliği kontrol edilir.
  Deney sonunda girdi ve config hash'leri tekrar karşılaştırılır.

Çıktılar `metadata.json`, `reference_controls.jsonl`, `results.jsonl` ve
`results.csv` dosyalarıdır. Model yükleme aşamasında hata olursa referans
dosyası oluşmayabilir; metadata ve boş ana sonuç günlüğü bunu açıkça gösterir.
`results.csv` hücreleri kayıpsız JSON taşır. Sonuç zarfı v3 ölçüm nesnesini
değiştirmez; tasarımla bağlantıyı tam v2 kayıt hash'i sağlar.

## Doğrulama ve kalan kapsam

**19 Aralık çalıştırıcı sürümünde 196 test geçti.** Yeni 17 test, taslak girdide modelin
yüklenmemesi ve dizin oluşmaması, inceleme/manifest bağları, runtime tokenizer
eşitliği, v3 sonuç ve CSV bütünlüğü, eski referans başarısızlığında ana
çıkarımın başlamaması, örnek hatası, kesinti, CPU reddi ve girdi değişimini kapsar.

Çıkarım akışının testleri **sentetik CPU modeli** ve açıkça sahte test kararları
kullanır; proje verisine insan onayı yazmaz. Test fixture'ındaki başarılı
referans karşılaştırması gerçek RTX 4070 referans kabulü değildir. Gerçek
hazırlık kontrolü için [ilk taslağın](validation/controlled_experiment_2026-12-19.json)
ve [insan incelemesi tamamlanan adayın](validation/controlled_human_review_2026-12-20.json) kayıtları ayrıdır.

Ana sonuç ölçümü, kontrol alt kümesinin gerçek tekrarı, kök düzeyinde bağımlılığı
gözeten analiz/belirsizlik aralıkları ve ana deney grafikleri henüz yapılmadı.
Bu kodun tamamlanması #6'nın veya final proje raporunun tamamlanması değildir.
