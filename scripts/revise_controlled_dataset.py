"""Build a fresh draft from the reviewed sev release and export pending rows."""

import argparse
from collections import Counter
import csv
import io
import json
from pathlib import Path

if __package__:
    from . import build_controlled_dataset as controlled
else:
    import build_controlled_dataset as controlled


SOURCE = controlled.ROOT / 'data/main/controlled_v2_sev_revision'
SOURCE_PLAN = controlled.ROOT / 'data/design/controlled_main_plan.sev_revision.v1.json'
DECISIONS = controlled.ROOT / 'data/review_batches/controlled_v2_sev_revision/decisions.csv'


def migrate(old, old_groups, previous, records, groups):
    """Rebind decisions only for identical content and identical local groups."""
    controlled.validate_controlled(old, old_groups)
    controlled.validate_review(old, old_groups, previous)
    controlled.validate_controlled(records, groups)
    result = controlled.review_template(records, groups)
    if previous['dataset_version'] == result['dataset_version']:
        raise ValueError('A revision requires a new dataset version')
    by_id = {r['sample']['sample_id']: r for r in old}
    decisions = {e['sample_id']: e for e in previous['samples']}
    prior_groups = {g['comparison_group_id']: g for g in old_groups}
    current_groups = {g['comparison_group_id']: g for g in groups}
    for record, entry in zip(records, result['samples']):
        sample_id = entry['sample_id']
        group_id = record['design']['comparison_group_id']
        if (sample_id in by_id and prior_groups.get(group_id) == current_groups[group_id]
                and controlled.record_sha256(dict(by_id[sample_id], dataset_version=result['dataset_version']))
                == entry['sample_sha256']):
            for field in controlled.REVIEW_FIELDS:
                entry[field] = decisions[sample_id][field]
    controlled.validate_review(records, groups, result)
    return result


def packet(records, evidence, review):
    pending = {e['sample_id'] for e in review['samples'] if e['status'] == 'pending'}
    rows = csv.DictReader(io.StringIO(controlled.review_csv(records)))
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=rows.fieldnames, lineterminator='\n')
    writer.writeheader()
    writer.writerows(row for row in rows if row['sample_id'] in pending)

    lines = [f"# İnceleme bekleyen {len(pending)} kayıt", '', review['dataset_version'], '',
             'Kalın sözcük hedeftir. Devamı yalnız insan incelemesi içindir.',
             'Bağlamı, seçili çözümlemeyi, alternatifleri ve grup içi karşılaştırmayı birlikte değerlendirin.',
             'Gerçek kararları pending.csv kopyasına yazın. ∅ yüzeyde görünmeyen biçimi gösterir.', '']
    analyses = {item['sample_id']: item['analyses'] for item in evidence}
    last_group = None
    for record in records:
        sample, design = record['sample'], record['design']
        sid = sample['sample_id']
        if sid not in pending:
            continue
        group = design['comparison_group_id']
        if group != last_group:
            lines += [f"## {group} · {sample['lemma']} ({sample['pos']})", '',
                      '| Kimlik | İnceleme cümlesi | Seçili Zeyrek analizi | Açık ek | Token | Diğer analizler |',
                      '| --- | --- | --- | ---: | ---: | --- |']
            last_group = group
        continuation = design['continuation_for_review']
        sentence = sample['prefix'] + '**' + sample['target'] + '**' + (' ' if continuation != '.' else '') + continuation
        paths = []
        for analysis in analyses[sid]:
            path = ' + '.join(f"{m['id']}({m['surface'] or '∅'})" for m in analysis['morphemes'])
            paths.append(f"{analysis['dictionary_id']} · {path}")
        selected = paths.pop(sample['selected_analysis_index'])
        lines.append(f"| {sid} | {sentence} | {selected} | {sample['affix_count']} | "
                     f"{record['tokenization']['token_count']} | {' / '.join(paths) or 'Yok'} |")
    return {'pending.csv': stream.getvalue(), 'review_packet.md': '\n'.join(lines) + '\n'}


def build_revision(plan, output, packet_dir):
    output, packet_dir = output.resolve(), packet_dir.resolve()
    if (not packet_dir.is_relative_to(controlled.ROOT) or packet_dir.exists()
            or packet_dir.is_relative_to(output) or output.is_relative_to(packet_dir)):
        raise ValueError('Use separate new dataset and review directories within the repository')
    controlled.run(SOURCE_PLAN, SOURCE, check=True)
    old = controlled.read_jsonl(SOURCE / 'dataset.jsonl')
    old_groups = json.loads((SOURCE / 'groups.json').read_bytes())
    previous = json.loads((SOURCE / 'review.json').read_bytes())
    if controlled.import_decisions(old, old_groups, controlled.review_template(old, old_groups),
                                   DECISIONS.read_text(encoding='utf-8-sig')) != previous:
        raise ValueError('Source review differs from the archived decisions')

    controlled.run(plan, output)
    records = controlled.read_jsonl(output / 'dataset.jsonl')
    groups = json.loads((output / 'groups.json').read_bytes())
    review = migrate(old, old_groups, previous, records, groups)
    files = packet(records, controlled.read_jsonl(output / 'analyses.jsonl'), review)
    # Only the blank template in the newly created directory may be replaced.
    manifest = output / 'review.json'
    if json.loads(manifest.read_bytes()) != controlled.review_template(records, groups):
        raise ValueError('The new template already contains changes')
    temporary = output / 'review.json.tmp'
    with temporary.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(controlled.json_text(review))
    temporary.replace(manifest)
    packet_dir.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (packet_dir / name).write_text(content, encoding='utf-8', newline='\n')
    return Counter(row['status'] for row in review['samples'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--packet-dir', type=Path, required=True)
    args = parser.parse_args()
    print(controlled.json_text(build_revision(args.plan, args.output_dir, args.packet_dir)))
