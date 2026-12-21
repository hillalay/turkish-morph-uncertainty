# F3 · Supplementary measurement and integrity report

**140/140 successful measurements.** All 35 matched pairs have both contexts, giving 70 complete comparisons. There were no missing, duplicate, extra, failed or unattempted records. All four historical controls passed before scoring. No measurement blockers remain.

[Verification record and all 70 first-position differences](supplement_run_001_f3.json) · [Run metadata](../../experiments/experiment_004_length_matched_supplement/run_001/metadata.json) · [Frozen manifest](../../data/releases/protocol_v0.7/supplement/manifest.json)

## Run identity

Experiment 004 used a new `run_001` directory. The unchanged supplementary runner started at 2026-12-21T16:30:01.247398+00:00 and finished at 2026-12-21T16:30:45.706961+00:00. The protocol was [accepted v0.7](../research_protocol_v0.7.md). The eight byte-level input hashes, embedded seven-file hash list, review decisions and manifest all passed verification. The two manifest digests cover different objects.

| Object | SHA-256 |
|---|---|
| Canonical map of eight input hashes | `99c3dc203cccffb7cb350e6fd3b28c89e372ab45e0119449668a93f39da16570` |
| Manifest document bytes | `5281af01e3751251ffec6eaecdff160abe9ed82bae92d5724b17b41b1d5d6496` |
| Protocol document with LF endings | `30e65eb47580a45ee65ad9d10716a9422db5aca84b3f4485f4a330f6e758a0f1` |
| Supplementary execution configuration | `1fc5adec4e530942581f8938fd739c46f57025f7628a3620eb5e6d2229659456` |

The model and fast tokenizer both used `nafie-ai/nafie-473M` at revision `20477766abe4ca9e5ef3ef8891164a346887bba8`. The tokenizer reproduced all 140 frozen tokenizations. The seven snapshot file hashes, tokenizer backend, architecture, measurement sources, evaluation identity, hardware, packages and compute settings matched the core archive. The evaluation ID was `measurement-v1:sha256:62770c98ff651b72a79e771e7c03f0df5b6378baf253232ac21aa3dbc3c179e9`.

The RTX 3060 Laptop GPU used driver 621.47, CUDA 12.6, cuDNN 91002, PyTorch 2.14.1+cu126, Transformers 5.22.1 and tokenizers 0.23.3. Scoring used deterministic evaluation, seed 0, batch size one, FP16 forward, FP32 log-softmax and full-vocabulary entropy in nats. The leading space remained part of the target. There was no sampling, padding, truncation, extra special token or numerical adjustment.

## Historical controls

The same loaded model scored all four controls first. IDs, targets and token counts matched. Both NLL fields passed independently with absolute tolerance 1e−4 and relative tolerance 1e−5. The reference file also matched the historical control file from the core run byte for byte. Deltas below are observed minus historical.

| Sample | Target | Word NLL delta | NLL/token delta | Result |
|---|---|---:|---:|---|
| morph-v1-001 | geldim | -3.388667124681888e-11 | -3.388667124681888e-11 | Pass |
| morph-v1-002 | geldik | -3.388755942523858e-11 | -3.388755942523858e-11 | Pass |
| morph-v1-003 | gelmedim | 3.7280400988493057e-11 | -3.135980364277202e-11 | Pass |
| morph-v1-004 | gelmedik | -4.4140691102256824e-11 | -2.2070345551128412e-11 | Pass |

## Independent verification

A separate read of the persisted files decoded each CSV cell and compared all rows with JSONL in frozen order. Each unique ID linked to the approved sample and its exact record hash. All 140 results passed the v3 JSON schema, alignment, token count and evaluation identity checks. For all 280 target positions the log probabilities were finite and nonpositive, entropies were within [0, ln(65536)] and ranks were integers from 1 to 65536. Recomputing word NLL, normalized NLL, mean entropy and mean rank from the stored token values gave exact equality throughout.

**First-token entropy.** All 70 comparisons had identical prefix text and token IDs within each pair. Both targets always had two tokens. Full input lengths of 4, 5, 6, 7 and 8 occurred in 7, 26, 25, 9 and 3 comparisons respectively. No comparison crossed a sequence-length boundary or changed the two-row entropy reduction shape. Higher minus lower first-token entropy was exactly zero in 70/70 comparisons, with 0 unavailable, 0 nonzero and maximum absolute deviation 0 nats. No tolerance or rounding was applied. No pair shared the first target token, so a common-context second-position equality check did not apply. Equal entropy alone cannot establish equality of full logits or distributions. The standard archive does not retain those vectors.

## Verified output hashes

| Output | SHA-256 of file bytes |
|---|---|
| [metadata.json](../../experiments/experiment_004_length_matched_supplement/run_001/metadata.json) | `73c7cb6c8b1e938fcf109268eaa7acf1a61b21cf259e87f5552098edb4bf7620` |
| [reference_controls.jsonl](../../experiments/experiment_004_length_matched_supplement/run_001/reference_controls.jsonl) | `b6ebc797228f2f39c86ade6c3d933ee6bf67805b28dde6d991e66e1099819871` |
| [results.csv](../../experiments/experiment_004_length_matched_supplement/run_001/results.csv) | `dc45c828b855be0502863e3a24258e2228969d74a61248ab75a17e68c4c7bbd9` |
| [results.jsonl](../../experiments/experiment_004_length_matched_supplement/run_001/results.jsonl) | `b1b85896f73aaf8cc5aa67a4ea8e11e555893638c3e6b5408f164c43880bef86` |

The three payload hashes matched the runner's metadata. The metadata hash was computed separately. All four were cross-checked with PowerShell. The repository disables Git line-ending conversion for the four archived files to preserve these hashes on checkout.

Before and after checks matched for all 34 protected files across both frozen releases, core run_001, the protocol, the supplementary configuration and the measurement sources. The two cohorts remained separate. Work stopped at measurement and integrity verification. No bootstrap, hypothesis tests, commit or push were performed.
