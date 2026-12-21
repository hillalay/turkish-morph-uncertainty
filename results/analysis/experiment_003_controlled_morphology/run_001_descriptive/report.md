# Word surprisal across Turkish inflections

**Core dataset · Experiment 003 · run_001 · Descriptive analysis**

The run contains 240 scored samples in 30 lemma families. Each family has four forms in two contexts. The same form can participate in more than one directed contrast. The sample tables count each scored form in its context once.

## 1. Observed word and token NLL

Mean **word NLL**, the primary metric, was **8.10 → 11.23 → 15.25 nats** for one, two and three overt affixes. The corresponding means for the complementary measure, NLL per token, were **7.90 → 7.57 → 8.05**. The share of two-token targets varied across these groups.

Each cell with three numbers gives **mean / median / sample SD**. The two-token column counts targets with two tokens. NLL per token divides each target’s word NLL by its own token count before averaging.

| POS | Affixes | n | 2 tokens | Word NLL | NLL per token |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | all | 240 | 120 | 11.45 / 10.63 / 5.08 | 7.77 / 7.45 / 2.73 |
| All | 1 | 60 | 2 | 8.10 / 8.03 / 2.48 | 7.90 / 7.60 / 2.38 |
| All | 2 | 120 | 64 | 11.23 / 11.58 / 4.43 | 7.57 / 7.16 / 2.91 |
| All | 3 | 60 | 54 | 15.25 / 16.38 / 5.71 | 8.05 / 8.85 / 2.68 |
| Nouns | all | 120 | 76 | 14.74 / 14.18 / 4.50 | 9.30 / 9.30 / 2.08 |
| Nouns | 1 | 30 | 2 | 9.53 / 9.59 / 1.44 | 9.12 / 9.30 / 1.48 |
| Nouns | 2 | 60 | 44 | 14.51 / 14.18 / 2.67 | 8.93 / 8.47 / 2.53 |
| Nouns | 3 | 30 | 30 | 20.42 / 20.33 / 2.25 | 10.21 / 10.16 / 1.13 |
| Verbs | all | 120 | 44 | 8.16 / 7.84 / 3.12 | 6.25 / 5.81 / 2.43 |
| Verbs | 1 | 30 | 0 | 6.67 / 6.31 / 2.50 | 6.67 / 6.31 / 2.50 |
| Verbs | 2 | 60 | 20 | 7.95 / 8.13 / 3.24 | 6.21 / 5.78 / 2.62 |
| Verbs | 3 | 30 | 24 | 10.09 / 9.96 / 2.47 | 5.90 / 5.56 / 1.94 |

![Word NLL and NLL per token by affix count and POS](nll.png)

Noun word NLL means were 9.53 → 14.51 → 20.42 nats. Verb means were 6.67 → 7.95 → 10.09. For verbs, mean NLL per token followed a different pattern (6.67 → 6.21 → 5.90). All 30 three-affix nouns had two target tokens, compared with 2 of 30 one-affix nouns.

## 2. Within-family differences

For each directed contrast, Δ equals the value for the form with more overt affixes minus the value for the form with fewer. Each row below represents 30 context differences. We averaged the two contexts within each family, then gave each of the 15 family differences equal weight. The six rows describe separate comparisons.

The first four rows concern nouns. Plural contrasts compare plural with singular at fixed possession. Possession contrasts compare first-person singular possession with no possession at fixed number. The last two rows compare negative with affirmative past-tense verbs at fixed person.

| Contrast | Affixes | Families | Δ word NLL | Δ NLL per token |
| --- | ---: | ---: | ---: | ---: |
| Plural · no possessive | 1→2 | 15 | 4.56 / 4.03 / 1.58 | 0.89 / 1.82 / 3.42 |
| Plural · possessive | 2→3 | 15 | 5.48 / 4.85 / 3.07 | 2.35 / 2.41 / 1.83 |
| Possession · singular | 1→2 | 15 | 5.41 / 4.86 / 2.06 | -1.27 / -1.89 / 2.24 |
| Possession · plural | 2→3 | 15 | 6.33 / 6.49 / 2.27 | 0.20 / 1.58 / 2.78 |
| Negation · 3rd person | 1→2 | 15 | 3.75 / 3.74 / 2.24 | 0.92 / 1.68 / 3.76 |
| Negation · 1st person | 2→3 | 15 | 4.62 / 4.65 / 1.53 | 1.06 / 0.93 / 2.27 |

![Each dot represents a two-context family difference](pairs.png)

All six mean word NLL differences were positive. In the singular possession contrast, the mean word difference was +5.41 nats while the mean token-normalized difference was -1.27 nats per token. In that contrast, 13 of 15 families moved from one target token to two.

## 3. Secondary measures

Predictive entropy summarizes the full distribution at each target position in nats. Rank is one plus the number of logits strictly larger than the target logit. Higher ranks indicate a less preferred target. The table first averages the positions of each word, then summarizes the words. Rank is shown on a log scale only in the plot.

| POS | Affixes | n | 2 tokens | Mean token entropy | Mean target rank |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | all | 240 | 120 | 5.64 / 5.71 / 1.28 | 3,328.08 / 383.00 / 7,272.70 |
| All | 1 | 60 | 2 | 6.00 / 5.71 / 1.41 | 2,435.50 / 191.50 / 7,623.32 |
| All | 2 | 120 | 64 | 5.45 / 5.46 / 1.30 | 3,634.45 / 383.00 / 7,756.47 |
| All | 3 | 60 | 54 | 5.63 / 5.62 / 1.02 | 3,607.94 / 1,069.25 / 5,806.62 |
| Nouns | all | 120 | 76 | 6.12 / 5.82 / 1.19 | 5,687.21 / 2,759.25 / 8,099.62 |
| Nouns | 1 | 30 | 2 | 6.66 / 5.77 / 1.15 | 2,052.43 / 1,365.50 / 2,190.30 |
| Nouns | 2 | 60 | 44 | 5.84 / 5.71 / 1.23 | 6,834.00 / 1,621.25 / 9,963.83 |
| Nouns | 3 | 30 | 30 | 6.13 / 6.03 / 0.96 | 7,028.42 / 4,921.00 / 6,646.54 |
| Verbs | all | 120 | 44 | 5.15 / 4.97 / 1.18 | 968.95 / 39.50 / 5,422.20 |
| Verbs | 1 | 30 | 0 | 5.34 / 5.39 / 1.34 | 2,818.57 / 44.50 / 10,636.40 |
| Verbs | 2 | 60 | 20 | 5.06 / 4.81 / 1.26 | 434.89 / 36.00 / 1,116.26 |
| Verbs | 3 | 30 | 24 | 5.13 / 5.25 / 0.82 | 187.47 / 43.50 / 462.16 |

![Mean predictive entropy and target rank by affix count and POS](secondary.png)

The overall mean target rank was 3,328.08 and the median was 383.00. The difference between these summaries reflects the long upper tail. The following paired summaries retain the same six contrasts and two-context averaging rule.

| Contrast | Affixes | Families | Δ mean entropy | Δ mean rank |
| --- | ---: | ---: | ---: | ---: |
| Plural · no possessive | 1→2 | 15 | -0.65 / 0.00 / 0.86 | 9,045.40 / 3,581.25 / 12,127.73 |
| Plural · possessive | 2→3 | 15 | 0.46 / 0.27 / 0.70 | 4,458.25 / 3,997.50 / 5,811.73 |
| Possession · singular | 1→2 | 15 | -0.99 / -0.87 / 0.76 | 517.73 / -405.00 / 3,535.01 |
| Possession · plural | 2→3 | 15 | 0.12 / 0.00 / 0.79 | -4,069.42 / 496.25 / 11,305.09 |
| Negation · 3rd person | 1→2 | 15 | -0.43 / -0.0034 / 0.54 | -1,982.65 / 28.50 / 10,831.71 |
| Negation · 1st person | 2→3 | 15 | -0.08 / 0.00 / 0.89 | 153.60 / 29.75 / 448.69 |

### Shared-prefix diagnostic

All 180 comparisons had identical prefix text and prefix token IDs within each pair. Stored target spans and token counts matched the frozen records. The first predictive distribution precedes the first target token, so its expected entropy difference is zero. The recorded values differed in **68 of 180** comparisons.

| Target tokens | Contrasts | Nonzero ΔH₁ |
| --- | ---: | ---: |
| 1→1 | 36 | 0 |
| 1→2 | 92 | 68 |
| 2→2 | 52 | 0 |

The largest absolute difference was **0.00533056 nats** (main-v07-c02-negation_first, *verdim* → *vermedim*). The run used one recorded RTX 3060 Laptop FP16/FP32 profile and a single evaluation identity. The archive cannot isolate the numerical cause. All values were retained, including the small discrepancies. First-position differences should be treated as a numerical diagnostic.

Subsequent entropy exists for the 120 two-token targets. For paired differences it is defined only for the 52 two-to-two comparisons (26 two-context family contrasts). Blank cells identify undefined quantities. No zero substitution was applied.

## 4. Interpretation limits

The sample distributions describe this selected vocabulary, these contexts and this model. The two-affix verb group combines first-person affirmative and third-person negative forms. The pooled verb means for NLL per token decline across affix counts. Both within-person negation contrasts have positive mean differences. Those comparisons answer different questions because only the latter hold person fixed.

Word NLL sums the surprisal of the actual target tokens. Predictive entropy describes uncertainty across alternatives. A mixed one-to-two comparison averages entropy over different numbers of positions.

Token count and surface length vary across the design. None of the 180 contrasts matches both. Lexical frequency was unavailable, and some pilot inputs recur. These observations cannot isolate an effect of affix count. No hypothesis decision, significance test, confidence interval, bootstrap or supplementary measurement is included.

## 5. Integrity and reproducibility

The frozen E6a release and the run’s v0.7 configuration matched. The four archived references passed their original checks. JSONL and CSV agreed on 240 successful measurements with no missing, duplicate or extra IDs. Each joined row matched the full frozen record SHA-256, approved review and morphology evidence. The 60 comparison groups supplied 180 distinct directed contrasts and 90 family-by-contrast summaries.

The analysis reads the archived measurements offline. From the repository root, use the project environment with Matplotlib and markdown-it-py installed. Select a new destination for each reproduction.

~~~powershell
.venv/Scripts/python.exe -B scripts/describe_core_run.py --output-dir .cache/core_f2_reproduction
~~~

The CSV tables retain full precision. Sample SD uses n − 1 and is blank for fewer than two usable values. Quartiles use linear interpolation. The summary tables report the number of usable and undefined values. Within each contrast, token transitions are identical across both contexts of each family.

The audit verifies the accepted protocol in UTF-8 with LF endings and the frozen manifest identifier over the input hash map. It also records exact file hashes, including the local protocol and the complete manifest file. These file hashes can differ from the two identifiers.

- [Joined samples](samples.csv) · [Directed pairs](paired_differences.csv) · [Two-context family differences](family_differences.csv)
- [Sample distributions](sample_summary.csv) · [Contrast distributions](contrast_summary.csv) · [Family summaries](family_summary.csv) · [Group summaries](group_summary.csv)
- [Source hashes, coverage and entropy discrepancies](validation.json)

## 6. Word NLL by family and group

The family rows summarize eight scored samples each. Each comparison group contains four forms in one context. These spreads are descriptive sample SDs. The linked tables include all metrics.

### Lemma families

| Family | Lemma | POS | n | Mean | Median | SD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| main-n01 | ev | Nouns | 8 | 12.85 | 12.50 | 5.06 |
| main-n02 | okul | Nouns | 8 | 12.67 | 12.38 | 3.51 |
| main-n03 | oda | Nouns | 8 | 11.95 | 11.11 | 4.00 |
| main-n04 | park | Nouns | 8 | 15.61 | 15.93 | 4.40 |
| main-n06 | bahçe | Nouns | 8 | 13.51 | 13.24 | 3.61 |
| main-n07 | köy | Nouns | 8 | 15.22 | 13.42 | 6.38 |
| main-n08 | şehir | Nouns | 8 | 14.52 | 14.02 | 4.62 |
| main-n09 | ofis | Nouns | 8 | 14.70 | 15.11 | 4.59 |
| main-n10 | salon | Nouns | 8 | 15.76 | 16.98 | 4.18 |
| main-n11 | müze | Nouns | 8 | 16.70 | 17.37 | 4.74 |
| main-n12 | bina | Nouns | 8 | 15.20 | 15.01 | 4.26 |
| main-n13 | otel | Nouns | 8 | 14.42 | 12.83 | 5.59 |
| main-n14 | garaj | Nouns | 8 | 17.14 | 17.50 | 3.95 |
| main-n15 | depo | Nouns | 8 | 16.31 | 16.87 | 4.59 |
| main-n16 | dükkân | Nouns | 8 | 14.58 | 14.38 | 3.63 |
| main-v01 | gel | Verbs | 8 | 7.39 | 7.55 | 1.93 |
| main-v02 | git | Verbs | 8 | 6.70 | 6.80 | 1.67 |
| main-v03 | gör | Verbs | 8 | 6.86 | 6.46 | 3.08 |
| main-v04 | oku | Verbs | 8 | 7.13 | 7.13 | 2.93 |
| main-v05 | yaz | Verbs | 8 | 8.18 | 8.57 | 4.00 |
| main-v06 | al | Verbs | 8 | 6.15 | 5.91 | 3.06 |
| main-v07 | ver | Verbs | 8 | 8.55 | 8.62 | 3.05 |
| main-v08 | bul | Verbs | 8 | 8.03 | 7.79 | 3.26 |
| main-v09 | kal | Verbs | 8 | 8.97 | 8.62 | 2.36 |
| main-v10 | yap | Verbs | 8 | 8.83 | 9.07 | 2.41 |
| main-v11 | bak | Verbs | 8 | 7.89 | 7.86 | 3.70 |
| main-v12 | bil | Verbs | 8 | 13.64 | 14.44 | 2.53 |
| main-v13 | sev | Verbs | 8 | 8.94 | 9.01 | 1.54 |
| main-v14 | aç | Verbs | 8 | 6.53 | 7.05 | 2.68 |
| main-v15 | kapat | Verbs | 8 | 8.64 | 8.14 | 2.00 |

### Comparison groups

| Group | Lemma | POS | n | Mean | Median | SD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| main-n01-c01 | ev | Nouns | 4 | 13.04 | 12.58 | 5.26 |
| main-n01-c02 | ev | Nouns | 4 | 12.67 | 12.09 | 5.65 |
| main-n02-c01 | okul | Nouns | 4 | 11.76 | 11.64 | 3.68 |
| main-n02-c02 | okul | Nouns | 4 | 13.59 | 13.60 | 3.61 |
| main-n03-c01 | oda | Nouns | 4 | 11.27 | 10.26 | 3.72 |
| main-n03-c02 | oda | Nouns | 4 | 12.63 | 11.70 | 4.72 |
| main-n04-c01 | park | Nouns | 4 | 15.07 | 15.35 | 4.82 |
| main-n04-c02 | park | Nouns | 4 | 16.15 | 16.23 | 4.61 |
| main-n06-c01 | bahçe | Nouns | 4 | 12.38 | 11.91 | 3.84 |
| main-n06-c02 | bahçe | Nouns | 4 | 14.63 | 14.88 | 3.51 |
| main-n07-c01 | köy | Nouns | 4 | 14.43 | 12.15 | 6.78 |
| main-n07-c02 | köy | Nouns | 4 | 16.02 | 14.40 | 6.87 |
| main-n08-c01 | şehir | Nouns | 4 | 13.73 | 13.41 | 4.27 |
| main-n08-c02 | şehir | Nouns | 4 | 15.31 | 14.77 | 5.47 |
| main-n09-c01 | ofis | Nouns | 4 | 14.00 | 14.42 | 5.36 |
| main-n09-c02 | ofis | Nouns | 4 | 15.40 | 15.58 | 4.37 |
| main-n10-c01 | salon | Nouns | 4 | 15.12 | 15.60 | 4.36 |
| main-n10-c02 | salon | Nouns | 4 | 16.41 | 17.18 | 4.54 |
| main-n11-c01 | müze | Nouns | 4 | 15.48 | 15.50 | 4.59 |
| main-n11-c02 | müze | Nouns | 4 | 17.92 | 18.00 | 5.24 |
| main-n12-c01 | bina | Nouns | 4 | 15.21 | 15.05 | 4.58 |
| main-n12-c02 | bina | Nouns | 4 | 15.19 | 15.01 | 4.62 |
| main-n13-c01 | otel | Nouns | 4 | 13.54 | 11.69 | 5.70 |
| main-n13-c02 | otel | Nouns | 4 | 15.30 | 14.08 | 6.20 |
| main-n14-c01 | garaj | Nouns | 4 | 15.54 | 15.67 | 3.60 |
| main-n14-c02 | garaj | Nouns | 4 | 18.73 | 19.29 | 4.09 |
| main-n15-c01 | depo | Nouns | 4 | 16.40 | 17.29 | 5.09 |
| main-n15-c02 | depo | Nouns | 4 | 16.22 | 16.87 | 4.83 |
| main-n16-c01 | dükkân | Nouns | 4 | 13.49 | 12.36 | 3.47 |
| main-n16-c02 | dükkân | Nouns | 4 | 15.66 | 15.81 | 3.94 |
| main-v01-c01 | gel | Verbs | 4 | 6.61 | 6.61 | 2.25 |
| main-v01-c02 | gel | Verbs | 4 | 8.17 | 8.27 | 1.43 |
| main-v02-c01 | git | Verbs | 4 | 6.99 | 6.85 | 1.79 |
| main-v02-c02 | git | Verbs | 4 | 6.42 | 6.22 | 1.76 |
| main-v03-c01 | gör | Verbs | 4 | 7.38 | 7.24 | 3.10 |
| main-v03-c02 | gör | Verbs | 4 | 6.34 | 6.46 | 3.43 |
| main-v04-c01 | oku | Verbs | 4 | 6.68 | 6.66 | 3.13 |
| main-v04-c02 | oku | Verbs | 4 | 7.58 | 7.34 | 3.13 |
| main-v05-c01 | yaz | Verbs | 4 | 7.50 | 7.50 | 4.74 |
| main-v05-c02 | yaz | Verbs | 4 | 8.85 | 8.81 | 3.71 |
| main-v06-c01 | al | Verbs | 4 | 6.58 | 6.08 | 2.37 |
| main-v06-c02 | al | Verbs | 4 | 5.72 | 5.81 | 3.97 |
| main-v07-c01 | ver | Verbs | 4 | 8.67 | 8.19 | 3.12 |
| main-v07-c02 | ver | Verbs | 4 | 8.43 | 9.09 | 3.46 |
| main-v08-c01 | bul | Verbs | 4 | 8.49 | 7.79 | 2.95 |
| main-v08-c02 | bul | Verbs | 4 | 7.58 | 7.53 | 3.95 |
| main-v09-c01 | kal | Verbs | 4 | 8.65 | 8.62 | 2.26 |
| main-v09-c02 | kal | Verbs | 4 | 9.29 | 9.40 | 2.76 |
| main-v10-c01 | yap | Verbs | 4 | 8.99 | 9.10 | 2.74 |
| main-v10-c02 | yap | Verbs | 4 | 8.68 | 9.07 | 2.44 |
| main-v11-c01 | bak | Verbs | 4 | 6.22 | 5.54 | 3.98 |
| main-v11-c02 | bak | Verbs | 4 | 9.56 | 8.88 | 2.96 |
| main-v12-c01 | bil | Verbs | 4 | 12.50 | 12.31 | 3.17 |
| main-v12-c02 | bil | Verbs | 4 | 14.79 | 14.48 | 1.17 |
| main-v13-c01 | sev | Verbs | 4 | 8.79 | 9.05 | 1.48 |
| main-v13-c02 | sev | Verbs | 4 | 9.09 | 9.00 | 1.80 |
| main-v14-c01 | aç | Verbs | 4 | 6.13 | 6.73 | 3.77 |
| main-v14-c02 | aç | Verbs | 4 | 6.93 | 7.05 | 1.44 |
| main-v15-c01 | kapat | Verbs | 4 | 9.00 | 9.21 | 1.61 |
| main-v15-c02 | kapat | Verbs | 4 | 8.28 | 7.55 | 2.52 |
