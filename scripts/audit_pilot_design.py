"""Read-only audit of pilot pairing and archived token lengths; no entropy measured."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_morphology_baseline as baseline
from scripts.validate_dataset import validate_result_records


def audit():
    samples = baseline.preflight()
    archive = ROOT / "experiments/experiment_001_nafie_morphology/results.jsonl"
    rows = baseline.read_jsonl(archive)
    by_id = {row["sample_id"]: row for row in rows}
    if len(by_id) != len(rows) or set(by_id) != {s["sample_id"] for s in samples}:
        raise ValueError("Archive must contain exactly one result for each approved sample")
    validate_result_records([r["model_result"] for r in rows], samples)
    groups = defaultdict(list)
    for sample in samples:
        if by_id[sample["sample_id"]]["sample_sha256"] != baseline.record_sha256(sample):
            raise ValueError("Dataset content differs from archive")
        groups[(sample["lemma"], sample["pos"], sample["prefix"])].append(sample)
    pairs = [(a, b) for members in groups.values() for a, b in combinations(members, 2)]

    def tokens(sample):
        return by_id[sample["sample_id"]]["model_result"]["token_count"]

    negation = []
    for a, b in pairs:
        if a["pos"] != "VERB":
            continue
        fa, fb = a["morphological_features"], b["morphological_features"]
        if {fa["polarity"], fb["polarity"]} != {"positive", "negative"}:
            continue
        if {k: v for k, v in fa.items() if k != "polarity"} != {k: v for k, v in fb.items() if k != "polarity"}:
            continue
        positive, negative = (a, b) if fa["polarity"] == "positive" else (b, a)
        negation.append({"positive_id": positive["sample_id"], "negative_id": negative["sample_id"],
                         "positive_target": positive["target"], "negative_target": negative["target"],
                         "positive_token_count": tokens(positive), "negative_token_count": tokens(negative),
                         "both_single_token": tokens(positive) == tokens(negative) == 1})
    return {
        "record_kind": "pilot_design_audit_not_entropy_results", "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "inputs_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in (baseline.DATASET, archive)},
        "sample_count": len(samples), "root_pos_count": len({(s["lemma"], s["pos"]) for s in samples}),
        "token_count_distribution": dict(sorted(Counter(tokens(s) for s in samples).items())),
        "same_lemma_pos_prefix_group_count": len(groups), "singleton_group_count": sum(len(g) == 1 for g in groups.values()),
        "same_prefix_candidate_pair_count": len(pairs),
        "different_affix_count_candidate_pairs": sum(a["affix_count"] != b["affix_count"] for a, b in pairs),
        "single_single_candidate_pairs": sum(tokens(a) == tokens(b) == 1 for a, b in pairs),
        "noun_same_prefix_candidate_pair_count": sum(a["pos"] == "NOUN" for a, b in pairs),
        "negation_candidate_pair_count": len(negation), "negation_candidates": negation,
        "groups": [{"lemma": lemma, "pos": pos, "prefix": prefix,
                    "samples": [{"sample_id": s["sample_id"], "target": s["target"], "affix_count": s["affix_count"], "token_count": tokens(s)} for s in members]}
                   for (lemma, pos, prefix), members in groups.items()],
        "limits": ["Pair candidates are grouped by text prefix; this is not new human approval or proof of token-prefix identity.",
                   "No predictive entropy was computed; equal-first-distribution implications are mathematical checks for the future entropy pilot.",
                   "Existing approved pilot data and archived results are read only."],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new report file; must not exist")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    report = audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("groups", "negation_candidates", "limits", "inputs_sha256")}, indent=2))


if __name__ == "__main__":
    main()
