# Nafie morfoloji pilotunun çevrimdışı analizi

Repo kökünden çalıştırın.

```powershell
.\.venv\Scripts\python.exe -B scripts/analyze_results.py
```

Varsayılan girdiler Experiment 001 ve 002'nin sürümlenmiş JSONL, CSV ve metadata
dosyalarıdır. `--experiment-001`, `--experiment-002` ve `--output-dir` ile dizinler
belirtilebilir. Girdi sözleşmesi onaylı 40 örneklik morfoloji pilotuna bağlıdır.
Analiz model ağırlıklarına ve GPU'ya ihtiyaç duymaz.

Varsayılan çıktı dizini `results/analysis/experiment_002_nafie_morphology_uncertainty`.

- `analysis_dataset.csv` onaylı her örnek için bir satır içerir. Ölçülemeyen
  örneklerde ölçüm sütunları boş bırakılır. Tek tokenlı hedeflerde sonraki
  token entropy'si de boş bırakılır. `is_single_token` değerleri `true`,
  `false` veya boş olabilir. `word_char_length` hedefin Unicode kod noktası
  sayısıdır. Prefix metni sondaki boşlukla birlikte korunur.
- `descriptive_statistics.json` genel, POS, ek sayısı, token sayısı, lemma ve
  POS × ek sayısı gruplarını içerir. Her grup planlanan örnek ve geçerli
  ölçüm sayılarını gösterir. Metrik istatistikleri başarılı ölçümler üzerinden
  hesaplanır. POS × ek dağılımı tüm örnekleri ve her hücredeki geçerli ölçüm
  sayısını, prefix grupları da metni birebir aynı olan kayıtların kimliklerini
  verir. Metinsel prefix grubu, token ID'lerinin eşitliğine ilişkin bir
  doğrulama içermez.
- `validation.json` girdi ve deney sonuç dosyalarının doğrulanan SHA-256
  değerlerini, metadata dosyalarının hesaplanan özetini, şema ve config
  kimliklerini ve CSV/JSONL eşitliğini kaydeder. Başarısız örneklerin kimlik,
  durum ve hataları ile hiç denenmemiş örneklerin kimlikleri ayrı alanlardadır.
  Dört eski NLL alanı için her örneğin iki deneydeki değerleri ve tam eşitlik
  kararı saklanır. Başarılı ölçümün eksik olduğu çiftler için karar `null`
  ve toplu karşılığı `unavailable` olur.
- `regression_138.json` analiz değişikliklerinden önce temiz checkout üzerinde
  çalıştırılan regresyon paketinin commit ve test ağacı kimliğini saklar.
  Analiz komutu bu kaydı yeniden yazmaz.

Çeyreklikler sıralı, null olmayan değerler üzerinde kapsayıcı doğrusal
interpolasyonla hesaplanır. Sıfır tabanlı konum `(n-1) × p`, Q1 için
`p=0.25`, Q3 için `p=0.75`. IQR, Q3 ile Q1 arasındaki farktır. Örneklem
standart sapması `n-1` paydasını kullanır. Tek gözlemde Q1 ve Q3 gözlemin
kendisi, IQR sıfır, standart sapma null olur. Boş grupta sayı sıfır ve kalan
istatistikler null olur. Sonraki token entropy özetlerinde her uygun örnek
kendi sonraki token ortalamasıyla bir kez yer alır.

Aynı girdilerle yeniden çalıştırmak aynı analiz CSV ve JSON dosyalarını üretir.
Çıktılar kaynak deneylerden ayrı dizine yazılır.

## Keşifsel analiz ve grafikler

Grafik üretimi için `analysis` ekini bir kez kurun. Gruplama, CSV işlemleri
ve korelasyonlar Python standart kütüphanesiyle çalışır. Matplotlib, PNG ve
SVG çıktıları için kullanılır.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[analysis]"
```

Doğrulanmış analiz tablosundan bütün EDA çıktılarını tek komutla üretin.

```powershell
.\.venv\Scripts\python.exe -B scripts/explore_results.py
```

Çıktılar aynı analiz dizinine yazılır. `exploratory_analysis.md` özet
bulguları ve 11 grafiğin her iki biçimine bağlantıları içerir.
`analysis_metadata.json` giriş ve çıktı hash'lerini, kullanılan Python ve
grafik kütüphanesi sürümlerini ve kaynak deneyin config kimliğini kaydeder.
Agg arka ucu pencere açmadan çalışır. SVG, DejaVu Sans gliflerini vektör
yolları olarak içerir.

Korelasyon dosyaları genel, isim, fiil, tek token ve çok token grupları için
benzersiz değişken çiftlerini ve köşegenleri içerir. Pearson doğrusal
korelasyon katsayısı, Spearman eşit değerlere ortak ortalama sıra atanarak
hesaplanan sıra korelasyonudur. Bir çiftte eksik değer varsa, üçten az tam
gözlem varsa veya değişkenlerden biri sabitse katsayı null olur. Her satır
geçerli çift sayısını ve varsa nedeni taşır.

Prefix çıktısı birebir metin gruplarını, deneyin hizalama garantisinden
çıkarılan bağlam token ID eşitliğini ve ilk-token entropy karşılaştırmasını
ayrı alanlarda kaydeder. Lemma grupları aynı etiketli lemma altındaki farklı
çekimli biçimleri gösterir. İç içe gözlemlerin bağımlılığı ve küçük alt grup
sayıları, katsayıların yorumunu bu pilotla sınırlar.
