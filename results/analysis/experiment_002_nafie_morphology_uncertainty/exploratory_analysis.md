# Nafie morfoloji pilotu — keşifsel analiz

Katsayılar gözlem düzeyinde hesaplanan pilot özetleridir. Aynı prefix veya lemma içindeki bağımlılık, küçük alt gruplar ve POS, ek sayısı, sözcük uzunluğu ile token sayısının birlikte değişmesi, bulguların yorum alanını gözlenen örneklerle sınırlar.

## Ek sayısı ile ortalama predictive entropy

| Alt grup | Geçerli n | Pearson | Spearman |
| --- | ---: | ---: | ---: |
| Genel | 40 | 0.3447 | 0.3897 |
| İsim | 20 | 0.4306 | 0.5510 |
| Fiil | 20 | 0.0991 | 0.0516 |
| Tek token | 31 | 0.3580 | 0.4120 |
| Çok token | 9 | 0.5577 | 0.3601 |

Tüm çiftler, geçerli gözlem sayıları ve tanımsız değerlerin nedenleri [correlations.csv](correlations.csv) ve [correlations.json](correlations.json) dosyalarında yer alır.

## Prefix, çekimli biçimler ve token konumu

6 tekrarlanan metinsel prefix grubunun 6 tanesinde ilk-token entropy tam eşit. Sabit tokenizer ve doğrulanmış hizalamadan 6 grup için ortak bağlam token ID'leri çıkarılabilir. Arşiv, ham token ID dizileri yerine hizalama indisleri ve karakter aralıklarını taşır.
Tek tokenlı 31 hedefte mean ve first-token entropy uyuşmazlığı 0. Çok tokenlı 9 hedefte ilk entropy ortalaması 4.7053 nat, sonraki token entropy ortalaması 4.3902 nat.
10 lemma ailesi için çekimli biçimler ve ölçümleri [lemma_analysis.json](lemma_analysis.json) içinde yer alır. Prefix üyeleri ve grup ölçümleri [prefix_analysis.json](prefix_analysis.json) dosyasındadır.

## Grafikler

- Ek sayısı ve ortalama entropy · [PNG](figures/affix_vs_mean_entropy.png) · [SVG](figures/affix_vs_mean_entropy.svg)
- Ek sayısı ve sözcük NLL · [PNG](figures/affix_vs_word_nll.png) · [SVG](figures/affix_vs_word_nll.svg)
- Ek sayısı ve token-normalize NLL · [PNG](figures/affix_vs_normalized_nll.png) · [SVG](figures/affix_vs_normalized_nll.svg)
- Token sayısı ve ortalama entropy · [PNG](figures/token_count_vs_mean_entropy.png) · [SVG](figures/token_count_vs_mean_entropy.svg)
- Sözcük uzunluğu ve NLL · [PNG](figures/word_length_vs_nll.png) · [SVG](figures/word_length_vs_nll.svg)
- İlk token ve ortalama predictive entropy · [PNG](figures/first_vs_mean_entropy.png) · [SVG](figures/first_vs_mean_entropy.svg)
- Ek sayısına göre predictive entropy dağılımı · [PNG](figures/affix_entropy_box.png) · [SVG](figures/affix_entropy_box.svg)
- Sözcük türü ve ek sayısı dağılımı · [PNG](figures/pos_affix_distribution.png) · [SVG](figures/pos_affix_distribution.svg)
- Hedef token sırası dağılımı · [PNG](figures/target_rank_distribution.png) · [SVG](figures/target_rank_distribution.svg)
- Pearson korelasyon matrisi · [PNG](figures/pearson_matrix.png) · [SVG](figures/pearson_matrix.svg)
- Spearman korelasyon matrisi · [PNG](figures/spearman_matrix.png) · [SVG](figures/spearman_matrix.svg)

## Yeniden üretim

```powershell
.\.venv\Scripts\python.exe -B scripts/explore_results.py
```

Kaynak ve çıktı hash'leri, ortam bilgileri ve kurulu analiz sürümleri [analysis_metadata.json](analysis_metadata.json) dosyasındadır.
