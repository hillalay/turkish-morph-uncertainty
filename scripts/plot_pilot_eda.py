"""Publication figures for the verified Nafie pilot table."""

from __future__ import annotations

from collections import Counter
from math import ceil, floor, log10

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import MaxNLocator

if __package__:
    from .explore_results import CORRELATION_FIELDS, GROUP_LABELS
else:
    from explore_results import CORRELATION_FIELDS, GROUP_LABELS


LABELS = {
    "affix_count": "Ek sayısı", "word_char_length": "Hedef uzunluğu (karakter)",
    "token_count": "Hedef token sayısı", "word_nll": "Sözcük NLL (nat)",
    "token_normalized_nll": "Token-normalize NLL (nat/token)",
    "mean_token_predictive_entropy": "Ortalama predictive entropy (nat)",
    "first_token_predictive_entropy": "İlk token predictive entropy (nat)",
    "mean_token_target_rank": "Ortalama hedef token sırası",
}
MATRIX_LABELS = ("Ek", "Karakter", "Token", "Sözcük NLL", "Token NLL", "Ort. entropy", "İlk entropy", "Ort. sıra")
POS_STYLE = {"NOUN": ("İsim", "#17678D", "o"), "VERB": ("Fiil", "#A14D21", "^")}
SCATTERS = {
    "affix_vs_mean_entropy": ("affix_count", "mean_token_predictive_entropy", "Ek sayısı ve ortalama entropy"),
    "affix_vs_word_nll": ("affix_count", "word_nll", "Ek sayısı ve sözcük NLL"),
    "affix_vs_normalized_nll": ("affix_count", "token_normalized_nll", "Ek sayısı ve token-normalize NLL"),
    "token_count_vs_mean_entropy": ("token_count", "mean_token_predictive_entropy", "Token sayısı ve ortalama entropy"),
    "word_length_vs_nll": ("word_char_length", "word_nll", "Sözcük uzunluğu ve NLL"),
    "first_vs_mean_entropy": ("first_token_predictive_entropy", "mean_token_predictive_entropy",
                              "İlk token ve ortalama predictive entropy"),
}
STYLE = {
    "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 13,
    "axes.labelsize": 10, "axes.spines.top": False, "axes.spines.right": False,
    "text.color": "#202C38", "axes.labelcolor": "#202C38", "axes.edgecolor": "#9EAAB6",
    "xtick.color": "#314354", "ytick.color": "#314354", "svg.fonttype": "path",
    "svg.hashsalt": "nafie-pilot-exploratory-analysis",
}


def complete_rows(records, *fields):
    return [row for row in records if all(row[field] is not None for field in fields)]


def pos_groups(rows):
    for pos in sorted({row["pos"] for row in rows}):
        yield pos, [row for row in rows if row["pos"] == pos]


def draw_observations(ax, rows, x, y):
    for pos, members in pos_groups(rows):
        label, color, marker = POS_STYLE.get(pos, (pos, "#555B66", "D"))
        ax.scatter([row[x] for row in members], [row[y] for row in members], label=f"{label} (n={len(members)})",
                   color=color, marker=marker, alpha=0.76, s=36, edgecolors="white", linewidths=0.45, zorder=3)


def label_axes(ax, title, count, x, y):
    ax.set_title(f"{title}  ·  n={count}", loc="left", pad=12, fontweight="bold")
    ax.set(xlabel=x, ylabel=y)
    ax.grid(axis="y", color="#DDE5ED", linewidth=0.7)
    ax.set_axisbelow(True)


def scatter_figure(records, x, y, title):
    rows = complete_rows(records, x, y)
    equality_plot = x == "first_token_predictive_entropy"
    fig, ax = plt.subplots(figsize=(5.5, 5.0) if equality_plot else (7.0, 4.5), layout="constrained")
    draw_observations(ax, rows, x, y)
    label_axes(ax, title, len(rows), LABELS[x], LABELS[y])
    if x in ("affix_count", "token_count", "word_char_length"):
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    if equality_plot and rows:
        bounds = [min(min(row[x], row[y]) for row in rows), max(max(row[x], row[y]) for row in rows)]
        ax.plot(bounds, bounds, color="#6B7280", linestyle="--", linewidth=1.1, label="Eşitlik çizgisi", zorder=1)
        ax.set(xlim=(bounds[0] - 0.25, bounds[1] + 0.25), ylim=(bounds[0] - 0.25, bounds[1] + 0.25))
        ax.set_aspect("equal", adjustable="box")
    if rows:
        ax.legend(frameon=False)
    return fig


def box_figure(records, title):
    x, y = "affix_count", "mean_token_predictive_entropy"
    rows = complete_rows(records, x, y)
    fig, ax = plt.subplots(figsize=(7.0, 4.5), layout="constrained")
    positions = sorted({row[x] for row in rows})
    values = [[row[y] for row in rows if row[x] == level] for level in positions]
    if positions:
        ax.boxplot(values, positions=positions, widths=0.42, showfliers=False, patch_artist=True,
                   boxprops={"facecolor": "#E8F1F6", "edgecolor": "#526677"},
                   medianprops={"color": "#283747", "linewidth": 1.4})
        ax.set_xticks(positions, [f"{level}\n(n={len(items)})" for level, items in zip(positions, values)])
    draw_observations(ax, rows, x, y)
    label_axes(ax, title, len(rows), LABELS[x], LABELS[y])
    if rows:
        ax.legend(frameon=False)
    return fig


def pos_affix_figure(records, title):
    groups = list(pos_groups(complete_rows(records, "pos", "affix_count")))
    levels = sorted({row["affix_count"] for _, rows in groups for row in rows})
    fig, ax = plt.subplots(figsize=(7.0, 4.5), layout="constrained")
    width = 0.72 / max(1, len(groups))
    for index, (pos, rows) in enumerate(groups):
        label, color, _ = POS_STYLE.get(pos, (pos, "#555B66", "D"))
        counts = Counter(row["affix_count"] for row in rows)
        offset = width * (index - (len(groups) - 1) / 2)
        bars = ax.bar([level + offset for level in levels], [counts[level] for level in levels],
                      width, color=color, label=f"{label} (n={len(rows)})")
        ax.bar_label(bars, padding=3)
    ax.set_xticks(levels)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(y=0.16)
    label_axes(ax, title, sum(len(rows) for _, rows in groups), "Ek sayısı", "Örnek sayısı")
    if groups:
        ax.legend(frameon=False)
    return fig


def rank_figure(records, title):
    field = "mean_token_target_rank"
    rows = complete_rows(records, field)
    fig, ax = plt.subplots(figsize=(7.0, 4.5), layout="constrained")
    values = [row[field] for row in rows]
    if values:
        lo, hi = floor(log10(min(values))), ceil(log10(max(values))) + 1
        bins = sorted({factor * 10**exponent for exponent in range(lo, hi) for factor in (1, 2, 5)})
        for pos, members in pos_groups(rows):
            label, color, _ = POS_STYLE.get(pos, (pos, "#555B66", "D"))
            numbers = [row[field] for row in members]
            ax.hist(numbers, bins=bins, histtype="step", color=color, linewidth=1.6,
                    label=f"{label} (n={len(members)})")
            ax.plot(numbers, [0.02 if pos == "NOUN" else 0.055] * len(numbers), "|", color=color,
                    transform=ax.get_xaxis_transform(), alpha=0.8)
        ax.set_xlim(bins[0], next(edge for edge in bins if edge > max(values)))
        ax.legend(frameon=False)
    ax.set_xscale("log")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    label_axes(ax, title, len(rows), "Ortalama hedef token sırası (log₁₀ ölçeği)", "Örnek sayısı")
    return fig


def matrix_figure(report, method):
    from matplotlib.colors import Normalize

    fig, axes = plt.subplots(2, 3, figsize=(15.2, 9.5), layout="constrained")
    fig.suptitle(f"{method.title()} korelasyonu · pilot alt grupları", fontsize=20, fontweight="bold")
    cmap = matplotlib.colormaps["RdBu_r"].with_extremes(bad="#E5E9EF")
    cells = {(row["group"], frozenset((row["x"], row["y"]))): row
             for row in report["results"] if row["method"] == method}
    for ax, (group, label) in zip(axes.flat, GROUP_LABELS.items()):
        values = [[cells[group, frozenset((y, x))] for x in CORRELATION_FIELDS] for y in CORRELATION_FIELDS]
        ax.imshow([[row["value"] if row["value"] is not None else float("nan") for row in line] for line in values],
                  cmap=cmap, vmin=-1, vmax=1, interpolation="nearest")
        ax.set_xticks(range(len(MATRIX_LABELS)), MATRIX_LABELS, rotation=40, ha="right", rotation_mode="anchor")
        ax.set_yticks(range(len(MATRIX_LABELS)), MATRIX_LABELS)
        ax.tick_params(axis="both", length=0, labelsize=8)
        ax.set_title(f"{label}  ·  n={report['group_counts'][group]}", loc="left", fontweight="bold")
        for j, line in enumerate(values):
            for i, row in enumerate(line):
                value = row["value"]
                annotation = "—" if value is None else f"{value:.2f}"
                if row["missing_count"]:
                    annotation += f"\n{row['n']}"
                ax.text(i, j, annotation, ha="center", va="center", fontsize=7.5,
                        color="white" if value is not None and abs(value) >= 0.66 else "#223549")
    legend = axes.flat[-1]
    legend.axis("off")
    inset = legend.inset_axes([0.12, 0.57, 0.76, 0.09])
    fig.colorbar(matplotlib.cm.ScalarMappable(norm=Normalize(-1, 1), cmap=cmap), cax=inset,
                 orientation="horizontal", ticks=[-1, -0.5, 0, 0.5, 1], label="Korelasyon katsayısı")
    legend.text(0.12, 0.40, "Gri hücreler tanımsız katsayıları gösterir.\n"
                "Hücrede ikinci satır varsa geçerli çift sayısıdır.\n"
                "Ayrıntılar ve nedenler correlations.csv dosyasındadır.", fontsize=10, linespacing=1.55, va="top")
    return fig


def render_figures(directory, records, report):
    directory.mkdir(parents=True, exist_ok=True)
    titles = {}

    def save(stem, title, figure):
        try:
            figure.savefig(directory / f"{stem}.png", dpi=180, metadata={"Software": "Matplotlib"})
            figure.savefig(directory / f"{stem}.svg", metadata={"Date": None})
        finally:
            plt.close(figure)
        titles[stem] = title

    with plt.rc_context(STYLE):
        for stem, (x, y, title) in SCATTERS.items():
            save(stem, title, scatter_figure(records, x, y, title))
        boxes = "Ek sayısına göre predictive entropy dağılımı"
        save("affix_entropy_box", boxes, box_figure(records, boxes))
        counts = "Sözcük türü ve ek sayısı dağılımı"
        save("pos_affix_distribution", counts, pos_affix_figure(records, counts))
        rank = "Hedef token sırası dağılımı"
        save("target_rank_distribution", rank, rank_figure(records, rank))
        for method in ("pearson", "spearman"):
            save(f"{method}_matrix", f"{method.title()} korelasyon matrisi", matrix_figure(report, method))
    return titles
