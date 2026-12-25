# F2.1 · First-token entropy in core run_001

**Diagnostic scope** · Experiment 003 · protocol v0.7 · 21 December 2026

[All affected comparison and sample IDs](affected.csv) · [All 180 comparisons](comparisons.csv) · [240 sample replays](samples.csv) · [Layer probes](traces.csv) · [Integrity checks](audit.json)

**All 68 nonzero differences reproduced exactly.** Sixty-three came from summing identical terms in different FP32 tensor shapes. In five comparisons the FP16 forward pass already produced different logits. Those five shared the same length transition, from seven to eight input tokens. The largest |ΔH₁| was **0.005330562591552734 nats** for `main-v07-c02-negation_first` (*verdim* → *vermedim*).

These observations support a numerical explanation. They give no evidence that the unseen target's morphology changed uncertainty at the first position. All archived values stand.

| Target tokens | Comparisons | Exact zero | Sum alone differs | Logits differ |
|---|---:|---:|---:|---:|
| 1 → 1 | 36 | 36 | 0 | 0 |
| 1 → 2 | 92 | 24 | 63 | 5 |
| 2 → 2 | 52 | 52 | 0 | 0 |
| **Total** | **180** | **112** | **63** | **5** |

## Where the differences occur

ΔH₁ is higher-affix minus lower-affix first-token entropy in nats. Affected means exact inequality with zero. The table lists every distinct signed difference using round-trip decimal representations.

| ΔH₁ (nats) | Comparisons |
|---:|---:|
| −0.0029840469360351562 | 1 |
| −0.0018706321716308594 | 1 |
| −4.76837158203125e−7 | 32 |
| 0 | 112 |
| +1.1920928955078125e−7 | 2 |
| +4.76837158203125e−7 | 29 |
| +0.0026102066040039062 | 2 |
| +0.005330562591552734 | 1 |

There were 34 positive and 34 negative differences. Across all 180 comparisons, median |ΔH₁| was 0 and mean |ΔH₁| was 8.57498910692003e−5 nats. Among the 68 nonzero comparisons the corresponding values were 4.76837158203125e−7 and 0.00022698500577141256 nats.

## What was held fixed

The [frozen core](../../../../data/releases/protocol_v0.7/core/manifest.json) and [run archive](../../../../experiments/experiment_003_controlled_morphology/run_001/metadata.json) passed the existing archive, record, configuration and reference checks. All 180 directed IDs, endpoints and signed differences agreed exactly with the [F2 table](../run_001_descriptive/paired_differences.csv). Affected comparisons involve **120 distinct samples and 11 distinct prefix token sequences**. Reuse of samples and prefixes matters when reading the counts.

- Each pair shared the exact Unicode prefix, prefix IDs and causal prediction position. The leading space belongs to the measured target. I used the frozen prefix IDs from the aligned full string for prefix-only forwards. Tokenizing the display prefix separately could include the space.
- The pinned fast tokenizer regenerated all 240 frozen tokenizations, including target IDs, counts and alignment. Targets intentionally differ. Every archived alignment matched its own record. Every result matched the full run identity, including the tokenizer and measurement settings.
- Model and tokenizer were `nafie-ai/nafie-473M` at `20477766abe4ca9e5ef3ef8891164a346887bba8`. The seven snapshot file digests, tokenizer backend, architecture, runtime settings and four historical checks matched. Evaluation ID was `measurement-v1:sha256:62770c98ff651b72a79e771e7c03f0df5b6378baf253232ac21aa3dbc3c179e9`.
- The replay used the RTX 3060 Laptop GPU, driver 621.47, CUDA 12.6, PyTorch 2.14.1+cu126 and Transformers 5.22.1. The model was in evaluation mode, deterministic algorithms enabled, batch size one, no sampling, padding, truncation or added special tokens. Forward logits were FP16. Log-softmax and the entropy sum used FP32.

## Reproduction and controls

The archive stores entropies and realized token log probabilities. It contains no full logit vectors. The exact historical comparison is therefore at the scalar level. All vector comparisons below are from independent diagnostic forwards.

For prefix length P and target length K, the [diagnostic](../../../../scripts/diagnose_first_entropy.py) fed the aligned IDs directly to the model. It took the K rows starting at zero-based index P−1, independently calculated log-softmax over 65,536 entries per row, and evaluated H₁ = −Σ exp(log p) log p on the first row. It did not call the original scoring function for core samples.

- **Full inputs.** All 240 first entropies matched the stored values exactly, including all 180 signed differences. Repeating in reverse sample order within the same model session reproduced every first-row logit, log probability, entropy term and entropy. The maximum absolute replay error was 0. The result is specific to this runtime.
- **Unchanged length.** All 36 one-to-one controls and all 52 two-to-two pairs had equal first-row logits, log probabilities, terms and entropy. The same held for the 24 unaffected mixed pairs. For example, both sides of `main-n01-c01-number_without_possession` had H₁ = 5.711044788360596.
- **Hold future token identity fixed.** For each of 32 distinct prefixes, take the first observed target ID t and run both [prefix, t] and [prefix, t, t]. At matching length these probes reproduced every sample's first-row vectors and H₁ (240/240). Length alone sufficed to reproduce the mixed-pair discrepancies with the same first future ID.
- **Remove the target.** Separate prefix-only forwards for the two endpoints gave exactly equal vectors and H₁ in 180/180 pairs. Changing from full to prefix-only input also changes computational shape. Across 240 samples, 155 had different logits and 160 had different H₁ compared with their own full input. The largest within-sample change was 0.005458354949951172 nats (all four `main-v12-c02` forms). This is a different comparison from the paired maximum above.

## How the differences arise

### 63 comparisons with identical predictive distributions

For each, all 65,536 FP16 logits, FP32 log probabilities and individual FP32 products were equal. Duplicating a fixed product vector and running only the final sum as [1, 65536] versus [2, 65536] reproduced the discrepancy. Giving both sides the same row count made the difference exactly zero in both layouts. Each discrepancy was one FP32 spacing at the observed entropy.

For `main-n01-c01-number_with_possession`, the same terms gave 5.711044788360596 in one row and 5.7110443115234375 in two rows. This isolates shape-dependent floating-point summation in the [entropy calculation](../../../../src/turkish_llm_morphology/token_nll.py). The precise order of additions inside the GPU kernel was not traced.

### Five comparisons with different predictive distributions

All five involved six prefix tokens and one versus two target tokens. These were all the 7 → 8 mixed inputs. The two v04 comparisons share a prefix. All 65,536 log probabilities differed in each of the five comparisons. The top-ranked vocabulary ID stayed the same in every pair.

| Comparison ID | Lower sample | Higher sample | Unequal logits | Max abs. logit gap | Max abs. log p gap | ΔH₁, archived | ΔH₁, CPU FP64 from replay logits |
|---|---|---|---:|---:|---:|---:|---:|
| main-v02-c02-negation_first | main-v02-c02-f2 | main-v02-c02-f4 | 62415 | 0.0234375 | 0.020658493041992188 | −0.0029840469360351562 | −0.0029834296555071305 |
| main-v04-c02-negation_third | main-v04-c02-f1 | main-v04-c02-f3 | 57800 | 0.015625 | 0.012159347534179688 | +0.0026102066040039062 | +0.0026107295860828827 |
| main-v04-c02-negation_first | main-v04-c02-f2 | main-v04-c02-f4 | 57800 | 0.015625 | 0.012159347534179688 | +0.0026102066040039062 | +0.0026107295860828827 |
| main-v07-c02-negation_first | main-v07-c02-f2 | main-v07-c02-f4 | 60614 | 0.015625 | 0.012113571166992188 | +0.005330562591552734 | +0.005330425883850687 |
| main-v15-c02-negation_third | main-v15-c02-f1 | main-v15-c02-f3 | 53063 | 0.015625 | 0.012842178344726562 | −0.0018706321716308594 | −0.0018709415030260246 |

For the maximum case H₁ went from 4.233325481414795 to 4.238656044006348. The largest absolute probability gap across all pairs was 0.0014554695807887374, computed by exponentiating the FP32 log probabilities in FP64. Independently normalizing the replay logits on CPU with FP64 log-sum-exp and summation preserved all five differences and yielded zero for the other 175. The largest single-sample absolute difference between FP32 and FP64 entropy on the same logits was 2.110087452322773e−6 nats. FP64 here checks postprocessing only.

**Layer probes.** I traced all five and one example each of a sum-only discrepancy, an unaffected mixed pair, a one-to-one pair and a two-to-two pair. Instrumented forwards matched uninstrumented ones. In the five, first-block normalized prefix inputs and query projections matched exactly. The key (`wk`) and value (`wv`) projections already differed before rotary embedding or scaled dot-product attention. The final normalized prefix states also differed.

Applying the first key projection alone to the seven-row input and then to the same matrix with one zero row appended reproduced both observed prefix outputs exactly. Between 282 and 327 prefix key entries changed, with maximum absolute gap 0.001953125. This isolates sensitivity to matrix shape in the FP16 linear projection without any attention operation. It does not establish the precise matrix multiplication algorithm or each later layer's contribution.

**Backend checks.** The profiler observed `aten::_scaled_dot_product_efficient_attention` on both sides of all nine pairs. Forcing math attention in isolated probes left all five with different logits. Separately disabling reduced-precision FP16 matrix multiplication reductions cut the differing isolated key entries to 1–6 but left all five with different logits. For the v07 maximum, ΔH₁ became −0.006366252899169922 under math attention and −0.0009751319885253906 with reduced-precision reductions disabled. These are sensitivity checks under different settings. Neither switch eliminated the discrepancy. The earliest demonstrated cause precedes attention, and the precise low-level accumulation path remains unresolved.

## RQ2 and recommended next steps

1. **Keep the raw differences as diagnostics.** Under the [v0.7 protocol](../../../../docs/research_protocol_v0.7.md), the first distribution is conditioned on the shared prefix. A one-token word's mean entropy equals H₁. A one-to-one comparison provides no target-specific entropy evidence. The observed maximum is specific to these inputs and settings and provides no general tolerance.
2. **Separate first and subsequent positions.** For a one-to-two comparison, Δmean H = ΔH₁ + (H₂(higher) − H₁(higher))/2. The mean therefore includes both numerical drift and a change in positions averaged. A second-position value is undefined for a one-token target. For the 52 two-to-two pairs, ΔH₁ was exactly zero, so Δmean H = ΔH₂/2. Interpret H₂ conditional on the actual first token. Entropy alone cannot identify all distribution changes.
3. **Keep the primary measurements intact.** Sum-only variation leaves the first log probabilities unchanged. The five forward discrepancies can also affect realized log probabilities and ranks. This diagnostic does not establish a correction to word NLL or a bound on effects in other runs.

### Separate proposal for future review only

No calculation change is needed to document F2.1. If a future analysis requires exact first-position invariance, evaluate a separate, versioned prefix-only reference using aligned prefix IDs and a fixed single-row reduction. Keep it alongside the original measurements. Standardizing only the entropy sum would address 63 differences and leave five. Prefix-only evaluation can move absolute values even in unaffected pairs. Substituting it into word means would mix forward shapes and could break consistency with the distribution used for NLL and rank. Any adoption would require an explicit choice of metric scope, new evaluation identity, reference validation and a documented comparison with the archive. No such change was applied.

## Evidence and reproducibility

Run `.\.venv\Scripts\python.exe -B -m scripts.diagnose_first_entropy` from the project root with the original GPU environment and cached snapshot. The script prints a new directory under `.cache` and runs the historical controls before the core probes. It writes three evidence tables and an audit. [affected.csv](affected.csv) is the exact subset of [comparisons.csv](comparisons.csv) with `stored_delta != 0`, preserving both sample IDs and the directed contrast ID. Vector hashes cover contiguous first-row bytes. Counts and maxima use all vocabulary entries. The trace table compares all prefix rows at each named stage.

SHA-256 checks before and after covered the frozen releases, core configuration, protocol, run archive and existing descriptive outputs. All 36 protected files were unchanged. No bootstrap, hypothesis test or supplementary experiment was run.
