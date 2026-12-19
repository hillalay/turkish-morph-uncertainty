"""Check/seal/run controlled v2 inputs without changing the historical pilot."""

from __future__ import annotations

import argparse
from collections import Counter
import copy
import csv
from datetime import datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess

from turkish_llm_morphology.models.nafie import MODEL_ID, REVISION, load_nafie, cuda_memory
from turkish_llm_morphology.morphology.dataset import record_sha256
from turkish_llm_morphology.result_contract import RESULT_V3_SCHEMA_ID, v3_result_config
from turkish_llm_morphology.token_boundary import TOKENIZATION_SETTINGS
from turkish_llm_morphology.token_nll import evaluate_sample

if __package__:
    from . import build_controlled_dataset as controlled
    from . import run_morphology_baseline as baseline
    from .validate_dataset import ROOT, read_jsonl, validate_result_records
else:
    import build_controlled_dataset as controlled
    import run_morphology_baseline as baseline
    from validate_dataset import ROOT, read_jsonl, validate_result_records


CONFIG = ROOT / 'configs/controlled_experiment.v1.json'
INPUT_NAMES = ('dataset.jsonl', 'groups.json', 'analyses.jsonl', 'summary.json',
               'review_sheet.csv', 'review.json', 'metadata.json')
ROW_FIELDS = ('sample_id', 'controlled_record_sha256', 'status', 'model_result', 'error')


def now():
    return datetime.now(timezone.utc).isoformat()


def workspace_path(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT.resolve()) or path == ROOT.resolve():
        raise ValueError('Paths must refer to a separate location within this repository')
    return path


def input_hashes(directory):
    return {name: controlled.sha256(directory / name) for name in INPUT_NAMES}


def config_problems(config, *, include_release=True):
    problems = []
    if (set(config) != {'config_version', 'experiment_id', 'dataset_dir', 'plan_path', 'dataset_release', 'protocol', 'compute'}
            or config['config_version'] != 'controlled-experiment-v1'):
        raise ValueError('Unsupported experiment configuration')
    if not controlled.IDENTIFIER.fullmatch(config['experiment_id']):
        raise ValueError('Invalid experiment identifier')
    for key in ('dataset_dir', 'plan_path'):
        workspace_path(config[key])
    compute = config['compute']
    if (set(compute) != {'model_id', 'model_revision', 'profile', 'allowed_gpu_names', 'reference_policy'}
            or compute['model_id'] != MODEL_ID or compute['model_revision'] != REVISION
            or compute['profile'] != 'single_cuda_fp16_logsoftmax_fp32_v1'
            or compute['reference_policy'] != 'historical_four_strict'):
        raise ValueError('Unsupported compute settings; historical reference tolerance is fixed')
    devices = compute['allowed_gpu_names']
    if not isinstance(devices, list) or any(not isinstance(name, str) or not name.strip() for name in devices):
        raise ValueError('GPU names must be explicit non-empty strings')
    if not devices:
        problems.append('No compute GPU/profile decision has been recorded')
    protocol = config['protocol']
    if set(protocol) != {'path', 'version', 'status', 'document_sha256', 'primary_metric', 'reviewers'}:
        raise ValueError('Unexpected protocol fields')
    document = workspace_path(protocol['path'])
    if protocol['status'] not in ('draft', 'accepted') or not isinstance(protocol['version'], str) or not protocol['version'].strip():
        raise ValueError('Invalid protocol status/version')
    if protocol['status'] != 'accepted':
        problems.append('Research protocol is still a draft')
    digest = __import__('hashlib').sha256(document.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
    if protocol['document_sha256'] != digest:
        problems.append('Accepted protocol document hash is missing or stale')
    if protocol['primary_metric'] not in ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy'):
        problems.append('Primary metric decision is missing')
    reviewers = protocol['reviewers']
    if not isinstance(reviewers, list):
        raise ValueError('Protocol reviewers must be a list of explicit decisions')
    names = []
    for entry in reviewers:
        if (not isinstance(entry, dict) or set(entry) != {'reviewer', 'reviewed_at', 'decision'}
                or not isinstance(entry['reviewer'], str) or not entry['reviewer'].strip()
                or entry['decision'] != 'accepted' or not isinstance(entry['reviewed_at'], str)):
            raise ValueError('Invalid protocol reviewer decision')
        date = datetime.fromisoformat(entry['reviewed_at'])
        if date.tzinfo is None or date.utcoffset() is None:
            raise ValueError('Reviewer dates must include a timezone')
        names.append(entry['reviewer'].strip().casefold())
    if len(names) != len(set(names)):
        raise ValueError('Repeated names are not independent protocol reviews')
    if len(names) < 2:
        problems.append('Two explicit team protocol reviews have not been recorded')
    release = config['dataset_release']
    if set(release) != {'status', 'manifest_sha256'} or release['status'] not in ('candidate', 'frozen'):
        raise ValueError('Invalid dataset release fields')
    if include_release and release['status'] != 'frozen':
        problems.append('Dataset release has not been frozen')
    return problems


def prepare(config_path=CONFIG, *, include_release=True):
    config_path = workspace_path(config_path)
    config = json.loads(config_path.read_bytes())
    problems = config_problems(config, include_release=include_release)
    directory = workspace_path(config['dataset_dir'])
    plan = workspace_path(config['plan_path'])
    # Real morphology/tokenizer reconstruction plus exact provenance checks.
    checks = controlled.run(plan, directory, check=True)
    records = read_jsonl(directory / 'dataset.jsonl')
    groups = json.loads((directory / 'groups.json').read_bytes())
    review = json.loads((directory / 'review.json').read_bytes())
    controlled.validate_review(records, groups, review)
    statuses = Counter(entry['status'] for entry in review['samples'])
    if statuses.get('approved', 0) != len(records):
        problems.append(f"Dataset human review incomplete: {statuses.get('pending', 0)} pending, {statuses.get('rejected', 0)} rejected")
    hashes = input_hashes(directory)
    manifest = record_sha256(hashes)
    if include_release and config['dataset_release']['manifest_sha256'] != manifest:
        problems.append('Frozen dataset manifest hash is missing or stale')
    report = {'ready': not problems, 'blockers': problems, 'dataset_version': records[0]['dataset_version'],
              'sample_count': len(records), 'human_review': dict(statuses),
              'manifest_sha256': manifest, 'input_sha256': hashes,
              'config_sha256': controlled.sha256(config_path), 'config_path': str(config_path.relative_to(ROOT)),
              'model_loaded': False, 'inference_performed': False,
              'reference_policy': config['compute']['reference_policy']}
    return config, records, groups, report


def seal_config(config_path, output):
    config, _, _, report = prepare(config_path, include_release=False)
    if report['blockers']:
        raise ValueError('; '.join(report['blockers']))
    sealed = copy.deepcopy(config)
    sealed['dataset_release'] = {'status': 'frozen', 'manifest_sha256': report['manifest_sha256']}
    output = workspace_path(output)
    # A new immutable execution config; source data/review files remain untouched.
    with output.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(controlled.json_text(sealed))
    return output


def csv_rows(rows):
    import io
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=ROW_FIELDS, lineterminator='\n')
    writer.writeheader()
    writer.writerows({key: baseline.encode(row[key]) for key in ROW_FIELDS} for row in rows)
    return stream.getvalue()


def read_csv_rows(path):
    with path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(ROW_FIELDS):
            raise ValueError('Controlled result CSV columns differ')
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError('Malformed controlled CSV row')
            rows.append({key: json.loads(value) for key, value in row.items()})
    return rows


def validate_rows(rows, records, config_id):
    by_id = {r['sample']['sample_id']: r for r in records}
    seen = set()
    for row in rows:
        if set(row) != set(ROW_FIELDS) or row['sample_id'] not in by_id or row['sample_id'] in seen:
            raise ValueError('Unknown, duplicate or malformed result row')
        sample_id = row['sample_id']
        seen.add(sample_id)
        if row['controlled_record_sha256'] != record_sha256(by_id[sample_id]):
            raise ValueError('Result is bound to a different controlled record')
        result = row['model_result']
        if row['status'] == 'computation_error':
            if result is not None or not isinstance(row['error'], dict) or not row['error'].get('message'):
                raise ValueError('Computation error must have no metrics and an explicit reason')
        else:
            if result is None or result['schema_id'] != RESULT_V3_SCHEMA_ID or result['evaluation_config_id'] != config_id:
                raise ValueError('Missing or inconsistent v3 result identity')
            validate_result_records([result], [by_id[sample_id]['sample']])
            if result['sample_id'] != sample_id or row['status'] != result['status'] or row['error'] != result['error']:
                raise ValueError('Result row and v3 payload disagree')
            frozen = by_id[sample_id]['tokenization']
            if row['status'] == 'ok' and (result['token_count'] != frozen['token_count']
                                           or result['alignment'] != frozen['alignment']):
                raise ValueError('Result tokenization differs from the frozen controlled record')
    counts = Counter(row['status'] for row in rows)
    return {'successful_count': counts.get('ok', 0),
            'alignment_error_count': counts.get('alignment_error', 0),
            'computation_error_count': counts.get('computation_error', 0),
            'not_attempted_sample_ids': sorted(set(by_id) - seen),
            'expected_count': len(records), 'persisted_count': len(rows)}


def ensure_tokenizer_matches(tokenizer, records):
    for record in records:
        if controlled.tokenize_record(tokenizer, record['sample']) != record['tokenization']:
            raise ValueError('Runtime tokenizer does not reproduce the frozen input IDs')


def run_experiment(config_path, output):
    config, records, groups, ready = prepare(config_path)
    if not ready['ready']:
        raise ValueError('Experiment not ready: ' + '; '.join(ready['blockers']))
    output = workspace_path(output)
    inputs = workspace_path(config['dataset_dir'])
    if output.is_relative_to(inputs) or inputs.is_relative_to(output):
        raise ValueError('Experiment output must be separate from input data')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(exist_ok=False)
    samples = [record['sample'] for record in records]
    metadata = {'experiment_id': config['experiment_id'], 'status': 'running', 'started_at_utc': now(),
                'config': config, 'readiness': ready, 'result_config': None,
                'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'source_sha256': {path.relative_to(ROOT).as_posix(): controlled.sha256(path) for path in (
                    Path(__file__).resolve(), ROOT / 'src/turkish_llm_morphology/token_nll.py',
                    ROOT / 'src/turkish_llm_morphology/result_contract.py',
                    ROOT / 'src/turkish_llm_morphology/models/nafie.py')},
                'comparison_group_count': len(groups), 'reference_controls_passed': False}
    baseline.save_metadata(output, metadata)
    try:
        with (output / 'results.jsonl').open('x', encoding='utf-8', newline='\n') as journal:
            import torch
            if not torch.cuda.is_available():
                raise RuntimeError('CUDA unavailable; CPU fallback is disabled')
            device = torch.cuda.get_device_name(0)
            if device not in config['compute']['allowed_gpu_names']:
                raise RuntimeError('GPU is not part of the recorded compute decision')
            torch.cuda.set_device(0)
            metadata['environment'] = {'python': platform.python_version(), 'platform': platform.platform(),
                                       'gpu': device, 'cuda': torch.version.cuda,
                                       'packages': {name: version(name) for name in ('torch', 'transformers', 'tokenizers')}}
            metadata['memory_before_load'] = cuda_memory()
            model, tokenizer, load_info = load_nafie()
            metadata['model_load'] = load_info
            ensure_tokenizer_matches(tokenizer, records)
            token_config = {'tokenizer_id': MODEL_ID, 'tokenizer_revision': REVISION,
                            'transformers_version': version('transformers'), 'tokenizers_version': version('tokenizers'),
                            **TOKENIZATION_SETTINGS}
            identity = v3_result_config(token_config)
            metadata['result_config'] = identity
            references = []
            # Preserve the original gate and tolerance before ANY main sample.
            with (output / 'reference_controls.jsonl').open('x', encoding='utf-8', newline='\n') as controls:
                for sample in baseline.preflight()[:4]:
                    result = evaluate_sample(model, tokenizer, sample, token_config, result_schema_id=RESULT_V3_SCHEMA_ID)
                    validate_result_records([result], [sample])
                    row = {**sample, 'status': result['status'], 'model_result': result}
                    controls.write(baseline.encode(row) + '\n')
                    controls.flush()
                    os.fsync(controls.fileno())
                    references.append(row)
            metadata['reference_comparisons'] = baseline.compare_references(references)
            if not all(check['pass'] for check in metadata['reference_comparisons']):
                raise RuntimeError('Historical four-reference mismatch; no main inference attempted')
            metadata['reference_controls_passed'] = True
            baseline.save_metadata(output, metadata)
            for record in records:
                sample = record['sample']
                row = {'sample_id': sample['sample_id'], 'controlled_record_sha256': record_sha256(record),
                       'status': 'computation_error', 'model_result': None, 'error': None}
                try:
                    result = evaluate_sample(model, tokenizer, sample, token_config, result_schema_id=RESULT_V3_SCHEMA_ID)
                    validate_result_records([result], [sample])
                    row.update(status=result['status'], model_result=result, error=result['error'])
                except Exception as exc:
                    row['error'] = {'type': type(exc).__name__, 'message': str(exc) or type(exc).__name__}
                journal.write(baseline.encode(row) + '\n')
                journal.flush()
                os.fsync(journal.fileno())
    except (Exception, KeyboardInterrupt) as exc:
        metadata['status'] = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'error'
        metadata['error'] = {'type': type(exc).__name__, 'message': str(exc) or type(exc).__name__}
    rows = read_jsonl(output / 'results.jsonl')
    (output / 'results.csv').write_text(csv_rows(rows), encoding='utf-8', newline='\n')
    try:
        counts = validate_rows(rows, records, (metadata['result_config'] or {}).get('evaluation_config_id'))
        metadata['coverage'] = counts
        if read_csv_rows(output / 'results.csv') != rows:
            raise ValueError('Persisted CSV/JSONL disagree')
        if input_hashes(inputs) != ready['input_sha256'] or controlled.sha256(workspace_path(config_path)) != ready['config_sha256']:
            raise ValueError('Frozen inputs or execution config changed during the experiment')
        if metadata['status'] == 'running':
            metadata['status'] = 'ok' if counts['successful_count'] == len(records) else 'validation_failed'
    except Exception as exc:
        metadata['status'] = 'validation_failed'
        metadata['validation_error'] = str(exc)
    metadata['finished_at_utc'] = now()
    metadata['output_sha256'] = {name: controlled.sha256(output / name) for name in
                                  ('results.jsonl', 'results.csv', 'reference_controls.jsonl') if (output / name).exists()}
    baseline.save_metadata(output, metadata)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=CONFIG)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run', action='store_true', help='execute only with reviewed, sealed inputs')
    mode.add_argument('--seal-to', type=Path, help='write a NEW execution config after real reviews/protocol decisions')
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.run and args.output_dir is None or args.output_dir and not args.run:
        parser.error('--run and --output-dir must be used together')
    try:
        if args.seal_to:
            print(seal_config(args.config, args.seal_to))
        elif args.run:
            report = run_experiment(args.config, args.output_dir)
            print(controlled.json_text(report))
            return 0 if report['status'] == 'ok' else 1
        else:
            _, _, _, report = prepare(args.config)
            print(controlled.json_text(report))
            return 0 if report['ready'] else 2
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Controlled experiment failed: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
