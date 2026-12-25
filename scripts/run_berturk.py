"""Offline extensions 005 and 006. Run from the repository root as a module."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
import statistics
import subprocess

from scripts import analyze_f4 as f4
from scripts.describe_core_run import ROOT, require, write_table

MODEL = 'dbmdz/bert-base-turkish-cased'
REV = 'b6e1de16c983e0f2c70664591ea3f22810072608'
SNAPSHOT = ROOT / '.cache' / ('berturk-' + REV)
FILES = {
    'config.json': '3be8dbe74813f59a252773db34bd67640166d36c507ded3b06b55f91f05ce78a',
    'model.safetensors': '18e29c6c61a046ab18fa48aeec3dce1285b09c5648d9ba68da1474940b9a9fcd',
    'tokenizer_config.json': 'abb7cc8c813870875157e0dff63bc21bb521d4b5d3c35c2eb9facaee4fd9532f',
    'vocab.txt': 'ca72d2012b1e46ed42f5df2dc9675f9da0b37a481601785cb4dff91f67fcca65',
}
PLAN = ROOT / 'docs/berturk_addendum.md'
LOCK = PLAN.with_suffix('.lock.json')
RUNS = {'core': 'experiment_005_berturk_core', 'supplement': 'experiment_006_berturk_supplement'}


def now():
    return datetime.now(timezone.utc).isoformat()


def protocol():
    lock = f4.read(LOCK)
    require(lock['sha256'] == f4.engine.sha256(PLAN) ==
            '3e76a1abb4ef7689665a7a3fe48400079ad9f0357a68df247964a3227397eea1', 'Plan changed')
    return lock


def load_tokenizer():
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(SNAPSHOT, local_files_only=True, use_fast=True)
    require(tokenizer.is_fast and len(tokenizer) == 32000 and
            [tokenizer.cls_token_id, tokenizer.sep_token_id, tokenizer.mask_token_id] == [2, 3, 4],
            'Tokenizer mismatch')
    return tokenizer


def encode(tokenizer, sample):
    prefix, target = sample['prefix'], sample['target']
    enc = tokenizer(prefix + target, return_offsets_mapping=True, truncation=False)
    ids, offsets = enc['input_ids'], enc['offset_mapping']
    left = tokenizer(prefix, add_special_tokens=False)['input_ids']
    start = 1 + len(left)
    gold, spans = ids[start:-1], offsets[start:-1]
    tokens = tokenizer.convert_ids_to_tokens(gold)
    require(ids == [2] + left + gold + [3] and 0 < len(gold) and len(ids) <= 512
            and not set(ids[1:-1]).intersection(tokenizer.all_special_ids)
            and spans[0][0] == len(prefix) and spans[-1][1] == len(prefix + target)
            and all(a[1] == b[0] for a, b in zip(spans, spans[1:]))
            and all((prefix + target)[a:b] == t.removeprefix('##') for t, (a, b) in zip(tokens, spans)),
            'Target alignment: ' + sample['sample_id'])
    return dict(sample_id=sample['sample_id'], prefix_ids=left, target_ids=gold, pieces=tokens,
                spans=[list(s) for s in spans], token_count=len(gold))


def masks(left, gold):
    for i, value in enumerate(gold):
        yield [2] + left + gold[:i] + [4] * (len(gold) - i) + [3], 1 + len(left) + i, value


def measure(model, encoded):
    import torch
    logp, entropy, rank = [], [], []
    for ids, pos, value in masks(encoded['prefix_ids'], encoded['target_ids']):
        x = torch.tensor([ids], device=model.device)
        logits = model(input_ids=x, attention_mask=torch.ones_like(x)).logits[0, pos]
        require(logits.shape == (32000,) and logits.dtype == torch.float32, 'Unexpected MLM logits')
        lp = logits.log_softmax(-1)
        logp.append(lp[value].item())
        entropy.append(-(lp.exp() * lp).sum().item())
        rank.append(1 + (logits > logits[value]).sum().item())
    cost = -math.fsum(logp)
    result = dict(**encoded, logprobs=logp, entropies=entropy, ranks=rank, neg_pll_word_l2r=cost,
                  cost_per_piece=cost / len(logp), mean_entropy=statistics.mean(entropy))
    validate(result)
    return result


def validate(row):
    k = row['token_count']
    require(k > 0 and all(len(row[x]) == k for x in
                          ('logprobs', 'entropies', 'ranks', 'target_ids', 'spans', 'pieces'))
            and all(math.isfinite(x) and x <= 0 for x in row['logprobs'])
            and all(0 <= x <= math.log(32000) + 1e-5 for x in row['entropies'])
            and all(type(x) is int and 1 <= x <= 32000 for x in row['ranks'])
            and row['neg_pll_word_l2r'] == -math.fsum(row['logprobs'])
            and row['cost_per_piece'] == row['neg_pll_word_l2r'] / k
            and row['mean_entropy'] == statistics.mean(row['entropies']), 'Invalid score: ' + row['sample_id'])


def setup():
    import torch
    from transformers import AutoModelForMaskedLM
    for name, expected in FILES.items():
        with (SNAPSHOT / name).open('rb') as stream:
            from hashlib import file_digest
            require(file_digest(stream, 'sha256').hexdigest() == expected, name)
    torch.manual_seed(f4.SEED)
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision('highest')
    tokenizer = load_tokenizer()
    model, info = AutoModelForMaskedLM.from_pretrained(
        SNAPSHOT, local_files_only=True, use_safetensors=True, attn_implementation='eager',
        dtype=torch.float32, output_loading_info=True)
    require(not (info['missing_keys'] or info['mismatched_keys'] or info['error_msgs']) and
            set(info['unexpected_keys']) <= {head + '.' + part for head in
                ('cls.seq_relationship', 'bert.pooler.dense') for part in ('weight', 'bias')}, str(info))
    model.eval().to('cuda:0')
    device = torch.cuda.get_device_properties(0)
    env = dict(model_id=MODEL, revision=REV, snapshot_sha256=FILES, architecture=type(model).__name__,
               parameters=sum(p.numel() for p in model.parameters()), unused_keys=sorted(info['unexpected_keys']),
               missing_keys=[], tokenizer=type(tokenizer).__name__, tokenizer_revision=REV, cased=True,
               tokenizer_backend_sha256=sha256(tokenizer.backend_tokenizer.to_str().encode()).hexdigest(),
               vocab_size=len(tokenizer), specials=tokenizer.special_tokens_map,
               os=platform.platform(), python=platform.python_version(), cpu=platform.processor(),
               packages={name: version(name) for name in ('torch', 'transformers', 'tokenizers', 'safetensors',
                                                         'huggingface-hub', 'numpy', 'jsonschema')},
               device=str(model.device), gpu=device.name, gpu_memory_bytes=device.total_memory,
               capability=list(torch.cuda.get_device_capability()), cuda=torch.version.cuda,
               driver=subprocess.check_output(['nvidia-smi', '--query-gpu=driver_version',
                                               '--format=csv,noheader'], text=True).strip(),
               cudnn=torch.backends.cudnn.version(), dtype=str(model.dtype), attention='eager',
               deterministic=True, seed=f4.SEED, tf32=torch.backends.cuda.matmul.allow_tf32,
               eval_mode=not model.training, batch_size=1, cublas_workspace_config=':4096:8')
    return model, tokenizer, env


def run(root):
    import os
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
    import torch
    paths = {c: root / name / 'run_001' for c, name in RUNS.items()}
    require(root == ROOT / 'experiments' or root.is_relative_to(ROOT / '.cache'), 'Output location')
    require(not any(p.exists() for p in paths.values()), 'Choose a fresh output root')
    lock, archives = protocol(), f4.verify()
    model, tokenizer, env = setup()
    with torch.inference_mode():
        for cohort, (records, design, _, original) in archives.items():
            start = now()
            require(start > lock['created_utc'], 'Protocol timestamp')
            rows, seen = [], {}
            for record in records:
                encoded = encode(tokenizer, record['sample'])
                row = measure(model, encoded)
                if row['token_count'] not in seen:
                    require(measure(model, encoded) == row, 'Repeatability failed')
                    seen[row['token_count']] = row['sample_id']
                rows.append(row)
            by_id = {r['sample_id']: r for r in rows}
            require(len(by_id) == len(records), 'Duplicate samples')
            equal = 0
            for p in design:
                lo, hi = (by_id[p[key + '_sample_id']] for key in ('lower', 'higher'))
                require(lo['prefix_ids'] == hi['prefix_ids'], 'Prefix mismatch')
                if lo['token_count'] == hi['token_count']:
                    require(lo['entropies'][0] == hi['entropies'][0], 'Shared first-mask entropy')
                    equal += 1
            dest = paths[cohort]
            dest.mkdir(parents=True)
            with (dest / 'results.jsonl').open('x', encoding='utf-8', newline='\n') as stream:
                for row in rows:
                    stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
            write_table(dest / 'results.csv', rows)
            f4.save(dest / 'metadata.json', dict(
                experiment=RUNS[cohort], cohort=cohort, status='ok', method='target-only PLL-word-l2r',
                protocol=lock, started_utc=start, finished_utc=now(), runtime=env,
                frozen_manifest=original['readiness']['manifest_file_sha256'],
                frozen_inputs=original['readiness']['input_sha256'], source_sha256=f4.hashes(
                    [PLAN, LOCK, Path(__file__), ROOT / 'scripts/analyze_f4.py']),
                count=len(rows), token_counts=dict(Counter(r['token_count'] for r in rows)),
                positions=sum(r['token_count'] for r in rows), exact_repeats_by_k=seen,
                identical_first_entropy_equal_k=equal,
                output_sha256={p.name: f4.engine.sha256(p) for p in dest.iterdir()}))
            print(cohort, len(rows), 'validated', seen, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, default=ROOT / 'experiments')
    run(parser.parse_args().output_root.resolve())
