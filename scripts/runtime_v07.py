"""One pinned runtime and an immediate-stop historical gate for both v0.7 cohorts."""

import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess

if __package__:
    from . import run_controlled_experiment as runner
else:
    import run_controlled_experiment as runner

baseline = runner.baseline
GPU = 'NVIDIA GeForce RTX 3060 Laptop GPU'
PILOT = baseline.SPRINT2_OUTPUT / 'metadata.json'
WORKSPACE = ':4096:8'


def append_row(stream, row):
    stream.write(baseline.encode(row) + '\n')
    stream.flush()
    os.fsync(stream.fileno())


def environment(torch, pilot, meta):
    if not torch.cuda.is_available() or torch.cuda.get_device_name(0) != GPU:
        raise RuntimeError('Required RTX 3060 Laptop GPU unavailable on cuda:0')
    torch.cuda.set_device(0)
    packages = ('torch', 'transformers', 'tokenizers', 'huggingface_hub', 'safetensors')
    env = dict(python=platform.python_version(), platform=platform.platform(),
               cuda_runtime=torch.version.cuda, cuda_available=True,
               **{k: version(k) for k in packages})
    meta['environment'] = env
    if env != pilot['environment'] or GPU != pilot['gpu']:
        raise RuntimeError('Runtime differs from Experiment 002')
    meta['gpu'] = dict(name=GPU, capability=list(torch.cuda.get_device_capability(0)),
                       memory_bytes=torch.cuda.get_device_properties(0).total_memory,
                       driver=subprocess.check_output(['nvidia-smi', '--query-gpu=driver_version',
                                                       '--format=csv,noheader', '-i', '0'], text=True).strip(),
                       cudnn=torch.backends.cudnn.version())
    torch.manual_seed(0)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    cuda = torch.backends.cuda
    meta['compute_settings'] = dict(
        seed=torch.initial_seed(), deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
        deterministic_warn_only=torch.is_deterministic_algorithms_warn_only_enabled(),
        cudnn_deterministic=torch.backends.cudnn.deterministic, cudnn_benchmark=torch.backends.cudnn.benchmark,
        cublas_workspace_config=os.environ['CUBLAS_WORKSPACE_CONFIG'],
        fp16_reduced_precision_reduction=cuda.matmul.allow_fp16_reduced_precision_reduction,
        matmul_tf32=cuda.matmul.allow_tf32, cudnn_tf32=torch.backends.cudnn.allow_tf32,
        flash_sdp_enabled=cuda.flash_sdp_enabled(), efficient_sdp_enabled=cuda.mem_efficient_sdp_enabled(),
        math_sdp_enabled=cuda.math_sdp_enabled(), cudnn_sdp_enabled=cuda.cudnn_sdp_enabled(),
        math_sdp_reduced_precision=cuda.fp16_bf16_reduction_math_sdp_allowed(),
        batch_size=1, sampling=False)
    if (not torch.are_deterministic_algorithms_enabled() or torch.is_deterministic_algorithms_warn_only_enabled()
            or torch.backends.cudnn.benchmark or not torch.backends.cudnn.deterministic
            or os.environ['CUBLAS_WORKSPACE_CONFIG'] != WORKSPACE):
        raise RuntimeError('Deterministic runtime settings unavailable')


def start(prepared, meta):
    """Verify both identities before scoring. Frozen records are only tokenized here."""
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = WORKSPACE
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    import torch

    pilot = json.loads(PILOT.read_bytes())
    environment(torch, pilot, meta)
    token_config = dict(tokenizer_id=runner.MODEL_ID, tokenizer_revision=runner.REVISION,
                        transformers_version=version('transformers'), tokenizers_version=version('tokenizers'),
                        **runner.TOKENIZATION_SETTINGS)
    identity = runner.v3_result_config(token_config)
    if identity != pilot['result_config'] or any(
            cfg['compute'] != prepared[0][0]['compute'] or cfg['compute']['profile'] != pilot['scoring_profile']
            for cfg, _, _ in prepared):
        raise RuntimeError('Incompatible scoring or tokenizer profiles')
    meta['result_config'] = identity
    meta['source_sha256'] = {p.relative_to(runner.ROOT).as_posix(): baseline.sha256(p) for p in [
        Path(__file__).resolve(), Path(runner.__file__).resolve(), Path(baseline.__file__).resolve(),
        *(runner.ROOT / 'scripts' / name for name in ('experiment_v07.py', 'run_core_experiment.py',
          'run_supplementary_experiment.py', 'check_v07_references.py')),
        *(runner.ROOT / 'src/turkish_llm_morphology' / name for name in
          ('token_nll.py', 'result_contract.py', 'token_boundary.py', 'models/nafie.py'))]}
    model, tokenizer, loading = runner.load_nafie()
    meta['model_load'] = loading
    arch = dict(model_class=type(model).__name__, config_class=type(model.config).__name__,
                model_type=model.config.model_type, architectures=model.config.architectures,
                tokenizer_class=type(tokenizer).__name__, model_dtype=str(next(model.parameters()).dtype),
                parameter_count=sum(p.numel() for p in model.parameters()),
                config_dimensions={key: getattr(model.config, key)
                                   for key in pilot['runtime_architecture']['config_dimensions']})
    meta['runtime_architecture'] = arch
    if (loading['verified_sha256'] != pilot['verified_sha256'] or any(loading['loading_info'].values())
            or arch != pilot['runtime_architecture'] or any(module.training for module in model.modules())
            or any(p.device != torch.device('cuda:0') or p.dtype != torch.float16 for p in model.parameters())):
        raise RuntimeError('Model snapshot, architecture, eval mode or CUDA FP16 mismatch')
    backend = hashlib.sha256(tokenizer.backend_tokenizer.to_str().encode()).hexdigest()
    meta.update(eval_mode=True, tokenizer_backend_sha256=backend, tokenizer_checks={})
    for cfg, records, ready in prepared:
        frozen = json.loads((runner.ROOT / cfg['dataset_dir'] / 'metadata.json').read_bytes())['tokenizer']
        if (not tokenizer.is_fast or backend != frozen['backend_sha256']
                or frozen['model_id'] != runner.MODEL_ID or frozen['revision'] != runner.REVISION
                or frozen['settings'] != runner.TOKENIZATION_SETTINGS
                or frozen['measurement_policy'] != identity['measurement_config']['measurement_policy']):
            raise RuntimeError('Tokenizer identity mismatch')
        runner.ensure_tokenizer_matches(tokenizer, records)
        meta['tokenizer_checks'][ready['cohort']] = len(records)

    def evaluate(sample):
        if model.training:
            raise RuntimeError('Model left evaluation mode')
        return runner.evaluate_sample(model, tokenizer, sample, token_config,
                                      result_schema_id=runner.RESULT_V3_SCHEMA_ID)

    def score(sample):
        if sample['sample_id'] not in baseline.REFERENCES:
            return evaluate(sample)
        # Observe the actual ATen attention dispatch without selecting a backend
        # or performing an additional forward.
        with torch.autograd.profiler.profile(use_kineto=False) as trace:
            result = evaluate(sample)
        meta.setdefault('reference_sdpa_operators', {})[sample['sample_id']] = sorted({
            event.name for event in trace.function_events if 'scaled_dot_product' in event.name})
        return result
    return score


def references(output, score, meta):
    """Only the four pilot controls, in order. A failed check stops the next forward."""
    pilot = json.loads(PILOT.read_bytes())
    for name, expected in pilot['input_sha256'].items():
        if baseline.sha256(runner.ROOT / name.replace('\\', '/')) != expected:
            raise ValueError('Historical pilot input changed')
    samples = baseline.preflight()[:4]
    expected = {r['sample_id']: (r['target'], r['expected_token_count'], r['expected_word_nll'],
                                  r['expected_normalized_nll']) for r in pilot['reference_comparisons']}
    if (baseline.REFERENCES != expected or len(expected) != 4
            or [s['sample_id'] for s in samples] != list(expected)
            or baseline.REFERENCE_TOLERANCE != pilot['reference_tolerance']
            or baseline.REFERENCE_TOLERANCE != {'abs_tol': 1e-4, 'rel_tol': 1e-5}):
        raise ValueError('Historical references or tolerances changed')
    meta.update(reference_controls_passed=False, reference_tolerance=baseline.REFERENCE_TOLERANCE,
                reference_comparisons=[], pilot_input_sha256=pilot['input_sha256'])
    path = output / 'reference_controls.jsonl'
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        for sample in samples:
            result = score(sample)
            row = {**sample, 'status': result['status'], 'model_result': result}
            append_row(stream, row)
            runner.validate_result_records([result], [sample])
            if (result['sample_id'] != sample['sample_id']
                    or result['evaluation_config_id'] != meta['result_config']['evaluation_config_id']):
                raise ValueError('Historical control identity mismatch')
            check = next(r for r in baseline.compare_references([row]) if r['sample_id'] == sample['sample_id'])
            meta['reference_comparisons'].append(check)
            baseline.save_metadata(output, meta)
            if not check['pass']:
                raise RuntimeError('Historical reference failed: ' + sample['sample_id'])
    persisted = runner.read_jsonl(path)
    if (len(persisted) != 4 or baseline.compare_references(persisted) != meta['reference_comparisons']):
        raise ValueError('Persisted reference controls differ')
    meta['reference_controls_passed'] = True
    baseline.save_metadata(output, meta)
