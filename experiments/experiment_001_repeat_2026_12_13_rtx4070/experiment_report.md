# Experiment 001 — Nafie morphology baseline

Status: **error**. Successful: 4; failed: 0; not attempted: 36.

## Reproduction and measurement

```powershell
.venv\Scripts\python.exe -B scripts/run_morphology_baseline.py
# For another run, specify a fresh directory:
.venv\Scripts\python.exe -B scripts/run_morphology_baseline.py --output-dir experiments/experiment_001_repeat
```

Model: `nafie-ai/nafie-473M`; model and tokenizer revision: `20477766abe4ca9e5ef3ef8891164a346887bba8`.
The existing load_nafie/evaluate_sample/compute_token_nll functions are reused. Policy leading_space_in_target_v1 measures the leading space with the target, uses causal logits i-1, CUDA FP16 forwards and FP32 log_softmax. Batch size 1; no special tokens, padding or truncation. NLL units are nats.

Each JSONL row retains the full approved morphology record, its sample hash, the alignment precheck and the unchanged v2 payload under model_result. The v2 validator is applied to that payload, not to the experiment envelope. CSV includes the same row plus directly accessible metric columns; complex cells and strings use JSON encoding for lossless import (read_results_csv).

results.jsonl is flushed and fsynced after every completed sample. Metadata is checkpointed afterward. KeyboardInterrupt finalizes partial CSV/report; an OS kill may leave metadata marked running, but completed JSONL lines survive. No automatic resume or overwrite is performed; use a new directory for another run.

## Validation

```json
{"exact_40_ids": false, "alignment_ok_count": 4, "v2_schema_valid_count": 4, "sample_hash_match_count": 4, "inputs_unchanged": true, "csv_jsonl_equal": true, "finite_valid_nll_count": 4}
```

## First four recomputed references

Tolerance: absolute 0.0001 nats and relative 1e-05 (math.isclose); token counts and targets must match exactly. These tolerances accommodate small floating-point changes, not changed scoring policies.

| ID | Tokens old/new | Word NLL old/new | Normalized NLL old/new | Word delta | PASS |
|---|---|---|---|---|---|
| morph-v1-001 | 1/1 | 5.2880983353/5.290703773498535 | 5.2880983353/5.290703773498535 | 0.0026054381985352038 | False |
| morph-v1-002 | 1/1 | 9.1152467728/9.117852210998535 | 9.1152467728/9.117852210998535 | 0.0026054381985343156 | False |
| morph-v1-003 | 2/2 | 7.9363057613/7.937591075897217 | 3.9681528807/3.9687955379486084 | 0.0012853145972169244 | False |
| morph-v1-004 | 2/2 | 11.6550559998/11.652434825897217 | 5.8275279999/5.826217412948608 | -0.0026211739027832692 | False |

## Descriptive statistics

Sample standard deviation uses n-1; it is undefined for singleton groups. Summaries include successful rows only. These 40 controlled examples support descriptive comparisons only; no correlation, significance or causal claim is made.

| Group | n | Word mean | Median | SD | Min | Max | Normalized mean | Median | Tokens mean | Affixes mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 4 | 8.499645 | 8.527722 | 2.641683 | 5.290704 | 11.652435 | 6.050892 | 5.558461 | 1.500000 | 2.500000 |
| by_pos=VERB | 4 | 8.499645 | 8.527722 | 2.641683 | 5.290704 | 11.652435 | 6.050892 | 5.558461 | 1.500000 | 2.500000 |
| by_affix_count=2 | 2 | 7.204278 | 7.204278 | 2.706203 | 5.290704 | 9.117852 | 7.204278 | 7.204278 | 1.000000 | 2.000000 |
| by_affix_count=3 | 2 | 9.795013 | 9.795013 | 2.626791 | 7.937591 | 11.652435 | 4.897506 | 4.897506 | 2.000000 | 3.000000 |

## Runtime and memory

```json
{"started_at_utc": "2026-12-13T13:21:24.770103+00:00", "finished_at_utc": "2026-12-13T13:22:01.969801+00:00", "duration_seconds": 37.19971610000357, "load_seconds": 30.838318699999945, "inference_seconds": 4.167212700005621, "gpu": "NVIDIA GeForce RTX 4070 Laptop GPU", "memory_before_load": {"allocated_bytes": 0, "reserved_bytes": 0, "peak_allocated_bytes": 0, "peak_reserved_bytes": 0, "device_free_bytes": 7411335168, "device_total_bytes": 8585216000}, "memory_after_load": {"allocated_bytes": 957573120, "reserved_bytes": 1012924416, "peak_allocated_bytes": 957573120, "peak_reserved_bytes": 1012924416, "device_free_bytes": 6398410752, "device_total_bytes": 8585216000}, "memory_after_evaluation": {"allocated_bytes": 967010304, "reserved_bytes": 1015021568, "peak_allocated_bytes": 969304576, "peak_reserved_bytes": 1015021568, "device_free_bytes": 6358564864, "device_total_bytes": 8585216000}, "environment": {"python": "3.13.9", "platform": "Windows-11-10.0.26300-SP0", "torch": "2.14.1+cu126", "transformers": "5.22.1", "tokenizers": "0.23.3", "huggingface_hub": "2.4.0", "safetensors": "0.8.0", "cuda_runtime": "12.6", "cuda_available": true}}
```

## Transformers warning assessment

AutoTokenizer uses trust_remote_code=False. In Transformers 5.22.1, tokenization_auto.py catches the unknown/custom AutoConfig ValueError and falls back to PreTrainedConfig (model_type=''). configuration_utils.py then warns about nafie versus the empty model_type. Reproduced with tokenizer-only loading; this warning does not identify the causal model class. The causal model is loaded separately with pinned, SHA-256-verified custom code and trust_remote_code=True. Check runtime model/config classes, empty loading diagnostics and finite forwards below. No architecture, checkpoint, tokenizer settings or logging filters changed.

```json
{"runtime_architecture": {"model_class": "NafieForCausalLM", "config_class": "NafieConfig", "model_type": "nafie", "architectures": ["NafieForCausalLM"], "tokenizer_class": "TokenizersBackend", "model_dtype": "torch.float16", "parameter_count": 473019392, "config_dimensions": {"vocab_size": 65536, "hidden_size": 1024, "num_hidden_layers": 36, "max_position_embeddings": 1024}}, "loading_info": {"missing_keys": [], "unexpected_keys": [], "mismatched_keys": [], "error_msgs": []}, "load_warnings": [{"logger": "transformers.configuration_utils", "message": "You are using a model of type `nafie` to instantiate a model of type ``. This may be expected if you are loading a checkpoint that shares a subset of the architecture (e.g., loading a `sam2_video` checkpoint into `Sam2Model`), but is otherwise not supported and can yield errors. Please verify that the checkpoint is compatible with the model you are instantiating.", "transformers_stack": [{"file": "transformers\\models\\auto\\tokenization_auto.py", "line": 807, "function": "from_pretrained"}, {"file": "transformers\\configuration_utils.py", "line": 896, "function": "from_pretrained"}]}]}
```

Snapshot config declares NafieForCausalLM with NafieConfig, model_type=nafie, 36 layers, hidden size 1024, vocabulary 65536, maximum sequence length 1024. The custom model config_class is NafieConfig. All seven snapshot files are hash-verified by the existing loader before custom code runs. Source checkpoint dtype=float32 is intentionally loaded as FP16 under the existing scoring profile.

## Failures and limits

```json
{"run_error": {"type": "RuntimeError", "message": "First-four reference mismatch; remaining inference halted for investigation", "traceback": "Traceback (most recent call last):\n  File \"C:\\Users\\VICTUS\\REPOS\\turkish-morph-uncertainty\\scripts\\run_morphology_baseline.py\", line 403, in run_experiment\n    raise RuntimeError(\"First-four reference mismatch; remaining inference halted for investigation\")\nRuntimeError: First-four reference mismatch; remaining inference halted for investigation\n"}, "validation_error": null, "unsuccessful_rows": [], "failed_references": [{"sample_id": "morph-v1-001", "target": "geldim", "pass": false, "expected_token_count": 1, "actual_token_count": 1, "expected_word_nll": 5.2880983353, "actual_word_nll": 5.290703773498535, "word_nll_delta": 0.0026054381985352038, "expected_normalized_nll": 5.2880983353, "actual_normalized_nll": 5.290703773498535, "normalized_nll_delta": 0.0026054381985352038}, {"sample_id": "morph-v1-002", "target": "geldik", "pass": false, "expected_token_count": 1, "actual_token_count": 1, "expected_word_nll": 9.1152467728, "actual_word_nll": 9.117852210998535, "word_nll_delta": 0.0026054381985343156, "expected_normalized_nll": 9.1152467728, "actual_normalized_nll": 9.117852210998535, "normalized_nll_delta": 0.0026054381985343156}, {"sample_id": "morph-v1-003", "target": "gelmedim", "pass": false, "expected_token_count": 2, "actual_token_count": 2, "expected_word_nll": 7.9363057613, "actual_word_nll": 7.937591075897217, "word_nll_delta": 0.0012853145972169244, "expected_normalized_nll": 3.9681528807, "actual_normalized_nll": 3.9687955379486084, "normalized_nll_delta": 0.0006426572486084581}, {"sample_id": "morph-v1-004", "target": "gelmedik", "pass": false, "expected_token_count": 2, "actual_token_count": 2, "expected_word_nll": 11.6550559998, "actual_word_nll": 11.652434825897217, "word_nll_delta": -0.0026211739027832692, "expected_normalized_nll": 5.8275279999, "actual_normalized_nll": 5.826217412948608, "normalized_nll_delta": -0.0013105869513916346}]}
```

Reference values were supplied as terminal observations, without a separately archived old environment manifest. This run records the pinned revision, scoring profile and installed versions explicitly. Reproducibility across other GPU/software versions is not established. The upstream attention mask limitation requires single unpadded sequences.

## Regression checks

{"status": "PASS", "tests_run": 116, "failures": 0, "errors": 0, "skipped": 0, "duration_seconds": 9.724354699996184, "executed_before_inference": true, "environment": {"pip": "25.2", "setuptools": "78.1.0", "jsonschema": "4.26.0", "zeyrek": "0.1.3", "nltk": "3.9.2", "torch": "2.14.1+cu126", "transformers": "5.22.1", "tokenizers": "0.23.3", "huggingface_hub": "2.4.0", "safetensors": "0.8.0"}, "temporary_directory": ".cache/verification_tmp", "command": ".venv/Scripts/python.exe -B .cache/run_verification.py", "discovery": "unittest.defaultTestLoader.discover(root / tests), verbosity=2"}

## Remaining work

Human review of these experiment artifacts and commit approval. No commit is created by this runner.

## RTX 4070 repeat versus the archived RTX 3060 baseline

Compared 4 records; 0 within the unchanged tolerance. Protected source/data/archive files changed: 0. Full comparison: `docs/validation/gpu_baseline_2026-12-13.json`.
