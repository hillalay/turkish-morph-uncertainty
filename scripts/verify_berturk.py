"""Optional CUDA audit. Compare fresh runs, then check logits via FP64 normalization."""
import argparse
import os
from pathlib import Path
from scripts import analyze_berturk as analysis, run_berturk as bert, analyze_f4 as f4
from scripts.describe_core_run import ROOT, require


def verify(replay, destination):
    os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
    import torch
    require(replay.is_relative_to(ROOT / '.cache') and not destination.exists(), 'Use fresh local paths')
    files = {}
    for original, copy in [(analysis.OUT, replay / 'analysis')] + [
            (ROOT/'experiments'/name/'run_001', replay/name/'run_001') for name in bert.RUNS.values()]:
        for name, expected in f4.read(original/'metadata.json')['output_sha256'].items():
            require(f4.engine.sha256(original/name) == f4.engine.sha256(copy/name) == expected, name)
            files[(original/name).relative_to(ROOT).as_posix()] = expected
    model, tokenizer, runtime = bert.setup()
    diagnostics = {}
    with torch.inference_mode():
        for cohort, (records, _, _, original) in f4.verify().items():
            rows, run = analysis.load(cohort, records, original, ROOT/'experiments')
            require(runtime == run['runtime'], 'Different runtime')
            errors = []
            for record in records:
                s = record['sample']
                row = rows[s['sample_id']]
                text = s['prefix'] + s['target']
                ids = tokenizer(text)['input_ids']
                start = len(ids) - 1 - row['token_count']
                require(ids == [2] + row['prefix_ids'] + row['target_ids'] + [3], s['sample_id'])
                for j, pos in enumerate(range(start, len(ids)-1)):
                    x = torch.tensor([ids], device=model.device)
                    x[0, pos:-1] = tokenizer.mask_token_id
                    z = model(input_ids=x, attention_mask=torch.ones_like(x)).logits[0, pos].double()
                    lp = z - z.logsumexp(0)
                    h = -(lp.exp() * lp).sum().item()
                    require((z > z[ids[pos]]).sum().item()+1 == row['ranks'][j], 'Rank')
                    errors.append((abs(lp[ids[pos]].item()-row['logprobs'][j]), abs(h-row['entropies'][j])))
            maxima = [max(a) for a in zip(*errors)]
            require(len(errors) == run['positions'] and max(maxima) < 1e-4, 'FP64 audit')
            diagnostics[cohort] = dict(positions=len(errors), rank_exact=True,
                                       max_abs_logprob_error=maxima[0], max_abs_entropy_error=maxima[1])
    destination.parent.mkdir(parents=True, exist_ok=True)
    f4.save(destination, dict(identical_replay_sha256=files, fp32_logits_fp64_normalization=diagnostics,
                              source=f4.hashes([Path(__file__)])))
    print(diagnostics)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    opts = parser.parse_args()
    verify(opts.replay.resolve(), opts.destination.resolve())
