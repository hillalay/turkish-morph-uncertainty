"""Deterministic, offline figures. Import the optional plotting extra only on demand."""

from collections import Counter


def figure(width, height, **kwargs):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(width, height), layout='constrained')
    return fig, fig.subplots(**kwargs)


def save(output, fig, stem):
    import matplotlib as mpl
    with mpl.rc_context({'svg.hashsalt': 'paired-analysis-v1', 'font.family': 'DejaVu Sans'}):
        fig.savefig(output / (stem + '.png'), dpi=160)
        with (output / (stem + '.svg')).open('x', encoding='utf-8', newline='\n') as stream:
            fig.savefig(stream, format='svg', metadata={'Date': None})
    return [stem + '.png', stem + '.svg']


def matrix(ax, counts, x, y, xlabel, ylabel, title):
    grid = [[counts[i, j] for i in x] for j in y]
    peak = max(counts.values())
    ax.imshow(grid, origin='lower', cmap='Blues', vmin=0, vmax=peak, aspect='auto')
    for j, row in enumerate(grid):
        for i, count in enumerate(row):
            ax.text(i, j, str(count), ha='center', va='center',
                    color='white' if count > peak * .62 else '#173452', weight='bold')
    ax.set_xticks(range(len(x)), x)
    ax.set_yticks(range(len(y)), y)
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.set_title(title, loc='left', pad=10, weight='bold')
    ax.spines[:].set_visible(False)


def design_figures(output, records, pairs, unit):
    name = 'Core · within lemma' if unit == 'lemma_family_id' else 'Supplement · across lemmas'
    fig, axes = figure(10, 5.6, nrows=2, ncols=2, height_ratios=[2, 1])
    fig.suptitle(f'{name}   /   Target lengths by part of speech', weight='bold', fontsize=15)
    for col, pos in enumerate(('NOUN', 'VERB')):
        rows = [r for r in records if r['sample']['pos'] == pos]
        counts = Counter((r['design']['word_char_length'], r['sample']['affix_count']) for r in rows)
        lengths = list(range(3, max(14, max(x for x, _ in counts)) + 1))
        matrix(axes[0, col], counts, lengths, [1, 2, 3], '', 'Overt affixes', f'{pos}   ·   {len(rows)} targets')
        ax = axes[1, col]
        ax.bar(lengths, [sum(counts[x, y] for y in (1, 2, 3)) for x in lengths], color='#13796f')
        ax.set_xticks(lengths)
        ax.set(xlim=(lengths[0] - .5, lengths[-1] + .5), xlabel='Target length (NFC code points)', ylabel='Targets')
        ax.spines[['top', 'right']].set_visible(False)
    save(output, fig, 'target_lengths')

    fig, axes = figure(10, 5.4, nrows=2, ncols=2, height_ratios=[2.2, 1])
    fig.suptitle(f'{name}   /   {len(pairs)} directed contrasts', weight='bold', fontsize=15)
    delta = Counter((r['char_length_difference'], r['token_count_difference']) for r in pairs)
    matrix(axes[0, 0], delta, sorted({0, 1, 2, 3, 4} | {x for x, _ in delta}),
           sorted({0, 1} | {y for _, y in delta}), 'Character difference', 'Token difference',
           'Differences by affix count (high − low)')
    transitions = Counter((r['lower_token_count'], r['higher_token_count']) for r in pairs)
    tokens = sorted({1, 2} | {n for key in transitions for n in key})
    matrix(axes[0, 1], transitions, tokens, tokens, 'Lower-affix target', 'Higher-affix target', 'Token counts')
    for ax, pos in zip(axes[1], ('NOUN', 'VERB')):
        counts = Counter(r['internal_token_boundary_match'] for r in pairs if r['pos'] == pos)
        ax.set_title(f'{pos}   ·   Relative internal boundaries', loc='left', weight='bold')
        bars = ax.barh(['Neither has one', 'Different', 'Same'], [counts[k] for k in (None, False, True)],
                       color=['#9daebe', '#da9140', '#13796f'])
        ax.bar_label(bars, padding=4)
        ax.set_xlim(0, max(Counter((r['pos'], r['internal_token_boundary_match']) for r in pairs).values()) * 1.18)
        ax.set_xticks([])
        ax.spines[:].set_visible(False)
    save(output, fig, 'matching')


def overview(output, rows, metric, unit, confidence):
    core = unit == 'lemma_family_id'
    label, key = ('families', 'complete_family_count') if core else ('pairs', 'complete_pair_count')
    fig, ax = figure(9, 5)
    for index, row in enumerate(rows):
        mean = row['mean_difference']
        interval = row['percentile_95_interval' if core else 'percentile_interval']
        if mean is not None:
            ax.plot(mean, index, 'o', color='#17678D')
            if interval is not None:
                ax.hlines(index, *interval, color='#17678D')
    ax.set_yticks(range(len(rows)), [f"{r['pos']} / {r['contrast_type']} ({label}={r[key]})" for r in rows])
    ax.axvline(0, color='gray', linestyle='--')
    ax.set_title(metric.replace('_', ' ').capitalize(), weight='bold')
    ax.set_xlabel(f'Higher minus lower, equal weights across {label} ({confidence:g}% bootstrap interval)')
    return save(output, fig, f'paired_{metric}')


def plot_summary(output, report):
    return measured_figures(output, report, 'lemma_family_id', heterogeneity=False)


def measured_figures(output, report, unit, *, heterogeneity=True):
    core = unit == 'lemma_family_id'
    figures = []
    for metric in ('word_nll', 'token_normalized_nll', 'mean_token_predictive_entropy'):
        rows = [r for r in report['summaries'] if r.get('stratum', 'all') == 'all' and r['metric'] == metric]
        figures.extend(overview(output, rows, metric, unit, 100 * report['method'].get('confidence', .95)))
        if not heterogeneity:
            continue
        fig, axes = figure(12, 10 if core else 5, nrows=len(rows) // 2, ncols=2, squeeze=False)
        fig.suptitle(f"{metric.replace('_', ' ').capitalize()}   /   Context means by "
                     + ('family' if core else 'matched pair'), weight='bold')
        for ax, row in zip(axes.flat, rows):
            means = row['family_means' if core else 'pair_means']
            ax.axvline(0, color='gray', linestyle='--')
            ax.scatter(list(means.values()), list(means), color='#13796f', s=16)
            ax.set_title(f"{row['pos']}   ·   {row['contrast_type']}   ·   n={len(means)}", loc='left')
            ax.tick_params(labelsize=8)
            ax.spines[['top', 'right']].set_visible(False)
        fig.supxlabel('Higher-affix minus lower-affix target')
        figures.extend(save(output, fig, f'units_{metric}'))
    return figures
