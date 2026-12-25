"""Render F4 tables and figures from verified, separately estimated cohorts."""
from base64 import b64encode
from pathlib import Path
from statistics import mean
from string import Template

from scripts.core_descriptive_report import LABELS, COLORS, INK, POS

TEMPLATE = Path(__file__).with_name('f4_report.md.in')
ORDER = [(cohort, k) for cohort in ('core', 'supplement') for k in LABELS
         if cohort == 'core' or k in ('possession_plural', 'negation_first')]
WORD, TOKEN = 'word_nll', 'token_normalized_nll'
H, SECOND = 'mean_token_predictive_entropy', 'mean_subsequent_token_entropy'
RANK = 'mean_token_target_rank'


def table(header, rows):
    def line(row):
        return '| ' + ' | '.join(map(str, row)) + ' |'
    return '\n'.join([line(header), line(['---'] + ['---:'] * (len(header)-1)), *map(line, rows)])


def get(data, key, metric, stratum='all'):
    cohort, contrast = key
    return next(r for r in data[cohort]['estimates'] if r['contrast_type'] == contrast and
                r['metric'] == metric and r['stratum'] == stratum)


def number(x):
    if x is None:
        return '—'
    if x == 0:
        return '0'
    return (f'{x:+.4g}' if abs(x) < .01 else f'{x:+,.2f}').replace('-', '−')


def estimate(row):
    if row['n'] < 2:
        return number(row['mean'])
    return f"{number(row['mean'])} [{number(row['ci_low'])}, {number(row['ci_high'])}]"


def summary_tables(data):
    output = {}
    for cohort in data:
        count_rows = []
        for pos in ('NOUN', 'VERB'):
            for count in (1, 2, 3):
                group = [s for s in data[cohort]['sample'] if s['pos'] == pos and s['affix_count'] == count]
                if group:
                    count_rows.append([POS[pos], count, len(group), sum(s['token_count'] == 2 for s in group),
                                       *(f'{mean(s[k] for s in group):.2f}' for k in (WORD, TOKEN))])
        output[cohort + '_counts'] = table(['POS', 'Affixes', 'Words', 'K = 2', 'Word NLL', 'NLL/token'], count_rows)
        contrast_rows, variability, secondary = [], [], []
        for key in ORDER:
            if key[0] != cohort:
                continue
            w, t, h, second, rank = [get(data, key, m) for m in (WORD, TOKEN, H, SECOND, RANK)]
            label = LABELS[key[1]]
            contrast_rows.append([label, w['affix_transition'].replace('->', '→'), w['n'], estimate(w), estimate(t)])
            variability.append([label, f"{w['positive']}/{w['n']}", number(w['median']), f"{w['sd']:.2f}",
                                number(w['minimum']), number(w['maximum'])])
            secondary.append([label, estimate(h), second['n'], estimate(second), number(rank['median'])])
        unit = 'Families' if cohort == 'core' else 'Pairs'
        output[cohort + '_effects'] = table(['Contrast', 'Affixes', unit, 'Δ Word NLL [95% CI]',
                                            'Δ NLL/token [95% CI]'], contrast_rows)
        output[cohort + '_variation'] = table(['Contrast', 'Positive', 'Median', 'SD', 'Min', 'Max'], variability)
        output[cohort + '_entropy'] = table(['Contrast', 'Δ Mean H [95% CI]', 'H₂ n', 'Δ H₂ [95% CI]',
                                            'Median Δ rank'], secondary)
    strata = []
    for key in ORDER[:6]:
        cells = []
        for layer in ('single_single', 'multi_multi', 'same_token_count', 'mixed_token_count'):
            w = get(data, key, WORD, layer)
            cells.append(f"{number(w['mean'])} ({w['n']})" if w['n'] else '—')
        strata.append([LABELS[key[1]], *cells])
    output['sensitivity'] = table(['Core contrast', '1→1', '2→2', 'Same K', '1→2'], strata)
    return output


def plot(dest, data, metrics, titles, limits, name):
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator
    fig = Figure(figsize=(12.4, 6.45), facecolor='white')
    axes = fig.subplots(1, 2)
    fig.subplots_adjust(left=.27, right=.975, bottom=.115, top=.91, wspace=.13)
    y = [8.1, 7.15, 6.2, 5.25, 4.3, 3.35, 1.45, .50]
    labels = []
    for key in ORDER:
        unit = get(data, key, metrics[0])
        n = str(unit['n'])
        if metrics[1] == SECOND:
            n += ' / ' + str(get(data, key, SECOND)['n'])
        labels.append(LABELS[key[1]] + '   ' + n)
    for col, (ax, metric, title, bounds) in enumerate(zip(axes, metrics, titles, limits)):
        ax.set_title(title, color=INK, loc='left', fontsize=13, weight='bold', pad=13)
        ax.set_xlim(bounds)
        ax.set_ylim(-.06, 9.25)
        ax.set_yticks(y, labels if col == 0 else ['']*8)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
        ax.tick_params(axis='both', length=0, colors=INK, pad=8, labelsize=10)
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='x', color='#dfe8ec', linewidth=.7)
        ax.axvline(0, color='#657789', lw=1.1)
        for pos, text in [(8.93, 'CORE    /    FAMILIES'), (2.32, 'SUPPLEMENT    /    PAIRS')]:
            ax.axhspan(pos-.29, pos+.29, color='#edf3f6', zorder=1)
            if col == 0:
                ax.text(-.73, pos, text, transform=ax.get_yaxis_transform(), va='center',
                        fontsize=10, color=INK, weight='bold')
        for key, level in zip(ORDER, y):
            row = get(data, key, metric)
            color = COLORS[row['pos']]
            values = [u['delta_' + metric] for u in data[key[0]]['units']
                      if u['contrast_type'] == key[1] and u['delta_' + metric] is not None]
            if any(v < bounds[0] or v > bounds[1] for v in values):
                raise ValueError('Unit outside figure limits')
            # Stack neighboring points vertically, preserving exact x coordinates.
            last = []
            for value in sorted(values):
                lane = next((i for i, v in enumerate(last) if value-v > .026*(bounds[1]-bounds[0])), len(last))
                if lane == len(last):
                    last.append(value)
                else:
                    last[lane] = value
                ax.scatter(value, level+.03+.070*lane, s=10, c=color, alpha=.68, edgecolor='none')
            if row['n'] == 0:
                ax.text(.55, level, 'No complete units', transform=ax.get_yaxis_transform(),
                        fontsize=9, color='#6b7782', va='center')
            else:
                if row['n'] >= 2:
                    ax.plot([row['ci_low'], row['ci_high']], [level-.19]*2, color=color,
                            lw=2.4, solid_capstyle='round', marker='|', markersize=8)
                ax.scatter(row['mean'], level-.19, s=49, color=color, marker='D', zorder=5,
                           edgecolor='white', linewidth=.8)
        ax.set_xlabel('Difference (more affixes − fewer affixes)', color=INK, fontsize=10, labelpad=8)
    fig.savefig(dest / name, dpi=160, metadata={'Software': 'F4'})


def render(dest, data, reproduced):
    from markdown_it import MarkdownIt
    plot(dest, data, [WORD, TOKEN], ['Word NLL  ·  nats', 'NLL per token  ·  nats/token'],
         [(-3.1, 12.6), (-8.8, 6.9)], 'surprisal.png')
    plot(dest, data, [H, SECOND], ['Mean entropy  ·  nats', 'Second-position entropy  ·  nats'],
         [(-2.6, 2.75), (-3.8, 5.2)], 'entropy.png')
    text = Template(TEMPLATE.read_text(encoding='utf-8')).substitute(
        **summary_tables(data), match_count=sum(reproduced.values()))
    (dest / 'report.md').write_text(text, encoding='utf-8', newline='\n')
    body = MarkdownIt().enable('table').render(text)
    for image in dest.glob('*.png'):
        src = b64encode(image.read_bytes()).decode()
        body = body.replace(f'src="{image.name}"', f'src="data:image/png;base64,{src}"')
    body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Turkish inflection and word surprisal · F4</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff3f5;color:#142d42;font:17px/1.58 system-ui,sans-serif}
main{max-width:1120px;padding:4% 5%;margin:auto;background:white;border-top:7px solid #08776f}
h1,h2{font-family:Georgia,serif;letter-spacing:-.025em;line-height:1.15}
h1{font-size:clamp(2.1rem,5vw,3.4rem);margin:.2em 0}h2{margin-top:1.65em;border-top:1px solid #bacfd0;padding-top:1em}
h1+p,h3,a{color:#07675f}h1+p{font-size:.9rem;letter-spacing:.04em}
p,ul,ol{max-width:84ch}a{text-underline-offset:3px}img{width:100%;display:block}p:has(img){max-width:none;margin:1em 0}
p:has(img)+p{font-size:.92em;color:#41596d}blockquote{border-left:4px solid #08776f;background:#eef7f5;margin:1.6em 0;padding:.15em 1.25em}
.scroll,pre{overflow:auto}table{width:100%;border-collapse:collapse;font-size:.87rem;white-space:nowrap;font-variant-numeric:tabular-nums}
th{background:#17364b;color:white;text-align:left}td,th{padding:.52em .7em;border-bottom:1px solid #dbe4e8}
tr:nth-child(even){background:#f4f8f9}pre{background:#eef5f4;padding:1em;font-size:.86rem}code{overflow-wrap:anywhere}
@media print{body{background:white;font-size:10pt}main{padding:0}h2,h3{break-after:avoid}
tr,img,table,blockquote{break-inside:avoid}table{font-size:8pt}.scroll,pre{overflow:visible}pre{white-space:pre-wrap}}
</style><main>""" + body + '</main></html>\n'
    (dest / 'report.html').write_text(page, encoding='utf-8', newline='\n')
