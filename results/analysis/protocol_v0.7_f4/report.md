# Turkish inflection and word surprisal

**F4 · Scientific results report · Nafie 473M · Protocol v0.7 · Experiments 003 and 004**

> **Mean Word NLL rose in each of six within-lemma contrasts.** The increases ranged from 3.75 to 6.33 nats, corresponding to lower geometric mean probability for the higher-affix form. At equal surface length and token count, the separate cross-lemma comparisons also averaged higher Word NLL, by 4.37 nats for plural noun possession and 3.42 for first-person verb negation. Token normalization changed the pattern, and predictive entropy moved in both directions.

## Design and estimands

We evaluated Turkish inflected forms under teacher forcing in a fixed preceding context. The exposure is the number of overt inflectional affixes, with one specific grammatical change per directed comparison. The outcome is the surprisal of the realized target token sequence. A **positive Δ Word NLL** means lower conditional probability for the form with more affixes. It does not imply that the form is incorrect.

| Cohort | Valid / approved | Lemmas | Resampling units | Directed context comparisons |
|---|---:|---:|---|---:|
| Core · within lemma | 240 / 240 | 30 | 15 noun and 15 verb families | 180 |
| Supplement · across lemmas | 140 / 140 | 70 | 18 noun and 17 verb pairs | 70 |

Each core family has four forms in two contexts. Nouns are dative, varying number and first-person singular possession. Past-tense verbs vary polarity and person. The two negation contrasts hold person fixed. A form can enter multiple contrasts. The supplement compares distinct lemmas in the same context, matched on part of speech, target characters and target token count. It covers only two-to-three-affix changes.

For each metric and context we calculated the higher-affix value minus the lower-affix value. We averaged the two differences within each family or matched pair, then gave each complete unit equal weight within its contrast. Each primary contrast has its own estimate. No analysis treats the 380 records as independent draws or pools the two cohorts. The raw count tables weight each form in each context once and are descriptive.

## RQ1 · How does word probability change?

**Core.** Mean Word NLL (nats) rose at each affix count for nouns and verbs. The two-affix bin combines two different forms in each family. Its mean cannot isolate either grammatical change. K denotes the target token count.

| POS | Affixes | Words | K = 2 | Word NLL | NLL/token |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nouns | 1 | 30 | 2 | 9.53 | 9.12 |
| Nouns | 2 | 60 | 44 | 14.51 | 8.93 |
| Nouns | 3 | 30 | 30 | 20.42 | 10.21 |
| Verbs | 1 | 30 | 0 | 6.67 | 6.67 |
| Verbs | 2 | 60 | 20 | 7.95 | 6.21 |
| Verbs | 3 | 30 | 24 | 10.09 | 5.90 |

The primary estimates use all 15 eligible families per contrast, each with 30 directed context comparisons. Brackets show 95% cluster bootstrap percentile intervals. NLL/token uses each word’s own K before taking differences.

| Contrast | Affixes | Families | Δ Word NLL [95% CI] | Δ NLL/token [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| Plural · no possessive | 1→2 | 15 | +4.56 [+3.81, +5.37] | +0.89 [−0.77, +2.54] |
| Plural · possessive | 2→3 | 15 | +5.48 [+4.03, +7.03] | +2.35 [+1.44, +3.26] |
| Possession · singular | 1→2 | 15 | +5.41 [+4.44, +6.42] | −1.27 [−2.22, −0.04] |
| Possession · plural | 2→3 | 15 | +6.33 [+5.25, +7.48] | +0.20 [−1.20, +1.52] |
| Negation · 3rd person | 1→2 | 15 | +3.75 [+2.60, +4.81] | +0.92 [−1.07, +2.64] |
| Negation · 1st person | 2→3 | 15 | +4.62 [+3.86, +5.36] | +1.06 [+0.001734, +2.22] |

**Supplement.** Each matched pair supplies one two-affix and one three-affix form in both contexts. These are cross-lemma gaps. The noun estimate uses 36 context comparisons and the verb estimate uses 34.

| POS | Affixes | Words | K = 2 | Word NLL | NLL/token |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nouns | 2 | 36 | 36 | 14.00 | 7.00 |
| Nouns | 3 | 36 | 36 | 18.36 | 9.18 |
| Verbs | 2 | 34 | 34 | 8.72 | 4.36 |
| Verbs | 3 | 34 | 34 | 12.13 | 6.07 |

| Contrast | Affixes | Pairs | Δ Word NLL [95% CI] | Δ NLL/token [95% CI] |
| --- | ---: | ---: | ---: | ---: |
| Possession · plural | 2→3 | 18 | +4.37 [+2.87, +5.80] | +2.18 [+1.44, +2.90] |
| Negation · 1st person | 2→3 | 17 | +3.42 [+2.37, +4.45] | +1.71 [+1.18, +2.22] |

![Two-context unit differences and 95% intervals for word surprisal and surprisal per token](surprisal.png)

**Figure 1.** Each dot is one two-context unit. Diamonds show equal-weight means and bars show 95% intervals. Labels give the unit count. Teal marks nouns and rust marks verbs. The horizontal scales differ. The same core families recur across rows.

## RQ2 · Does the next-token distribution become more uncertain?

Word NLL uses the observed token path. Predictive entropy H = −Σ p log p uses the full next-token distribution over 65,536 alternatives, in nats. Mean H averages positions within each word. H₁ precedes the target and H₂ conditions on the realized first token. Rank is one plus the number of raw logits strictly greater than the target logit. Larger ranks indicate lower relative preference.

### Shared-prefix diagnostic

[The F2.1 diagnostic](../experiment_003_controlled_morphology/run_001_first_entropy_diagnostic/report.md) reproduced 68 nonzero first-position differences among 180 core comparisons. All occurred at 1→2 target tokens. In 63, identical log probabilities and entropy products were summed in different FP32 tensor shapes. In five, FP16 key and value projections differed before attention when total input length went from seven to eight. The maximum absolute difference was **0.005330562591552734 nats**. The precise low-level accumulation path remains unresolved. All 36 one-to-one and 52 two-to-two controls matched at H₁.

All 70 supplementary H₁ differences were exactly zero. Equal entropy alone cannot establish identical distributions. We retained every archived value, including numerical deviations, in the means and bootstrap. We interpret ΔH₁ as a numerical diagnostic. [Verification](verification.json) lists the nonzero comparison IDs and exact differences.

### Position-specific findings

The core mean-H and rank summaries each use 15 families per row. The H₂ column uses only families with two tokens on **both** sides in both contexts. Of 180 comparisons, 128 lack a paired second position. This leaves 52 comparisons, or 26 family-by-contrast observations. In 22 of the 52 the first token was also identical, so H₂ was shared. A dash denotes no estimate. One unit gives a point estimate without an interval.

| Contrast | Δ Mean H [95% CI] | H₂ n | Δ H₂ [95% CI] | Median Δ rank |
| --- | ---: | ---: | ---: | ---: |
| Plural · no possessive | −0.65 [−1.10, −0.25] | 1 | 0 | +3,581.25 |
| Plural · possessive | +0.46 [+0.14, +0.81] | 14 | +1.01 [+0.33, +1.75] | +3,997.50 |
| Possession · singular | −0.99 [−1.38, −0.63] | 1 | 0 | −405.00 |
| Possession · plural | +0.12 [−0.23, +0.52] | 8 | +1.05 [+0.18, +2.14] | +496.25 |
| Negation · 3rd person | −0.43 [−0.71, −0.17] | 0 | — | +28.50 |
| Negation · 1st person | −0.08 [−0.50, +0.35] | 2 | +0.60 [−1.69, +2.89] | +29.75 |

For pluralization with possession, H₂ averaged 1.01 nats higher across 14 families. For singular possession, mean H fell by 0.99 nats even as Word NLL rose by 5.41. In 13 of its 15 families the higher-affix word contributes an extra prediction position, so the means average different numbers of distributions. A one-token word has only H₁. A one-to-one pair provides no target-specific entropy comparison.

| Contrast | Δ Mean H [95% CI] | H₂ n | Δ H₂ [95% CI] | Median Δ rank |
| --- | ---: | ---: | ---: | ---: |
| Possession · plural | +0.31 [−0.12, +0.75] | 18 | +0.62 [−0.24, +1.50] | +2,353.88 |
| Negation · 1st person | +0.38 [+0.16, +0.59] | 17 | +0.75 [+0.32, +1.19] | +53.50 |

In the supplement the first target token differed in every comparison. Mean H₂ increased by 0.62 nats for nouns and 0.75 for verbs. The noun interval spans negative and positive values. Because H₁ matched and K = 2, Δ mean H equals half ΔH₂. The two estimates carry the same information here.

![Mean predictive entropy and second-position entropy by cohort and contrast](entropy.png)

**Figure 2.** Counts next to each contrast give eligible units for mean H and H₂ respectively. Dots, means and bars follow Figure 1. Singleton H₂ estimates have no bar. The scales differ across panels.

Rank differences were skewed. For example, adding possession to plural core nouns yielded a mean rank difference of −4,069.42 but a median of +496.25. The tables give the median of unit differences in word-average rank. The [full estimates](comparisons.csv) include means, intervals, quartiles and ranges. Rank and entropy do not measure grammaticality, accuracy, calibration or epistemic uncertainty.

## RQ3 · What changes with length and tokenization?

**Token normalization changes the question.** Core noun means for Word NLL rose from 9.53 to 20.42 across one to three affixes, while NLL/token went from 9.12 through 8.93 to 10.21. Verb Word NLL rose from 6.67 to 10.09 while NLL/token fell from 6.67 to 5.90. Only the paired contrasts hold the other specified grammatical features fixed. In particular the one- and three-affix verb bins differ in both person and polarity.

**Core sensitivity.** Cells give Δ Word NLL in nats and complete family count in parentheses. Same K combines 1→1 and 2→2 and overlaps those columns. All other token changes were 1→2. These strata condition on a feature that may itself change with inflection. They select different families. See [all stratum estimates and intervals](core/estimates.csv).

| Core contrast | 1→1 | 2→2 | Same K | 1→2 |
| --- | ---: | ---: | ---: | ---: |
| Plural · no possessive | +3.95 (7) | +5.16 (1) | +4.10 (8) | +5.09 (7) |
| Plural · possessive | — | +5.27 (14) | +5.27 (14) | +8.43 (1) |
| Possession · singular | +4.76 (1) | +5.55 (1) | +5.15 (2) | +5.45 (13) |
| Possession · plural | — | +5.18 (8) | +5.18 (8) | +7.64 (7) |
| Negation · 3rd person | +4.08 (7) | — | +4.08 (7) | +3.47 (8) |
| Negation · 1st person | +4.63 (3) | +4.21 (2) | +4.46 (5) | +4.70 (10) |

All six same-K means were positive, based on 2–14 families each. For singular possession the same-K estimate was +5.15 [4.76, 5.55] in just two families. The 13 mixed families averaged +5.45 [4.30, 6.64] for the word but −2.04 [−2.51, −1.58] per token. When K increases, dividing the higher form’s total by two can reverse the direction. Across the 46 mixed family-by-contrast observations, 38 went from positive word differences to negative per-token differences. This last count is a descriptive check of the normalization mechanism. Each family-contrast contributes once, with some families recurring.

Of the 180 core comparisons, 36 were 1→1, 92 were 1→2 and 52 were 2→2. The 88 equal-K comparisons came from 24 distinct families. Character differences of 0, +2, +3 and +4 occurred 10, 120, 36 and 14 times respectively. All ten equal-length comparisons were singular possession with a token increase. **No core comparison matched both surface length and K.** Internal token cuts matched in 22, differed in 122 and were absent on both sides in 36. The selected surface stem had equal length in 176 comparisons and was one character longer in four.

**Supplementary matching.** The matched forms had equal character counts and exactly two tokens each. Thus Word NLL differences and their intervals scale by one half for NLL/token. This is an algebraic identity. The internal cut matched in 14/70 contexts, covering seven verb pairs (V03, V04, V08, V12, V14, V15, V17) and no noun pairs. The [unit table](supplement/units.csv) flags these pairs. All 35 pairs remain in their respective estimates. No separate boundary bootstrap was performed.

The selected surface stems ranged from 2–6 characters in core nouns and 2–5 in core verbs, versus 3–10 and 2–7 in the supplement. In **every** supplementary pair the higher-affix form’s stem was two characters shorter in both contexts. For example, *listelere* and *notlarıma* each have nine characters but their stems *liste* and *not* have five and three. The stem difference is perfectly aligned with the extra affix. The supplementary design cannot distinguish their contributions.

## RQ4 · How consistent are the contrasts across families and parts of speech?

The following distributions refer to **two-context Word NLL differences** in nats. SD is the sample standard deviation across units, distinct from bootstrap uncertainty in the mean. Positive counts give the number of units with higher surprisal for the higher-affix form.

### Core families

| Contrast | Positive | Median | SD | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plural · no possessive | 15/15 | +4.03 | 1.58 | +1.82 | +7.85 |
| Plural · possessive | 15/15 | +4.85 | 3.07 | +0.39 | +11.76 |
| Possession · singular | 15/15 | +4.86 | 2.06 | +1.80 | +9.58 |
| Possession · plural | 15/15 | +6.49 | 2.27 | +3.17 | +11.48 |
| Negation · 3rd person | 14/15 | +3.74 | 2.24 | −2.01 | +7.71 |
| Negation · 1st person | 15/15 | +4.65 | 1.53 | +2.34 | +7.37 |

Noun contrasts varied from +4.56 to +6.33 nats in their means. Every noun family had a positive average in each contrast, although individual contexts could reverse. Pluralization with possession showed the widest spread in noun differences. For verbs, first-person negation averaged +4.62 and third-person negation +3.75. In family `main-v12`, *bildi* → *bilmedi* gave −4.57 and +0.54 in the two contexts, for an average of −2.01. This was the only negative core family average for Word NLL.

### Supplementary pairs

| Contrast | Positive | Median | SD | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Possession · plural | 17/18 | +5.01 | 3.28 | −2.34 | +10.13 |
| Negation · 1st person | 15/17 | +4.03 | 2.27 | −0.43 | +7.16 |

The noun pair N01 averaged −2.34 nats across two negative differences. Verb pairs V07 and V11 averaged −0.43 and −0.23, each with opposing context signs. Positive means therefore coexist with individual reversals. The differences between noun and verb point estimates are descriptive. They involve different grammatical changes, and no interaction test or between-cohort difference was specified.

## Inference and limitations

- **Bootstrap.** For each cohort, part of speech, contrast, metric and applicable token stratum, we resampled n complete units with replacement from n units, 5,000 times. Both contexts stayed together through their unit mean. Intervals use the 2.5th and 97.5th percentiles with linear interpolation at fractional sorted indices. Seed 20261213 generates stable core sub-seeds keyed by part of speech, contrast, metric and stratum. Each supplementary summary starts from that seed on sorted pair IDs. Different core sub-seeds can give slightly different endpoints for overlapping strata with identical observations.
- **Completeness.** All planned samples were approved, attempted and valid. No measurement, alignment or computation errors occurred. All primary units were complete. An undefined second position removes that whole unit from that metric and stratum only. There was no imputation. A zero estimate is distinct from an empty cell. We report no estimate for n = 0 and no interval for n < 2. Displayed values are rounded for readability, with small nonzero values retained. The linked tables preserve full precision.
- **Scope.** The intervals describe variability across the selected units conditional on the chosen contexts. Core nouns reuse two prefixes across families. Resampling families cannot quantify variation over new templates. Repeated contrasts within families are dependent. Small strata and few clusters limit precision. The intervals are marginal, with no multiplicity adjustment, significance tests or automatic decisions based on zero exclusion.
- **Interpretation.** The core design holds lemma fixed but permits surface length and tokenization to change. The supplement holds target length and K fixed but changes lemma and stem length. Token identity and cuts, frequency, meaning, grammatical function and contextual fit remain possible explanations. Neither cohort has independent lemma or surface frequency measurements. The matched results show that a positive average gap can occur with equal surface length and K. They do not identify a causal affix effect, isolate length completely or establish a universal pattern for Turkish or other models.

## Reproduction and evidence

The [acceptance record](../../../docs/protocol_review.md) binds both approvals to the exact [protocol v0.7 text](../../../docs/research_protocol_v0.7.md), whose historical draft wording is preserved. The [core](../../../data/releases/protocol_v0.7/core/manifest.json) and [supplementary](../../../data/releases/protocol_v0.7/supplement/manifest.json) manifests and all seven and eight inputs passed verification. The [core archive](../../../experiments/experiment_003_controlled_morphology/run_001/metadata.json) and [supplementary archive](../../../experiments/experiment_004_length_matched_supplement/run_001/metadata.json) passed output hashes, CSV/JSONL equality, record binding, v3 schema, alignment, review and four historical reference checks per run.

Both runs used `nafie-ai/nafie-473M` for model and fast tokenizer, revision `20477766abe4ca9e5ef3ef8891164a346887bba8`. The recorded snapshot hashes, tokenizer backend, evaluation configuration and deterministic RTX 3060 Laptop settings matched. Each forward used one unpadded sequence of prefix plus target, with the separating space scored with the target. At target position j the preceding logit row predicted the token, with FP16 forward and FP32 log-softmax. Word NLL sums negative natural log probabilities over the realized token path. Analysis was offline and did not rerun inference.

The [F2 descriptive analysis](../experiment_003_controlled_morphology/run_001_descriptive/report.md) was regenerated in a fresh cache location. **12 of 12** output hashes matched. F4 also checked all 180 core and 70 supplementary H₁ differences against the earlier diagnostic and verification tables. The [verification record](verification.json) contains source and output hashes, measurement identities, package versions, coverage and numerical diagnostics.

Run from the repository root with the project’s `analysis` dependencies and an unused output path. The second command checks the distributed F4 results independently by reconstructing units from the frozen designs and token values, replaying the 5,000 draws and interpolating both endpoints directly.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.analyze_f4 --output-dir results/analysis/f4_reproduction
.\.venv\Scripts\python.exe -B -m unittest tests.test_f4
```

The [analysis script](../../../scripts/analyze_f4.py) uses the existing [family](../../../scripts/analyze_controlled_pairs.py) and [pair](../../../scripts/analyze_supplementary_pairs.py) implementations. The [report renderer](../../../scripts/report_f4.py) populates a [study-specific narrative](../../../scripts/f4_report.md.in) for these pinned runs.

| Evidence | Core | Supplement |
|---|---|---|
| Target identities, morphology and metrics | [240 samples](core/samples.csv) | [140 samples](supplement/samples.csv) |
| Descriptive distributions | [Sample summaries](core/sample_summary.csv) | [Sample summaries](supplement/sample_summary.csv) |
| Context-level comparisons | [180 contrasts](core/contexts.csv) | [70 comparisons](supplement/contexts.csv) |
| Two-context averages | [90 family-contrast rows](core/units.csv) | [35 pairs](supplement/units.csv) |
| Estimates, exclusions and intervals | [All token strata](core/estimates.csv) | [By part of speech](supplement/estimates.csv) |
| Resampling settings and unit values | [Family bootstrap](core/bootstrap.json) | [Pair bootstrap](supplement/bootstrap.json) |
