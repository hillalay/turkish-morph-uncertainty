"""F2.1. Read-only input audit and independent full-vocabulary CUDA probes for core run_001.

Run from the repository root with python -B -m scripts.diagnose_first_entropy.
Creates a fresh .cache directory. Only the diagnostic tables need to be retained.
"""
from collections import Counter
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from scripts import describe_core_run as desc, run_core_experiment, runtime_v07 as rt
from scripts.describe_core_run import ROOT, require

H = 'first_token_predictive_entropy'


def protected():
    extra = [*desc.OUTPUT.iterdir(), *desc.engine.RELEASES.rglob('*')]
    return {**desc.source_hashes(), **{p.relative_to(ROOT).as_posix(): desc.engine.sha256(p)
                                      for p in sorted(extra) if p.is_file()}}


def verify(records, groups, rows, archived):
    samples = desc.join_samples(records, rows)
    pairs = desc.contrasts(records, groups, samples)
    tokens = {r['sample']['sample_id']: r['tokenization'] for r in records}
    for row in rows:
        sid, result = row['sample_id'], row['model_result']
        t = tokens[sid]
        require(all(result[k] == v for k, v in archived['result_config'].items()), sid)
        require(result['alignment'] == t['alignment'] and
                result['token_count'] == len(t['target_token_ids']) and
                result['alignment']['target_token_indices'][0] == len(t['prefix_token_ids']), sid)
    with (desc.OUTPUT / 'paired_differences.csv').open(encoding='utf-8', newline='') as stream:
        previous = list(csv.DictReader(stream))
    require(len(previous) == len(pairs), 'F2 pair count')
    for p, orig in zip(pairs, previous, strict=True):
        a, b = p['lower_sample_id'], p['higher_sample_id']
        require(all(p[k] == orig[k] for k in ('contrast_id', 'lower_sample_id', 'higher_sample_id'))
                and p['delta_' + H] == float(orig['delta_' + H]), p['contrast_id'])
        require(samples[a]['prefix'] == samples[b]['prefix'] and
                tokens[a]['prefix_token_ids'] == tokens[b]['prefix_token_ids'], p['contrast_id'])
    return samples, pairs, tokens


def start(prepared, archived, work):
    # Retain the real model for independent forwards while using the unmodified startup checks.
    loaded = []
    load = rt.runner.load_nafie

    def capture():
        result = load()
        loaded.append(result[0])
        return result

    live = {}
    with patch.object(rt.runner, 'load_nafie', capture):
        score = rt.start([prepared], live)
    rt.references(work, score, live)
    for key, value in live.items():
        require(value == archived[key], 'Runtime or reference mismatch: ' + key)
    return loaded[0], live


def predict(model, prefix, suffix):
    import torch
    ids = torch.tensor([prefix + suffix], device=model.device, dtype=torch.long)
    out = model(input_ids=ids, attention_mask=torch.ones_like(ids),
                return_dict=True, output_hidden_states=False)
    # Recreate the original K-row layout. Prefix-only has a single prediction row.
    k = max(1, len(suffix))
    z = out.logits[0, len(prefix)-1:len(prefix)-1+k]
    require(z.shape == (k, 65536) and z.dtype == torch.float16, 'Unexpected logits')
    lp = torch.log_softmax(z.float(), dim=-1)
    terms = lp.exp() * lp
    h = -terms.sum(-1)
    require(torch.isfinite(h).all().item(), 'Nonfinite distribution')
    return z[0].clone(), lp[0].clone(), terms[0].clone(), h[0].item()


def equal(x, y):
    import torch
    return x[3] == y[3] and all(torch.equal(a, b) for a, b in zip(x[:3], y[:3]))


def digest(x):
    return hashlib.sha256(x.cpu().numpy().tobytes()).hexdigest()


def diff(x, y, label):
    return {label + '_unequal': (x != y).sum().item(),
            label + '_max_abs': (x.double() - y.double()).abs().max().item()}


def inspect_sample(sid, sample, t, full, bare):
    import torch
    z, lp, terms, h = full
    # Fix all 65,536 terms. Vary only the outer dimension of the contiguous sum.
    one, two = [(-terms.repeat(k, 1).sum(-1))[0].item() for k in (1, 2)]
    require((one, two)[sample['token_count']-1] == h, 'Reduction replay: ' + sid)
    # Independent stable CPU FP64 normalization of the observed FP16 logits.
    x = z.cpu().double()
    logp = x - torch.logsumexp(x, dim=0)
    return dict(sample_id=sid, prefix=sample['prefix'], prefix_ids=t['prefix_token_ids'],
                target=sample['target'], target_ids=t['target_token_ids'],
                stored_h=sample[H], replay_h=h, replay_minus_stored=h-sample[H],
                fixed_terms_sum_1=one, fixed_terms_sum_2=two,
                cpu_h64=-(logp.exp()*logp).sum().item(), prefix_only_h=bare[3],
                **diff(z, bare[0], 'full_vs_prefix_logits'),
                **diff(lp, bare[1], 'full_vs_prefix_logp'),
                logits_sha256=digest(z), logp_sha256=digest(lp),
                prefix_logits_sha256=digest(bare[0]), prefix_logp_sha256=digest(bare[1]))


def replay(model, samples, tokens):
    full, bare, probes, evidence, probe_id = {}, {}, {}, {}, {}
    for sid, t in tokens.items():
        prefix, target = t['prefix_token_ids'], t['target_token_ids']
        key = tuple(prefix)
        full[sid] = predict(model, prefix, target)
        bare[sid] = predict(model, prefix, [])
        if key not in probes:
            # Same first future ID, then append a copy. Vary only length.
            probe_id[key] = target[0]
            probes[key] = {k: predict(model, prefix, target[:1]*k) for k in (1, 2)}
        row = inspect_sample(sid, samples[sid], t, full[sid], bare[sid])
        row['probe_token_id'] = probe_id[key]
        row['fixed_suffix_equal'] = equal(full[sid], probes[key][len(target)])
        evidence[sid] = row
    for sid in reversed(tokens):
        t = tokens[sid]
        again = predict(model, t['prefix_token_ids'], t['target_token_ids'])
        evidence[sid]['reverse_replay_equal'] = equal(full[sid], again)
        evidence[sid]['reverse_h'] = again[3]
    return full, bare, evidence


def compare(p, tokens, full, bare, evidence):
    a, b = p['lower_sample_id'], p['higher_sample_id']
    lo, hi = evidence[a], evidence[b]
    z, lp, terms, h = full[a]
    zz, llp, tt, hh = full[b]
    delta = p['delta_' + H]
    return dict(contrast_id=p['contrast_id'], lower_sample_id=a, higher_sample_id=b,
                token_transition=p['token_transition'], prefix_length=len(tokens[a]['prefix_token_ids']),
                stored_delta=delta, affected=delta != 0, replay_delta=hh-h,
                reverse_delta=hi['reverse_h']-lo['reverse_h'],
                **diff(z, zz, 'logits'), **diff(lp, llp, 'logp'), **diff(terms, tt, 'terms'),
                prob_max_abs=(lp.double().exp()-llp.double().exp()).abs().max().item(),
                top1_equal=lp.argmax().item() == llp.argmax().item(),
                same_1row_delta=hi['fixed_terms_sum_1']-lo['fixed_terms_sum_1'],
                same_2row_delta=hi['fixed_terms_sum_2']-lo['fixed_terms_sum_2'],
                cpu_h64_delta=hi['cpu_h64']-lo['cpu_h64'],
                prefix_only_equal=equal(bare[a], bare[b]),
                prefix_only_delta=bare[b][3]-bare[a][3],
                fixed_suffix_equal=lo['fixed_suffix_equal'] and hi['fixed_suffix_equal'])

@contextmanager
def reduction_disabled():
    import torch
    matmul = torch.backends.cuda.matmul
    old = matmul.allow_fp16_reduced_precision_reduction
    try:
        matmul.allow_fp16_reduced_precision_reduction = False
        yield
    finally:
        matmul.allow_fp16_reduced_precision_reduction = old


def trace_pair(model, p, tokens, full):
    """Compare prefix rows in the first block and replay its key projection in isolation."""
    import torch
    from torch.nn.attention import sdpa_kernel, SDPBackend
    a, b = p['lower_sample_id'], p['higher_sample_id']
    prefix = tokens[a]['prefix_token_ids']
    n = len(prefix)
    block = model.model.transformer.h[0]
    attn = block.attention
    observed = {}
    stages = dict(norm1=block.norm1, wq=attn.wq, wk=attn.wk, wv=attn.wv, attention=attn,
                  block0=block, final_norm=model.model.transformer.ln_f)
    result = dict(contrast_id=p['contrast_id'], prefix_length=n)

    def forward(sid):
        return predict(model, prefix, tokens[sid]['target_token_ids'])

    def capture(module, inputs, output):
        observed[module] = output.clone()

    traces = []
    handles = [module.register_forward_hook(capture) for module in stages.values()]
    try:
        for side, sid in [('low', a), ('high', b)]:
            with torch.autograd.profiler.profile(use_kineto=False) as prof:
                repeat = forward(sid)
            require(equal(repeat, full[sid]), 'Instrumentation changed replay')
            result[side + '_sdpa'] = sorted({e.name for e in prof.function_events
                                            if '_scaled_dot_product_' in e.name})
            traces.append(observed.copy())
    finally:
        for handle in handles:
            handle.remove()
    low, high = traces
    for name, module in stages.items():
        result.update(diff(low[module][:, :n], high[module][:, :n], name))
    # Keep the entire shorter matrix, append one zero row. No attention or target swap.
    x = low[block.norm1]
    longer = torch.cat([x, torch.zeros_like(x[:, :1])], dim=1)
    short_k, long_k = attn.wk(x)[:, :n], attn.wk(longer)[:, :n]
    result.update(diff(short_k, long_k, 'isolated_wk'))
    result['isolated_wk_matches_both'] = (torch.equal(short_k, low[attn.wk][:, :n])
                                         and torch.equal(long_k, high[attn.wk][:, :n]))
    with reduction_disabled():
        result.update(diff(attn.wk(x)[:, :n], attn.wk(longer)[:, :n], 'no_reduced_wk'))
        l, r = forward(a), forward(b)
        result.update(diff(l[0], r[0], 'no_reduced_logits'))
        result['no_reduced_delta'] = r[3]-l[3]
    with sdpa_kernel(SDPBackend.MATH):
        l, r = forward(a), forward(b)
        result.update(diff(l[0], r[0], 'math_sdpa_logits'))
        result['math_sdpa_delta'] = r[3]-l[3]
    return result


def main():
    before = protected()
    prepared = run_core_experiment.prepare()
    records, groups, rows, archived, endings = desc.load_verified()
    require(prepared == (archived['config'], records, archived['readiness']), 'Core preparation')
    samples, pairs, tokens = verify(records, groups, rows, archived)
    work = ROOT / '.cache' / ('f21_' + uuid4().hex)
    work.mkdir()
    print(work, flush=True)
    model, live = start(prepared, archived, work)
    print('Verified runtime, controls and tokenization', flush=True)
    import torch
    with torch.inference_mode():
        full, bare, evidence = replay(model, samples, tokens)
        contrasts = [compare(p, tokens, full, bare, evidence) for p in pairs]
        desc.write_table(work / 'samples.csv', list(evidence.values()))
        desc.write_table(work / 'comparisons.csv', contrasts)
        print(Counter((c['token_transition'], c['affected'], c['logits_unequal'] > 0)
                      for c in contrasts), flush=True)
        # Each forward discrepancy plus an example of every additional control pattern.
        seen, traces = set(), []
        for c in contrasts:
            kind = c['token_transition'], c['affected'], bool(c['logits_unequal'])
            if c['logits_unequal'] or kind not in seen:
                traces.append(trace_pair(model, c, tokens, full))
                seen.add(kind)
        desc.write_table(work / 'traces.csv', traces)
    require(before == protected(), 'Protected files changed')
    audit = dict(phase='F2.1', started_with_archive_sha256=before, unchanged_after=True,
                 diagnostic_script_sha256_lf=hashlib.sha256(
                     Path(__file__).read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
                 matched_runtime_fields=sorted(live), source_line_ending_differences=endings,
                 matched_samples=len(samples), matched_pairs=len(pairs),
                 affected=sum(c['affected'] for c in contrasts),
                 exact_stored_replays=sum(r['replay_minus_stored'] == 0 for r in evidence.values()),
                 exact_reverse_replays=sum(r['reverse_replay_equal'] for r in evidence.values()),
                 prefix_only_matches=sum(c['prefix_only_equal'] for c in contrasts),
                 fixed_suffix_matches=sum(r['fixed_suffix_equal'] for r in evidence.values()),
                 sha256_lf={p.name: desc.engine.sha256(p) for p in sorted(work.glob('*.csv'))})
    (work / 'audit.json').write_text(json.dumps(audit, indent=2)+'\n', encoding='utf-8', newline='\n')
    print({k: v for k, v in audit.items() if isinstance(v, int)})


if __name__ == '__main__':
    main()
