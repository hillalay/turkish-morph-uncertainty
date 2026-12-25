"""Build the Turkish manuscript tables, standalone HTML and print figures from 007."""
import argparse
import base64
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from markdown_it import MarkdownIt

from scripts import analyze_berturk as compare, analyze_f4 as f4
from scripts.describe_core_run import ROOT, require

DEST = ROOT/'results/analysis/experiment_007_model_comparison'
TEMPLATE = Path(__file__).with_suffix('.md.in')
LABEL = dict(number_without_possession='Çoğul · iyeliksiz', number_with_possession='Çoğul · iyelikli',
             possession_singular='İyelik · tekil', possession_plural='İyelik · çoğul',
             negation_third='Olumsuzluk · 3. tekil', negation_first='Olumsuzluk · 1. tekil')
TITLES = {'cost': ('Δ Sözcük NLL', 'Δ Negatif PLL-word-l2r'),
          'per_token': ('Δ NLL / token', 'Δ Negatif PLL / token'),
          'entropy': ('Δ Ortalama entropi', 'Δ Ortalama entropi')}


def fmt(x):
    return format(x, '+.2f' if abs(x) >= .005 else '+.4f').replace('.', ',').replace('-', '−')


def interval(row, model):
    d, lo, hi = (row[model + '_' + field] for field in ['delta', 'low', 'high'])
    return f'{fmt(d)} [{fmt(lo)} – {fmt(hi)}]' if lo is not None else fmt(d)


def make_table(rows, title):
    columns = ['Karşıtlık', 'Ek', 'n', 'Nafie-473M', 'BERTurk', 'Uyum']
    body = [[LABEL[r['contrast']], r['affixes'].replace('->','→'), str(r['units']),
             interval(r, 'nafie'), interval(r, 'berturk'), f"{r['agree']}/{r['units']}"] for r in rows]
    md = '\n'.join('| ' + ' | '.join(row) + ' |' for row in [columns, ['---']*6, *body])
    caption = title.split('. ', 1)[1].replace('%',r'\%').replace('Δ',r'$\Delta$')
    tex = [r'\begin{table*}[htbp]', r'\centering\small', r'\caption{' + caption + '}',
           r'\resizebox{\linewidth}{!}{%', r'\begin{tabular}{lccccc}\hline']
    for i, row in enumerate([columns, *body]):
        cells = [s.replace('→', r'$\rightarrow$').replace('−',r'$-$').replace('–','--') for s in row]
        tex.append(' & '.join(cells) + r' \\' + (r'\hline' if i==0 else ''))
    tex.extend([r'\hline\end{tabular}}', r'\par\smallskip\footnotesize '
                r'Köşeli parantezler \%95 kümeli bootstrap güven aralığını gösterir. '
                r'Uyum, aynı yönde sıfır dışı fark gösteren birimlerin oranıdır.', r'\end{table*}'])
    return '**' + title + '**\n\n' + md, '\n'.join(tex)


def figure(rows, endpoint, out):
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10, 'svg.hashsalt':'berturk007',
                         'axes.spines.top':False, 'axes.spines.left':False, 'axes.spines.right':False})
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.25), sharey=True)
    fig.subplots_adjust(left=.273, right=.98, top=.87, bottom=.14, wspace=.12)
    ys = [8, 7, 6, 5, 4, 3, 1, 0]
    for j, (model, color, marker) in enumerate([('nafie','#126663','o'),('berturk','#9b421e','D')]):
        ax = axes[j]
        ax.set_ylim(-.55, 9.15)
        ax.set_axisbelow(True)
        ax.axhspan(-.55, 1.5, color='#f0f4f7', zorder=-2)
        ax.xaxis.grid(color='#dce4e6', linewidth=.75)
        ax.axvline(0, color='#526570', lw=1.1, linestyle='--')
        for y, r in zip(ys, rows):
            v, a, b = [r[model + '_' + k] for k in ('delta','low','high')]
            ax.errorbar(v, y, xerr=[[v-a],[b-v]], color=color, lw=1.8,
                        fmt=marker, markersize=6, capsize=3, markeredgewidth=1.3)
        if endpoint=='cost':
            ax.set_xlim(-.45, 8 if j == 0 else 10)
        elif endpoint=='entropy':
            ax.set_xlim(-1.68, 1.0)
        else:
            ax.set_xlim(-2.6, 3.65)
        label = ('Nafie-473M', 'BERTurk')[j]
        ax.set_title(label + '   /   ' + TITLES[endpoint][j], loc='left', color=color, weight='bold', fontsize=11)
        ax.set_xlabel('Model içi değişim (nat)' if endpoint == 'cost' else 'Model içi değişim (nat/token)')
        ax.spines['bottom'].set_color('#b3c2c7')
        ax.tick_params(length=0, pad=6, colors='#203644')
    axes[0].set_yticks(ys, [LABEL[r['contrast']] + '   (' + str(r['units']) + ')' for r in rows])
    for y, label in [(8.91,'ANA KÜME  /  KÖK AİLESİ'), (2.02,'EK KÜME  /  EŞLEŞEN ÇİFT')]:
        axes[0].text(-.035, y, label, transform=axes[0].get_yaxis_transform(), ha='right',
                     va='center', fontsize=9, color='#466173', weight='bold')
    for ext in ['png', 'svg']:
        fig.savefig(out/(endpoint + '.' + ext), dpi=320,
                    metadata={'Date':None} if ext=='svg' else {})
    plt.close(fig)


def render(out):
    require(out == DEST or out.is_relative_to(ROOT/'.cache'), 'Output directory')
    require(not (out/'report.html').exists(), 'Use a fresh directory')
    meta = f4.read(compare.OUT/'metadata.json')
    for base, items in [(ROOT, meta['inputs']), (compare.OUT, meta['output_sha256'])]:
        for k, h in items.items():
            require(f4.engine.sha256(base/k) == h, k)
    audit = f4.read(DEST/'verification.json')
    require(all(f4.engine.sha256(ROOT / k) == h for k, h in audit['identical_replay_sha256'].items()),
            'Unaudited archive')
    rows = f4.read(compare.OUT/'effects.json')
    out.mkdir(parents=True, exist_ok=True)
    text = TEMPLATE.read_text(encoding='utf8')
    tex = ['% UTF-8, graphicx. Within-model changes, 95% cluster percentile intervals.',
           '% n = families or pairs. Agreement = strictly concordant signs / n.']
    latex = {}
    for endpoint in TITLES:
        main = []
        for c in ('core', 'supplement'):
            for role in ('main', 'sensitivity'):
                sub = sorted([r for r in rows if r['cohort']==c and r['role']==role and r['endpoint']==endpoint],
                             key=lambda r: list(LABEL).index(r['contrast']))
                if role == 'main':
                    main.extend(sub)
                key = endpoint + '_' + c + '_' + role
                if '{{'+key+'}}' in text:
                    caption = next(s[2:] for s in text.splitlines() if s.startswith('% '+key+' '))[len(key)+1:]
                    md, table = make_table(sub, caption)
                    text = text.replace('% '+key+' '+caption+'\n{{'+key+'}}', md)
                    latex[int(caption.split()[1].strip('.'))] = table
        require(len(main)==8, 'Plot coverage')
        figure(main, endpoint, out)
    tex.extend(latex[i] for i in range(1, 11))
    require('{{' not in text, 'Unfilled placeholder')
    html = MarkdownIt('commonmark').enable('table').render(text)
    for name in TITLES:
        uri = 'data:image/svg+xml;base64,' + base64.b64encode((out/(name+'.svg')).read_bytes()).decode()
        html = html.replace('src="'+name+'.png"', 'src="'+uri+'"')
    html = """<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Türkçe çekim karşıtlıkları · Nafie-473M ve BERTurk</title>
<style>
body{margin:3rem auto;max-width:1000px;padding:0 4%;font:17px/1.57 Georgia,serif;color:#172f3c}
h1,h2,h3,table,blockquote{font-family:Arial,sans-serif}h1{font-size:2.05em;line-height:1.15;max-width:850px}
h2{margin-top:2em;border-top:1px solid #bcced4;padding-top:1em;font-size:1.35em;color:#126663}
h3{font-size:1.03em}blockquote{margin:1.5em 0;background:#eef6f5;padding:.3em 1.4em;border-left:4px solid #126663}
p,li{max-width:86ch}a{color:#126663}table{border-collapse:collapse;width:100%;font-size:.87em;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:.5em .45em;border-bottom:1px solid #cbd9df;white-space:nowrap}
th{background:#e6eff2}th:first-child,td:first-child{text-align:left}td:nth-child(4){color:#126663}td:nth-child(5){color:#903b1a}
img{width:100%}p:has(img){max-width:100%}code{font-size:.88em;overflow-wrap:anywhere}
@media(max-width:800px){table{display:block;overflow:auto}body{font-size:15px}}
@media print{@page{size:A4;margin:16mm}body{font-size:10pt;margin:0;padding:0}table{font-size:8.4pt}
h2,h3,p:has(strong),p:has(img){break-after:avoid}table,img,blockquote{break-inside:avoid}a{color:inherit}}
</style><body>""" + html + '</body></html>'
    for name, body in [('report.html',html),('report.md',text),('tables.tex','\n\n'.join(tex))]:
        (out/name).write_text(body, encoding='utf8', newline='\n')
    f4.save(out/'manifest.json', dict(source=f4.hashes([Path(__file__), TEMPLATE, DEST/'verification.json', compare.OUT/'effects.json',
            compare.OUT/'metadata.json']), matplotlib=matplotlib.__version__,
            outputs={p.name:f4.engine.sha256(p) for p in out.iterdir() if p.is_file()}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEST)
    render(parser.parse_args().output.resolve())
