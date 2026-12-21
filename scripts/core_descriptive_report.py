"""Figures and offline reports for the pinned core run. No estimation or resampling."""

from base64 import b64encode
from statistics import mean, median, stdev

LABELS = {
    'number_without_possession': 'Plural · no possessive',
    'number_with_possession': 'Plural · possessive',
    'possession_singular': 'Possession · singular',
    'possession_plural': 'Possession · plural',
    'negation_third': 'Negation · 3rd person',
    'negation_first': 'Negation · 1st person',
}
POS = {'NOUN': 'Nouns', 'VERB': 'Verbs', 'all': 'All'}
COLORS = {'NOUN': '#08776f', 'VERB': '#9a4b22'}
INK = '#142d42'
ENTROPY = 'mean_token_predictive_entropy'
RANK = 'mean_token_target_rank'


def chart(output, name, groups, axes_spec, paired=False):
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter
    figure = Figure(figsize=(11.6, 4.7), facecolor='white')
    axes = figure.subplots(1, 2, sharey=True)
    figure.subplots_adjust(left=.235 if paired else .18, right=.972, bottom=.18, top=.86, wspace=.13)
    for col, (ax, (field, title)) in enumerate(zip(axes, axes_spec)):
        ax.set_title(title, fontsize=13, color=INK, weight='bold', loc='left', pad=16)
        ax.set_axisbelow(True)
        ax.grid(axis='x', color='#e1e8ec', linewidth=.8)
        ax.spines[:].set_visible(False)
        ax.tick_params(axis='both', length=0, pad=8, colors=INK, labelsize=10)
        if field == RANK:
            ax.set_xscale('log')
            ax.set_xlim(.75, 75000)
            ax.set_xticks([1, 10, 100, 1000, 10000, 50000])
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:,.0f}'))
            ax.minorticks_off()
        if paired:
            ax.axvline(0, lw=1.2, color=INK)
        for i, (label, pos, rows) in enumerate(groups):
            values = sorted(r[field] for r in rows)
            color = COLORS[pos]
            if i and (paired and i == 4 or not paired and i % 2 == 0):
                ax.axhline(i - .5, color='#dce4e9', lw=.9)
            # Deterministic vertical offsets separate observations; x is never perturbed.
            offsets = [i + .48 * (((j + 1) * .61803398875) % 1 - .5) for j in range(len(values))]
            ax.scatter(values, offsets, color=color, alpha=.6, s=23 if paired else 14,
                       edgecolors='none', zorder=3)
            ax.boxplot([values], positions=[i], orientation='horizontal', widths=.47, manage_ticks=False,
                       showfliers=False, patch_artist=True, whis=(0, 100), showcaps=False,
                       boxprops={'facecolor': color + '18', 'edgecolor': color, 'linewidth': 1},
                       whiskerprops={'color': color, 'alpha': .55},
                       medianprops={'color': INK, 'linewidth': 1.8})
            ax.scatter([mean(values)], [i], marker='D', s=42, color=INK, edgecolor='white', zorder=4)
        ax.set_ylim(len(groups) - .48, -.52)
        if col == 0:
            ax.set_yticks(range(len(groups)), [x[0] for x in groups])
            for tick, (_, pos, _) in zip(ax.get_yticklabels(), groups):
                tick.set_color(COLORS[pos])
    figure.text(.5, .035, 'Dots   observations       |       Box   middle 50%       |       Line   median'
                '       |       Diamond   mean       |       Whiskers   range',
                ha='center', color='#526575', fontsize=9.5)
    figure.savefig(output / name, dpi=150)


def table(headers, rows):
    return '\n'.join('| ' + ' | '.join(map(str, row)) + ' |'
                     for row in [headers, ['---'] + ['---:'] * (len(headers) - 1), *rows])


def render(output, samples, pairs, units, stats, diffs, diag):
    groups = [(f'{POS[pos]}  ·  {a} affix{"es" if a > 1 else ""}  ({len(rows)})', pos, rows)
              for a in (1, 2, 3) for pos in ('NOUN', 'VERB')
              for rows in [[s for s in samples if s['affix_count'] == a and s['pos'] == pos]]]
    chart(output, 'nll.png', groups, [('word_nll', 'Word NLL   /   nats'),
                                     ('token_normalized_nll', 'NLL per token   /   nats')])
    chart(output, 'secondary.png', groups, [(ENTROPY, 'Mean predictive entropy   /   nats'),
                                             (RANK, 'Mean target rank   /   log scale')])
    family_groups = [(label, rows[0]['pos'], rows) for key, label in LABELS.items()
                     for rows in [[r for r in units if r['contrast_type'] == key]]]
    chart(output, 'pairs.png', family_groups, [('delta_word_nll', 'Δ word NLL   /   nats'),
                                               ('delta_token_normalized_nll', 'Δ NLL per token   /   nats')], True)
    index = {(s['pos'], s['affix_count'], s['metric']): s for s in stats if s['token_count'] == 'all'}
    delta = {(r['contrast_type'], r['metric']): r for r in diffs
             if r['unit'] == 'family' and r['token_transition'] == 'all'}

    def triple(row):
        values = (row[k] for k in ('mean', 'median', 'sd'))
        return ' / '.join(f'{v:.2g}' if 0 < abs(v) < .005 else f'{v:,.2f}' for v in values)

    def summary_table(x, y, names):
        rows = []
        for pos in ('all', 'NOUN', 'VERB'):
            for a in ('all', 1, 2, 3):
                left, right = index[pos, a, x], index[pos, a, y]
                rows.append([POS[pos], a, left['n'], index[pos, a, 'mean_subsequent_token_entropy']['n'],
                             triple(left), triple(right)])
        return table(['POS', 'Affixes', 'n', '2 tokens', *names], rows)

    def pair_table(x, y, names):
        rows = []
        for key, label in LABELS.items():
            left, right = delta[key, x], delta[key, y]
            rows.append([label, left['affix_transition'].replace('->', '→'), left['n'],
                         triple(left), triple(right)])
        return table(['Contrast', 'Affixes', 'Families', *names], rows)

    def sequence(pos, metric):
        return ' → '.join(f"{index[pos, a, metric]['mean']:.2f}" for a in (1, 2, 3))

    def unit_table(key, columns):
        groups = {}
        for s in samples:
            groups.setdefault(s[key], []).append(s)
        rows = []
        for unit, records in sorted(groups.items()):
            row = records[0]
            vals = [s['word_nll'] for s in records]
            rows.append([unit, row['lemma'], POS[row['pos']], len(vals), f'{mean(vals):.2f}',
                         f'{median(vals):.2f}', f'{stdev(vals):.2f}'])
        return table([columns, 'Lemma', 'POS', 'n', 'Mean', 'Median', 'SD'], rows)

    deviations = diag['nonzero_differences']
    largest = max(deviations, key=lambda k: abs(deviations[k]))
    example = next(p for p in pairs if p['contrast_id'] == largest)
    transitions = diag['counts_by_token_transition']
    transition_table = table(['Target tokens', 'Contrasts', 'Nonzero ΔH₁'],
                             [[k.replace('->', '→'), v['contrasts'], v['nonzero']] for k, v in transitions.items()])
    text = f"""# Word surprisal across Turkish inflections

**Core dataset · Experiment 003 · run_001 · Descriptive analysis**

The run contains {len(samples)} scored samples in 30 lemma families. Each family has four forms in two contexts. The same form can participate in more than one directed contrast. The sample tables count each scored form in its context once.

## 1. Observed word and token NLL

Mean **word NLL**, the primary metric, was **{sequence('all', 'word_nll')} nats** for one, two and three overt affixes. The corresponding means for the complementary measure, NLL per token, were **{sequence('all', 'token_normalized_nll')}**. The share of two-token targets varied across these groups.

Each cell with three numbers gives **mean / median / sample SD**. The two-token column counts targets with two tokens. NLL per token divides each target’s word NLL by its own token count before averaging.

{summary_table('word_nll', 'token_normalized_nll', ['Word NLL', 'NLL per token'])}

![Word NLL and NLL per token by affix count and POS](nll.png)

Noun word NLL means were {sequence('NOUN', 'word_nll')} nats. Verb means were {sequence('VERB', 'word_nll')}. For verbs, mean NLL per token followed a different pattern ({sequence('VERB', 'token_normalized_nll')}). All 30 three-affix nouns had two target tokens, compared with 2 of 30 one-affix nouns.

## 2. Within-family differences

For each directed contrast, Δ equals the value for the form with more overt affixes minus the value for the form with fewer. Each row below represents 30 context differences. We averaged the two contexts within each family, then gave each of the 15 family differences equal weight. The six rows describe separate comparisons.

The first four rows concern nouns. Plural contrasts compare plural with singular at fixed possession. Possession contrasts compare first-person singular possession with no possession at fixed number. The last two rows compare negative with affirmative past-tense verbs at fixed person.

{pair_table('word_nll', 'token_normalized_nll', ['Δ word NLL', 'Δ NLL per token'])}

![Each dot represents a two-context family difference](pairs.png)

All six mean word NLL differences were positive. In the singular possession contrast, the mean word difference was {delta['possession_singular', 'word_nll']['mean']:+.2f} nats while the mean token-normalized difference was {delta['possession_singular', 'token_normalized_nll']['mean']:+.2f} nats per token. In that contrast, {sum(r['token_transition'] == '1->2' for r in units if r['contrast_type'] == 'possession_singular')} of 15 families moved from one target token to two.

## 3. Secondary measures

Predictive entropy summarizes the full distribution at each target position in nats. Rank is one plus the number of logits strictly larger than the target logit. Higher ranks indicate a less preferred target. The table first averages the positions of each word, then summarizes the words. Rank is shown on a log scale only in the plot.

{summary_table(ENTROPY, RANK, ['Mean token entropy', 'Mean target rank'])}

![Mean predictive entropy and target rank by affix count and POS](secondary.png)

The overall mean target rank was {index['all', 'all', RANK]['mean']:,.2f} and the median was {index['all', 'all', RANK]['median']:,.2f}. The difference between these summaries reflects the long upper tail. The following paired summaries retain the same six contrasts and two-context averaging rule.

{pair_table(ENTROPY, RANK, ['Δ mean entropy', 'Δ mean rank'])}

### Shared-prefix diagnostic

All 180 comparisons had identical prefix text and prefix token IDs within each pair. Stored target spans and token counts matched the frozen records. The first predictive distribution precedes the first target token, so its expected entropy difference is zero. The recorded values differed in **{len(deviations)} of 180** comparisons.

{transition_table}

The largest absolute difference was **{abs(deviations[largest]):.8f} nats** ({largest}, *{example['lower_target']}* → *{example['higher_target']}*). The run used one recorded RTX 3060 Laptop FP16/FP32 profile and a single evaluation identity. The archive cannot isolate the numerical cause. All values were retained, including the small discrepancies. First-position differences should be treated as a numerical diagnostic.

Subsequent entropy exists for the 120 two-token targets. For paired differences it is defined only for the 52 two-to-two comparisons (26 two-context family contrasts). Blank cells identify undefined quantities. No zero substitution was applied.

## 4. Interpretation limits

The sample distributions describe this selected vocabulary, these contexts and this model. The two-affix verb group combines first-person affirmative and third-person negative forms. The pooled verb means for NLL per token decline across affix counts. Both within-person negation contrasts have positive mean differences. Those comparisons answer different questions because only the latter hold person fixed.

Word NLL sums the surprisal of the actual target tokens. Predictive entropy describes uncertainty across alternatives. A mixed one-to-two comparison averages entropy over different numbers of positions.

Token count and surface length vary across the design. None of the 180 contrasts matches both. Lexical frequency was unavailable, and some pilot inputs recur. These observations cannot isolate an effect of affix count. No hypothesis decision, significance test, confidence interval, bootstrap or supplementary measurement is included.

## 5. Integrity and reproducibility

The frozen E6a release and the run’s v0.7 configuration matched. The four archived references passed their original checks. JSONL and CSV agreed on 240 successful measurements with no missing, duplicate or extra IDs. Each joined row matched the full frozen record SHA-256, approved review and morphology evidence. The 60 comparison groups supplied 180 distinct directed contrasts and 90 family-by-contrast summaries.

The analysis reads the archived measurements offline. From the repository root, use the project environment with Matplotlib and markdown-it-py installed. Select a new destination for each reproduction.

~~~powershell
.venv/Scripts/python.exe -B scripts/describe_core_run.py --output-dir .cache/core_f2_reproduction
~~~

The CSV tables retain full precision. Sample SD uses n − 1 and is blank for fewer than two usable values. Quartiles use linear interpolation. The summary tables report the number of usable and undefined values. Within each contrast, token transitions are identical across both contexts of each family.

The audit verifies the accepted protocol in UTF-8 with LF endings and the frozen manifest identifier over the input hash map. It also records exact file hashes, including the local protocol and the complete manifest file. These file hashes can differ from the two identifiers.

- [Joined samples](samples.csv) · [Directed pairs](paired_differences.csv) · [Two-context family differences](family_differences.csv)
- [Sample distributions](sample_summary.csv) · [Contrast distributions](contrast_summary.csv) · [Family summaries](family_summary.csv) · [Group summaries](group_summary.csv)
- [Source hashes, coverage and entropy discrepancies](validation.json)

## 6. Word NLL by family and group

The family rows summarize eight scored samples each. Each comparison group contains four forms in one context. These spreads are descriptive sample SDs. The linked tables include all metrics.

### Lemma families

{unit_table('lemma_family_id', 'Family')}

### Comparison groups

{unit_table('comparison_group_id', 'Group')}
"""
    (output / 'report.md').write_text(text, encoding='utf-8', newline='\n')
    write_html(output, text)


def write_html(output, text):
    from markdown_it import MarkdownIt
    md = MarkdownIt().enable('table')
    body = md.render(text)
    for image in output.glob('*.png'):
        src = b64encode(image.read_bytes()).decode()
        body = body.replace(f'src="{image.name}"', f'src="data:image/png;base64,{src}"')
    for title in ('Lemma families', 'Comparison groups'):
        head = f'<h3>{title}</h3>'
        start = body.index(head)
        end = body.index('</table>', start) + len('</table>')
        body = (body[:start] + f'<details><summary>{title}</summary>'
                + body[start+len(head):end] + '</details>' + body[end:])
    body = body.replace('<table>', '<div class="table"><table>').replace('</table>', '</table></div>')
    page = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Word surprisal across Turkish inflections · Core run 001</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f6;color:#142d42;font:17px/1.58 system-ui,sans-serif}
main{max-width:1110px;padding:4% 5%;margin:auto;background:white;border-top:7px solid #08776f}
h1,h2{font-family:Georgia,serif;letter-spacing:-.025em;line-height:1.15}
h1{font-size:clamp(2.1rem,5vw,3.5rem);margin:.2em 0}h2{margin-top:2em;padding-top:1em;border-top:1px solid #bacfd0}
h1+p,h3,a,summary{color:#07675f}h1+p{font-size:.88rem;letter-spacing:.04em}
p,ul{max-width:84ch}a{text-underline-offset:3px}img{width:100%;display:block}p:has(img){max-width:none;margin:1.6em 0}
.table,pre{overflow:auto}table{width:100%;border-collapse:collapse;font-size:.88rem;white-space:nowrap;font-variant-numeric:tabular-nums}
th{background:#17364b;color:white;text-align:left}td,th{padding:.58em .85em;border-bottom:1px solid #dbe4e8}
tr:nth-child(even){background:#f4f8f9}pre{background:#eef5f4;padding:1em;font-size:.86rem}
details{border-top:1px solid #d4e1e2}summary{padding:.8em 0;cursor:pointer;font-weight:bold}
@media print{body{background:white;font-size:10pt}main{padding:0}h2,h3{break-after:avoid}tr,img{break-inside:avoid}table{font-size:8pt}.table,pre{overflow:visible}pre{white-space:pre-wrap}}
</style><main>""" + body + '</main></html>\n'
    (output / 'report.html').write_text(page, encoding='utf-8', newline='\n')
