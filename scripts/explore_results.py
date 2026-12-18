"""Create exploratory summaries and figures from a verified offline pilot table."""

from __future__ import annotations

import argparse
import csv
import io
import json
import platform
import statistics
from collections import defaultdict
from importlib.metadata import version
from itertools import combinations_with_replacement, groupby
from pathlib import Path

from turkish_llm_morphology.token_boundary import MEASUREMENT_POLICY

if __package__:
    from . import analyze_results as analysis
else:
    import analyze_results as analysis


CORRELATION_FIELDS = (
    "affix_count", "word_char_length", "token_count", "word_nll", "token_normalized_nll",
    "mean_token_predictive_entropy", "first_token_predictive_entropy", "mean_token_target_rank",
)
GROUP_LABELS = {
    "overall": "Genel", "noun": "İsim", "verb": "Fiil",
    "single_token": "Tek token", "multi_token": "Çok token",
}
TEXT_FIELDS = {"sample_id", "prefix", "target", "lemma", "pos"}
INTEGER_FIELDS = {"affix_count", "word_char_length", "token_count"}
CORRELATION_COLUMNS = ("group", "group_count", "method", "x", "y", "n", "missing_count", "value", "reason")


def read_analysis_table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != analysis.ANALYSIS_FIELDS:
            raise ValueError("Unexpected analysis CSV columns")
        records = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Unexpected analysis CSV row width")
            records.append({
                field: value if field in TEXT_FIELDS else
                None if value == "" else
                int(value) if field in INTEGER_FIELDS else
                json.loads(value) if field == "is_single_token" else
                float(value)
                for field, value in row.items()
            })
    return records


def load_verified_table(directory, experiment_dir):
    source_names = ("analysis_dataset.csv", "descriptive_statistics.json", "validation.json")
    hashes = {name: analysis.baseline.sha256(directory / name) for name in source_names}
    validation = json.loads((directory / "validation.json").read_bytes())
    if {name: hashes[name] for name in source_names[:2]} != validation["analysis_output_sha256"]:
        raise ValueError("Analysis CSV or statistics SHA-256 differs from the validation manifest")
    samples = analysis.baseline.preflight()
    archived_rows, experiment = analysis.load_experiment(experiment_dir, samples, include_uncertainty=True)
    if experiment != validation["experiment_002"]:
        raise ValueError("Experiment 002 provenance differs from the analysis validation manifest")
    records = read_analysis_table(directory / "analysis_dataset.csv")
    if records != analysis.prepare_records(samples, archived_rows):
        raise ValueError("Analysis table differs from archived Experiment 002 records")
    return records, archived_rows, hashes, experiment


def analysis_groups(records):
    return {
        "overall": records,
        "noun": [row for row in records if row["pos"] == "NOUN"],
        "verb": [row for row in records if row["pos"] == "VERB"],
        "single_token": [row for row in records if row["is_single_token"] is True],
        "multi_token": [row for row in records if row["is_single_token"] is False],
    }


def average_ranks(values):
    ranks = [0.0] * len(values)
    first = 1
    for _, tied in groupby(sorted(enumerate(values), key=lambda item: item[1]), key=lambda item: item[1]):
        indices = [index for index, _ in tied]
        last = first + len(indices) - 1
        for index in indices:
            ranks[index] = (first + last) / 2
        first = last + 1
    return ranks


def pair_correlations(rows, x, y):
    pairs = [(row[x], row[y]) for row in rows if row[x] is not None and row[y] is not None]
    n = len(pairs)
    missing = len(rows) - n
    reason = None
    if missing:
        reason = "missing_values"
    elif n < 3:
        reason = "insufficient_observations"
    else:
        left, right = zip(*pairs)
        if min(left) == max(left) or min(right) == max(right):
            reason = "constant_variable"
    values = {"pearson": None, "spearman": None} if reason else {
        "pearson": statistics.correlation(left, right),
        "spearman": statistics.correlation(average_ranks(left), average_ranks(right)),
    }
    return {
        method: {"n": n, "missing_count": missing, "value": value, "reason": reason}
        for method, value in values.items()
    }


def correlations(groups):
    results = [
        {"group": group, "group_count": len(rows), "method": method, "x": x, "y": y, **result}
        for group, rows in groups.items()
        for x, y in combinations_with_replacement(CORRELATION_FIELDS, 2)
        for method, result in pair_correlations(rows, x, y).items()
    ]
    return {
        "variables": list(CORRELATION_FIELDS),
        "group_counts": {group: len(rows) for group, rows in groups.items()},
        "method": {
            "pearson": "linear correlation coefficient",
            "spearman": "Pearson coefficient on average ranks, with ties sharing their midrank",
            "minimum_complete_observations": 3,
            "missing_values": "a pair with missing values in its group is null; n counts complete pairs",
            "constant_variable": "a constant input has no defined correlation",
            "pair_order": "self-pairs and unique unordered pairs; coefficients are symmetric",
        },
        "results": results,
    }


def metric_comparison(rows):
    fields = (
        "affix_count", "first_token_predictive_entropy", "mean_token_predictive_entropy",
        "mean_subsequent_token_entropy", "word_nll", "token_normalized_nll", "mean_token_target_rank",
    )
    return {field: analysis.describe_metric(row[field] for row in rows) for field in fields}


def prefix_analysis(records, archived_rows):
    grouped = defaultdict(list)
    for row in records:
        grouped[row["prefix"]].append(row)
    repeated = []
    for prefix, members in sorted(grouped.items()):
        if len(members) < 2:
            continue
        context_counts, tokenizer_configs = [], []
        for member in members:
            source = archived_rows.get(member["sample_id"])
            if source is None or source["status"] != "ok":
                continue
            result = source["model_result"]
            if result["measurement_config"]["measurement_policy"] != MEASUREMENT_POLICY:
                raise ValueError("Unsupported prefix alignment policy")
            context_counts.append(result["alignment"]["target_token_indices"][0])
            tokenizer_configs.append(result["tokenization_config"])
        all_aligned = len(context_counts) == len(members)
        inferred = (all_aligned and len(set(context_counts)) == 1
                    and all(config == tokenizer_configs[0] for config in tokenizer_configs))
        first = [row["first_token_predictive_entropy"] for row in members
                 if row["first_token_predictive_entropy"] is not None]
        repeated.append({
            "prefix": prefix, "sample_count": len(members),
            "members": members, "metrics": metric_comparison(members),
            "context_token_counts": sorted(set(context_counts)),
            "prefix_token_id_equality": {
                "status": "inferred_from_alignment" if inferred else "unverified",
                "raw_token_ids_available": False,
            },
            "first_token_entropy_exact_match": len(set(first)) == 1 if len(first) == len(members) else None,
            "first_token_entropy_spread": max(first) - min(first) if len(first) >= 2 else None,
        })

    single = [row for row in records if row["is_single_token"] is True]
    multi = [row for row in records if row["is_single_token"] is False]
    return {
        "prefix_definition": "exact stored text, including trailing spaces",
        "token_alignment": (
            "Under the pinned tokenizer and leading_space_in_target_v1, successful alignment checks "
            "that isolated context (prefix without its final ASCII space) matches the start of full "
            "tokenization. A shared textual prefix and tokenizer imply the same isolated token IDs; "
            "the archive retains alignment indices and offsets."
        ),
        "distinct_textual_prefix_count": len(grouped), "repeated_groups": repeated,
        "target_token_checks": {
            "single_token_count": len(single),
            "single_token_mean_first_mismatch_ids": [
                row["sample_id"] for row in single
                if row["mean_token_predictive_entropy"] != row["first_token_predictive_entropy"]
            ],
            "single_token_non_null_subsequent_ids": [
                row["sample_id"] for row in single if row["mean_subsequent_token_entropy"] is not None
            ],
            "multi_token_count": len(multi), "multi_token_metrics": metric_comparison(multi),
            "multi_token_subsequent_minus_first": analysis.describe_metric(
                row["mean_subsequent_token_entropy"] - row["first_token_predictive_entropy"]
                if row["mean_subsequent_token_entropy"] is not None else None for row in multi
            ),
            "multi_token_members": multi,
        },
    }


def lemma_analysis(records):
    families = defaultdict(list)
    for row in records:
        families[row["lemma"]].append(row)
    return {
        "family_key": "annotated lemma",
        "families": [
            {"lemma": lemma, "sample_count": len(rows), "distinct_targets": sorted({row["target"] for row in rows}),
             "metrics": metric_comparison(rows), "members": rows}
            for lemma, rows in sorted(families.items())
        ],
    }


def render_report(correlation_report, prefixes, lemmas, figures):
    def fmt(value):
        return "—" if value is None else f"{value:.4f}"

    metric = "mean_token_predictive_entropy"
    table = []
    for group, label in GROUP_LABELS.items():
        results = [row for row in correlation_report["results"] if row["group"] == group
                   and row["x"] == "affix_count" and row["y"] == metric]
        pair = {row["method"]: row for row in results}
        table.append(f"| {label} | {pair['pearson']['n']} | {fmt(pair['pearson']['value'])} | "
                     f"{fmt(pair['spearman']['value'])} |")
    repeated = prefixes["repeated_groups"]
    checks = prefixes["target_token_checks"]
    equal = sum(group["first_token_entropy_exact_match"] is True for group in repeated)
    inferred = sum(group["prefix_token_id_equality"]["status"] == "inferred_from_alignment" for group in repeated)
    mean_later = checks["multi_token_metrics"]["mean_subsequent_token_entropy"]["mean"]
    mean_first = checks["multi_token_metrics"]["first_token_predictive_entropy"]["mean"]
    return "\n".join([
        "# Nafie morfoloji pilotu — keşifsel analiz", "",
        "Katsayılar gözlem düzeyinde hesaplanan pilot özetleridir. Aynı prefix veya lemma içindeki "
        "bağımlılık, küçük alt gruplar ve POS, ek sayısı, sözcük uzunluğu ile token sayısının "
        "birlikte değişmesi, bulguların yorum alanını gözlenen örneklerle sınırlar.", "",
        "## Ek sayısı ile ortalama predictive entropy", "",
        "| Alt grup | Geçerli n | Pearson | Spearman |", "| --- | ---: | ---: | ---: |", *table, "",
        "Tüm çiftler, geçerli gözlem sayıları ve tanımsız değerlerin nedenleri "
        "[correlations.csv](correlations.csv) ve [correlations.json](correlations.json) dosyalarında yer alır.", "",
        "## Prefix, çekimli biçimler ve token konumu", "",
        f"{len(repeated)} tekrarlanan metinsel prefix grubunun {equal} tanesinde ilk-token entropy tam eşit. "
        f"Sabit tokenizer ve doğrulanmış hizalamadan {inferred} grup için ortak bağlam token ID'leri "
        "çıkarılabilir. Arşiv, ham token ID dizileri yerine hizalama indisleri ve karakter aralıklarını taşır.",
        f"Tek tokenlı {checks['single_token_count']} hedefte mean ve first-token entropy "
        f"uyuşmazlığı {len(checks['single_token_mean_first_mismatch_ids'])}. Çok tokenlı "
        f"{checks['multi_token_count']} hedefte ilk entropy ortalaması {fmt(mean_first)} nat, "
        f"sonraki token entropy ortalaması {fmt(mean_later)} nat.",
        f"{len(lemmas['families'])} lemma ailesi için çekimli biçimler ve ölçümleri "
        "[lemma_analysis.json](lemma_analysis.json) içinde yer alır. "
        "Prefix üyeleri ve grup ölçümleri [prefix_analysis.json](prefix_analysis.json) dosyasındadır.", "",
        "## Grafikler", "",
        *[f"- {title} · [PNG](figures/{stem}.png) · [SVG](figures/{stem}.svg)" for stem, title in figures.items()],
        "", "## Yeniden üretim", "",
        "```powershell", r".\.venv\Scripts\python.exe -B scripts/explore_results.py", "```", "",
        "Kaynak ve çıktı hash'leri, ortam bilgileri ve kurulu analiz sürümleri "
        "[analysis_metadata.json](analysis_metadata.json) dosyasındadır.", "",
    ])


def explore(directory, experiment_dir):
    if __package__:
        from . import plot_pilot_eda as plots
    else:
        import plot_pilot_eda as plots

    directory, experiment_dir = directory.resolve(), experiment_dir.resolve()
    for source in (experiment_dir, analysis.baseline.OUTPUT.resolve(), analysis.baseline.DATASET.parent.resolve()):
        if directory.is_relative_to(source) or source.is_relative_to(directory):
            raise ValueError("EDA directory must be separate from source experiments and pilot data")
    records, archived, source_hashes, experiment = load_verified_table(directory, experiment_dir)
    groups = analysis_groups(records)
    report = correlations(groups)
    prefixes = prefix_analysis(records, archived)
    lemmas = lemma_analysis(records)
    figures = plots.render_figures(directory / "figures", records, report)
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table, fieldnames=CORRELATION_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(report["results"])
    outputs = {
        "correlations.json": report, "prefix_analysis.json": prefixes, "lemma_analysis.json": lemmas,
    }
    for name, value in outputs.items():
        analysis.write_text(directory / name, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    analysis.write_text(directory / "correlations.csv", table.getvalue())
    analysis.write_text(directory / "exploratory_analysis.md", render_report(report, prefixes, lemmas, figures))
    figure_files = [f"figures/{stem}.{suffix}" for stem in figures for suffix in ("png", "svg")]
    metadata = {
        "source_analysis_sha256": source_hashes,
        "source_experiment": {
            key: experiment[key] for key in (
                "experiment_id", "inference_git_head", "metadata_sha256", "input_sha256", "output_sha256",
                "result_schema_id", "evaluation_config_id",
            )
        },
        "environment": {
            "python": platform.python_version(), "platform": platform.platform(),
            "packages": {package: version(package) for package in ("matplotlib", "numpy", "Pillow")},
        },
        "group_counts": report["group_counts"],
        "plot_style": {"backend": "Agg", "font": "DejaVu Sans", "svg_text": "glyph paths", "png_dpi": 180},
        "output_sha256": {
            name: analysis.baseline.sha256(directory / name)
            for name in (*outputs, "correlations.csv", "exploratory_analysis.md", *figure_files)
        },
    }
    analysis.write_text(directory / "analysis_metadata.json",
                        json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis-dir", type=Path, default=analysis.DEFAULT_OUTPUT)
    parser.add_argument("--experiment-002", type=Path, default=analysis.baseline.SPRINT2_OUTPUT)
    args = parser.parse_args()
    try:
        result = explore(args.analysis_dir, args.experiment_002)
    except ModuleNotFoundError as exc:
        if exc.name != "matplotlib":
            raise
        parser.exit(1, "Install the analysis extra before generating figures: python -m pip install -e '.[analysis]'\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"EDA failed: {exc}\n")
    print(f"{result['group_counts']['overall']} rows; {len(result['output_sha256'])} output files. {args.analysis_dir}")


if __name__ == "__main__":
    main()
