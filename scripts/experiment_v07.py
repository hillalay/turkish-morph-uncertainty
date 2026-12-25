"""Fail-closed v0.7 inputs and the shared single-cohort measurement journal."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

if __package__:
    from . import run_controlled_experiment as legacy, runtime_v07 as runtime
else:
    import run_controlled_experiment as legacy
    import runtime_v07 as runtime

ROOT = legacy.ROOT
sha256 = legacy.controlled.sha256
RELEASES = ROOT / 'data/releases/protocol_v0.7'
# SHA-256 of each complete release document, independent of the input-map hash.
RELEASE_HASHES = {
    'core': '559a2fee1fa6bb068ed0213f8f65b46a4692045e4b1e8d06375ba78b0b6f6d95',
    'supplement': '5281af01e3751251ffec6eaecdff160abe9ed82bae92d5724b17b41b1d5d6496',
}
EXPERIMENTS = {'core': 'experiment_003_controlled_morphology',
               'supplement': 'experiment_004_length_matched_supplement'}


def verify_inputs(cohort):
    manifest = RELEASES / cohort / 'manifest.json'
    if sha256(manifest) != RELEASE_HASHES[cohort]:
        raise ValueError('Frozen release document changed')
    release = json.loads(manifest.read_bytes())
    directory = manifest.parent / 'inputs'
    if directory.resolve() != directory or any(p.is_symlink() or not p.is_file() for p in directory.iterdir()):
        raise ValueError('Frozen input paths must be regular files')
    hashes = {p.name: sha256(p) for p in directory.iterdir()}
    if hashes != release['input_sha256'] or legacy.record_sha256(hashes) != release['manifest_sha256']:
        raise ValueError('Frozen input set or SHA-256 changed')
    return release


def check_config(cohort, config, release):
    problems = legacy.config_problems(config)
    if problems:
        raise ValueError('; '.join(problems))
    protocol = release['protocol']
    expected = {key: protocol[key] for key in ('path', 'version', 'status', 'document_sha256', 'reviewers')}
    expected['primary_metric'] = 'word_nll'
    if (config['protocol'] != expected or config['compute']['allowed_gpu_names'] != [runtime.GPU]
            or config['experiment_id'] != EXPERIMENTS[cohort]
            or config['dataset_dir'] != release['dataset_dir']
            or config['dataset_release'] != {k: release[k] for k in ('status', 'manifest_sha256')}):
        raise ValueError('Configuration differs from the accepted protocol or frozen cohort')
    metadata = json.loads((ROOT / config['dataset_dir'] / 'metadata.json').read_bytes())
    sources = metadata.get('source_sha256') or metadata['source_sha256_lf']
    if config['plan_path'] not in {p for p in sources if p.startswith('data/design/')}:
        raise ValueError('Plan is not bound to this release')


def prepare(cohort, load_design):
    # Transformers resolves its dynamic module cache on the first tokenizer import.
    os.environ['HF_MODULES_CACHE'] = str(ROOT / '.cache/huggingface/modules')
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = runtime.WORKSPACE
    path = ROOT / f'configs/{cohort}_experiment.v0.7.json'
    config_hash = sha256(path)
    config = json.loads(path.read_bytes())
    release = verify_inputs(cohort)
    check_config(cohort, config, release)
    directory = ROOT / release['dataset_dir']
    records, comparisons = load_design(path, directory)
    review = json.loads((directory / 'review.json').read_bytes())
    if (len(records) != release['sample_count'] or len(comparisons) != release['comparison_count']
            or len({c['contrast_id'] for c in comparisons}) != len(comparisons)
            or {r['dataset_version'] for r in records} != {release['dataset_version']}
            or Counter(r['status'] for r in review['samples']) != {'approved': len(records)}
            or Counter(r['reviewer'] for r in review['samples']) != release['approved_by_reviewer']):
        raise ValueError('Unexpected sample, comparison or approval coverage')
    if sha256(path) != config_hash or verify_inputs(cohort) != release:
        raise ValueError('Execution inputs changed during preparation')
    ready = dict(ready=True, cohort=cohort, release_id=release['release_id'],
                 dataset_version=release['dataset_version'], sample_count=len(records),
                 comparison_count=len(comparisons), approved=len(review['samples']),
                 config_path=path.relative_to(ROOT).as_posix(), config_sha256=config_hash,
                 manifest_file_sha256=RELEASE_HASHES[cohort], manifest_sha256=release['manifest_sha256'],
                 input_sha256=release['input_sha256'], model_loaded=False, inference_performed=False)
    return config, records, ready


def verify_unchanged(prepared):
    config, _, ready = prepared
    release = verify_inputs(ready['cohort'])
    check_config(ready['cohort'], config, release)
    if sha256(ROOT / ready['config_path']) != ready['config_sha256']:
        raise ValueError('Execution config changed')


def measure(output, prepared, score, metadata):
    config, records, ready = prepared
    if not metadata['reference_controls_passed']:
        raise RuntimeError('Cannot measure without four passing controls')
    verify_unchanged(prepared)
    with (output / 'results.jsonl').open('x', encoding='utf-8', newline='\n') as journal:
        for record in records:
            sample = record['sample']
            row = dict(sample_id=sample['sample_id'], controlled_record_sha256=legacy.record_sha256(record),
                       status='computation_error', model_result=None, error=None)
            try:
                result = score(sample)
            except (RuntimeError, ValueError) as exc:
                row['error'] = dict(type=type(exc).__name__, message=str(exc) or type(exc).__name__)
            else:
                legacy.validate_result_records([result], [sample])
                row.update(status=result['status'], model_result=result, error=result['error'])
            runtime.append_row(journal, row)


def run_experiment(prepared, output):
    config, records, ready = prepared
    output = legacy.workspace_path(output)
    # A run ID is a new subdirectory of the experiment-specific archive.
    if output.parent != ROOT / 'experiments' / config['experiment_id']:
        raise ValueError('Use a new run directory under experiments/' + config['experiment_id'])
    output.mkdir(parents=True, exist_ok=False)
    meta = dict(experiment_id=config['experiment_id'], config=config, readiness=ready,
                status='running', started_at_utc=legacy.now(), reference_controls_passed=False,
                git_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip())
    legacy.baseline.save_metadata(output, meta)
    try:
        score = runtime.start([prepared], meta)
        runtime.references(output, score, meta)
        measure(output, prepared, score, meta)
        meta['status'] = 'ok'
    except (Exception, KeyboardInterrupt) as exc:
        meta['status'] = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'error'
        meta['error'] = dict(type=type(exc).__name__, message=str(exc))
    try:
        journal = output / 'results.jsonl'
        rows = legacy.read_jsonl(journal) if journal.exists() else []
        (output / 'results.csv').write_text(legacy.csv_rows(rows), encoding='utf-8', newline='\n')
        if legacy.read_csv_rows(output / 'results.csv') != rows:
            raise ValueError('Persisted CSV and JSONL disagree')
        counts = legacy.validate_rows(rows, records, meta.get('result_config', {}).get('evaluation_config_id'))
        meta['coverage'] = counts
        verify_unchanged(prepared)
        if meta['status'] == 'ok' and counts['successful_count'] != len(records):
            meta['status'] = 'validation_failed'
    except Exception as exc:
        meta.update(status='validation_failed', validation_error=str(exc))
    meta['finished_at_utc'] = legacy.now()
    meta['output_sha256'] = {p.name: sha256(p) for p in output.iterdir() if p.name != 'metadata.json'}
    legacy.baseline.save_metadata(output, meta)
    return meta


def cli(prepare_cohort):
    parser = argparse.ArgumentParser(description='Validate inputs by default. Measurement requires both flags.')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.run != bool(args.output_dir):
        parser.error('--run and --output-dir must be used together')
    prepared = prepare_cohort()
    if not args.run:
        print(legacy.controlled.json_text(prepared[2]))
        return 0
    report = run_experiment(prepared, args.output_dir)
    print(legacy.controlled.json_text(report))
    return 0 if report['status'] == 'ok' else 1
