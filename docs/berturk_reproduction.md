# BERTurk ek deneylerini yeniden üretme

[Ek plan](berturk_addendum.md) · [İlk tahmin öncesi yerel kayıt](berturk_addendum.lock.json) · [Türkçe rapor](../results/analysis/experiment_007_model_comparison/report.md) · [Tek dosyalık HTML](../results/analysis/experiment_007_model_comparison/report.html)

Bu aşama arşivlenmiş 003 ve 004 sonuçlarından sonra eklendi. Yeni insan onayı, yeni veri veya Nafie çalıştırması gerektirmez. v0.7 dosyaları salt okunur girdilerdir.

| Deney | İçerik | Kayıt |
| --- | --- | --- |
| 005 | 240 ana hedef, 390 maske tahmini | [Ortam ve dosya özetleri](../experiments/experiment_005_berturk_core/run_001/metadata.json) |
| 006 | 140 ek hedef, 286 maske tahmini | [Ortam ve dosya özetleri](../experiments/experiment_006_berturk_supplement/run_001/metadata.json) |
| 007 | Ayrı kümelerde 36 karşılaştırmalı tahmin satırı | [Etki ve aralıklar](../experiments/experiment_007_model_comparison/run_001/effects.csv) · [Kimlikler ve özetler](../experiments/experiment_007_model_comparison/run_001/metadata.json) |

**Dosyalar.** 005 ve 006'da results.jsonl ile results.csv satırları sample_id üzerinden dondurulmuş dataset.jsonl girdilerine bağlanır. Konum dizileri soldan sağa sıralıdır. spans alanı ayırıcı boşluk hariç başlangıç dahil ve bitiş hariç karakter aralıklarını gösterir. ranks eşit logitlerde aynı sırayı verir. 007'de contexts dosyaları bağlam farklarını, units dosyaları iki bağlamın ortalamasını içerir. [Ek küme çift listesinde](../experiments/experiment_007_model_comparison/run_001/supplement_units.csv) common_equal_k sütunu iki modelde de eşleşen 32 çifti işaretler. N03, V06, V12 tam kümede kalır. Ana kümede bu sütun yalnız token sayısı filtresidir. Her modelde iki hedefin token sayısının kendi içinde eşitliği aranır. Arşivlenen F4 değerleri korunur.

**Yazılım.** Depo kökünde PowerShell kullanın. Arşiv ortamı Python 3.13.5, PyTorch 2.14.1+cu126, Transformers 5.22.1, tokenizers 0.23.3, safetensors 0.8.0, huggingface-hub 2.4.0, NumPy 2.5.4, jsonschema 4.26.0, Matplotlib 3.11.2 ve markdown-it-py 4.2.0 içerir. GPU ve sürücü bilgileri 005 ve 006 metadata dosyalarındadır. Ağırlıklar git arşivine dahil edilmez.

## Arşivden analiz

Aşağıdaki komutlar kullanılmayan bir çıktı dizini seçer. Mevcut dosyaların üzerine yazmaz. Bu adım GPU veya model indirmesi gerektirmez. Komutları aynı PowerShell oturumunda yürütün.

```powershell
$py = '.\.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:MPLCONFIGDIR = Join-Path (Get-Location) '.cache/matplotlib'
$work = '.cache/berturk-' + [guid]::NewGuid().ToString('N')
& $py -B -m scripts.analyze_berturk --output "$work/offline"
& $py -B -m scripts.report_berturk --output "$work/report"
& $py -B -m unittest -v tests.test_berturk tests.test_f4 tests.test_frozen_v07 tests.test_controlled_pairs tests.test_cohort_analysis
```

Rapor üreticisi doğrulanmış 007 arşivinden okur. Sayısal sonuçlar için effects.csv veya effects.json, makale için report.html, report.md, tables.tex ve 320 dpi PNG veya vektör SVG dosyalarını kullanın. LaTeX tabloları UTF-8 ve graphicx gerektirir. Statik yorumlar bu arşive özgüdür.

## Sabit revizyonla GPU tekrarı

Dört dosya yerelde mevcutsa indirme adımını atlayın. Yükleyici, yerel dosyaların SHA-256 özetlerini önceden sabitlenen değerlerle karşılaştırır. Eşleşmeyen veya eksik dosyada durur.

```powershell
$rev = 'b6e1de16c983e0f2c70664591ea3f22810072608'
$dir = ".cache/berturk-$rev"
New-Item -Path $dir -ItemType Directory -Force | Out-Null
foreach ($name in @('config.json','tokenizer_config.json','vocab.txt','model.safetensors')) {
    if (-not (Test-Path -LiteralPath "$dir/$name")) {
        curl.exe -fsSL --retry 3 "https://huggingface.co/dbmdz/bert-base-turkish-cased/resolve/$rev/$name" -o "$dir/$name"
        if ($LASTEXITCODE) { throw $name }
    }
}
$env:HF_HUB_OFFLINE = '1'
& $py -B -m scripts.run_berturk --output-root "$work/replay"
& $py -B -m scripts.analyze_berturk --runs "$work/replay" --output "$work/replay/analysis"
& $py -B -m scripts.verify_berturk --replay "$work/replay" --destination "$work/audit.json"
```

Son adım ilk çalıştırmayla aynı çalışma ortamını ve sonuç dosyalarında bayt düzeyinde eşitliği arar. Başka donanımda sayısal sapma olabilir. Zaman damgası veya çıktı yolu taşıyan metadata dosyaları bayt karşılaştırmasına girmez. Ek geçişte FP32 logitler üzerinden FP64 logsumexp ve entropi hesaplanır. [Denetim kaydı](../results/analysis/experiment_007_model_comparison/verification.json) 10 dosyanın birebir eşleşmesini ve 676 konumdaki sayısal sapma üst sınırlarını belgeler. CPU üzerindeki yapay testte 32.000 neredeyse eşit logit, FP32 log-softmax normalizasyonunda yaklaşık 10⁻⁵ sapma üretti. Bu yüzden yapay test normalizasyon ve entropi toplama hatalarını ayrı kontrol eder. GPU arşivinde en büyük entropi farkı 1,24 × 10⁻⁶ natın altındadır.
