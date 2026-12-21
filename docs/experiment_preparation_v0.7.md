# Protokol v0.7 için deney hazırlığı

21 Aralık 2026 · [Kabul ve sürümler](protocol_review.md) · [İş planı](project_plan.md)

**F0a, F0b ve F0c tamamlandı. F1 hazırlık koşusunda dört tarihsel kontrol geçti.**
Çekirdek ve ek kümeden hiçbir örnek puanlanmadı. Her gerçek koşuda dört kontrol
aynı yüklenmiş modelle yeniden geçmelidir.

## Girdiler ve iki ayrı çalıştırıcı

| Aşama | Sürüm ve ayar | Tasarım | Çıktı kökü |
| --- | --- | --- | --- |
| F0a | [E6a](../data/releases/protocol_v0.7/core/manifest.json) · [çekirdek ayarı](../configs/core_experiment.v0.7.json) | 240 onaylı örnek, 30 aile, 60 grup, 180 yönlü karşıtlık | `experiments/experiment_003_controlled_morphology/` |
| F0b | [E6b](../data/releases/protocol_v0.7/supplement/manifest.json) · [ek küme ayarı](../configs/supplement_experiment.v0.7.json) | 140 onaylı örnek, 35 ayrık çift, 70 bağlamlı karşılaştırma | `experiments/experiment_004_length_matched_supplement/` |

[Çekirdek](../scripts/run_core_experiment.py) mevcut v2 doğrulamasını kullanır.
[Ek küme](../scripts/run_supplementary_experiment.py) sekiz dosyayı denetler,
insan kararını onaylanan hash’lerle yeniden doğrular ve çiftlerin iki bağlamdaki
alt ve üst hedeflerini kimlikleriyle eşleştirir. [Ortak kod](../scripts/experiment_v07.py)
iki ayrı sürüm belgesinin dosya hash’lerini, her girdiyi, v0.7 kabulünü ve iki
araştırmacının kararlarını denetler. Koşu başına yeni dizin gerekir.
Ayar ve girdi hash’leri ölçüm öncesi ve sonrasında kontrol edilir.

Aşağıdaki ilk iki komut yalnızca girdi denetimi yapar. Üçüncü komut
[ortak çalışma ortamını](../scripts/runtime_v07.py) doğrular ve yalnızca
dört pilot girdisini ölçer. Ana ölçüm komutları bu hazırlığın kapsamı dışındadır.

```powershell
.venv/Scripts/python.exe -B scripts/run_core_experiment.py
.venv/Scripts/python.exe -B scripts/run_supplementary_experiment.py
.venv/Scripts/python.exe -B scripts/check_v07_references.py
```

## Ölçüt denetimi

[Protokol §4–6](research_protocol_v0.7.md), [v3 ölçüm kimliği](../src/turkish_llm_morphology/result_contract.py),
[puanlama](../src/turkish_llm_morphology/token_nll.py) ve [çift farkları](../scripts/paired_analysis.py)
için aynı tanımlar kullanılır.

- Hedefe önceki tek boşluk dahildir. Öğretmen zorlamasında hedef konumu
  `j` için `j−1` logitleri kullanılır. Özel token, dolgu, kırpma ve örnekleme yoktur.
- Birincil word NLL, gerçek hedef tokenlarının doğal log olasılıkları toplamının
  eksisidir. Token başına NLL bu değerin token sayısına bölümüdür.
- Entropi tüm 65.536 olasılık üzerinden nat cinsinden hesaplanır. İlk konum,
  sonraki konumların ortalaması ve tüm konumların ortalaması ayrı tutulur.
  Tek token için sonraki konum özeti tanımsızdır. Aynı ön bağlamdaki ilk
  entropi farkı tanı amacıyla saklanır.
- Hedef sırası, hedefin ham logitinden kesin büyük değerlerin sayısına bir
  eklenerek bulunur. Eşitlikte sıra ortaktır. Sözcük özeti token sıralarının ortalamasıdır.
- Fark, çok ekli eksi az ekli biçimdir. Ek kümede her iki hedef de iki token
  içerir. Token başına fark toplamın yarısıdır. İki kümenin tahminleri ayrıdır.
  Tam aile veya çift düzeyindeki bootstrap ölçüm sonrasında yapılır.

## F0c · Doğrulanan ortam

[Koşu kaydı](../experiments/protocol_v0.7_reference_checks/20261221T152913943040Z/metadata.json)
ile Experiment 002’nin ortak alanları eşleşti. Model ve hızlı tokenizer
`nafie-ai/nafie-473M` deposunun `20477766abe4ca9e5ef3ef8891164a346887bba8`
revizyonuna bağlıdır. Yedi dosyanın hash’i doğrulandı. Eksik veya uyumsuz
ağırlık yoktu. Tokenizer her iki kümede 380/380 kaydın ön bağlam ve hedef
kimliklerini, token sayılarını ve hizalamasını yeniden üretti.

- Windows 11, Python 3.13.5, RTX 3060 Laptop GPU, 6 GiB, sürücü 621.47,
  CUDA çalışma zamanı 12.6, cuDNN 91002, PyTorch 2.14.1+cu126,
  Transformers 5.22.1, tokenizers 0.23.3.
- `NafieForCausalLM`, 473.019.392 parametre, değerlendirme ve çıkarım modu,
  tek dizi, FP16 ağırlıklar ve logitler, FP32 log-softmax. Dört referansta
  `aten::_scaled_dot_product_efficient_attention` gözlendi.
- Tekrar üretilebilirlik için iki çalıştırıcıda PyTorch tohumu 0,
  deterministik algoritmalar ve deterministik cuDNN açık, cuDNN benchmark
  kapalı, `CUBLAS_WORKSPACE_CONFIG=:4096:8`. Bu ayarlar çalışma zamanı
  tercihleridir. Protokoldeki 20261213 tohumu bootstrap içindir.
  Eski arşiv bütün çekirdek ve belirlenimlilik ayarlarını kaydetmemiştir.

## F1 · Tarihsel referanslar

[İlk başlatmada](../experiments/protocol_v0.7_reference_checks/20261221T152826264078Z/metadata.json)
Transformers modül önbelleğine erişim engellendi. Hiçbir girdi ölçülmedi.
Proje içindeki doğrulanmış önbellek ilk tokenizer yüklemesinden önce seçildi.
[Yeni koşudaki dört ham kayıt](../experiments/protocol_v0.7_reference_checks/20261221T152913943040Z/reference_controls.jsonl)
ayrı dizinde saklanıyor. Kimlik, hedef, token sayısı ve geçerli v3 sonucu zorunlu.
İki NLL alanında ayrı ayrı `math.isclose(abs_tol=1e-4, rel_tol=1e-5)` uygulanır.
Δ gözlenen değer eksi tarihsel referanstır.

| Pilot kimliği | Hedef | Token | Beklenen word NLL | Δ word NLL | Beklenen NLL/token | Δ NLL/token |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| morph-v1-001 | geldim | 1 | 5.2880983353 | −3.389e−11 | 5.2880983353 | −3.389e−11 |
| morph-v1-002 | geldik | 1 | 9.1152467728 | −3.389e−11 | 9.1152467728 | −3.389e−11 |
| morph-v1-003 | gelmedim | 2 | 7.9363057613 | +3.728e−11 | 3.9681528807 | −3.136e−11 |
| morph-v1-004 | gelmedik | 2 | 11.6550559998 | −4.414e−11 | 5.8275279999 | −2.207e−11 |

[Referans komutu](../scripts/check_v07_references.py) ölçüm döngüsüne geçmez.
Bir referans başarısız olursa sıradaki girdi puanlanmaz. RTX 4070 sapması ayrı izlenir.

## Regresyon testleri

[Altı yeni test](../tests/test_experiment_v07.py) sürüm ve ayar bağlarını,
iki tasarımın sayılarını, hatalı çiftleri, sentetik logitlerde ölçütleri
ve referans hatasında durmayı doğruladı. Durdurma testi yalnızca bellekte
değiştirilen bir pilot kaydı kullanır.

Windows çalışma dizininde eski pilot arşivine bağlı üç test sınıfının
kurulumu, CRLF satır sonları nedeniyle hash denetiminde durdu. Git’in
`eol=lf` kuralına uymayan 13 tarihsel dosya ayrı bir test kopyasında
LF’ye çevrildi. Her dosyanın Git’teki baytlarla eşleştiği doğrulandı.
Güncel çalışma dosyalarını da içeren bu kopyada
`python -B -m unittest discover -s tests` ile 254 test geçti.
Özgün arşivlere ve iki dondurulmuş sürüme yazılmadı.
