"""Split family-preserving review batches and merge explicit partial decisions."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from . import build_controlled_dataset as controlled
else:
    import build_controlled_dataset as controlled


OUTPUT = controlled.ROOT / 'data/review_batches/controlled_v2_shared'
PUBLIC_SPACE_LEMMAS = {'park', 'sokak', 'köy', 'şehir', 'müze'}


def attention_notes(record):
    sample, design = record['sample'], record['design']
    notes = []
    if sample['lemma'] in PUBLIC_SPACE_LEMMAS and design['form_id'] in ('f3', 'f4'):
        notes.append('İyelikli kamusal mekân: dilbilgisel olabilir; sahiplik/aidiyet yorumunun bu kısa bağlamda doğallığını değerlendirin.')
    if sample['lemma'] == 'sev' and 'İlk karşılaşmada' in sample['prefix']:
        notes.append('Şehirle “ilk karşılaşma” ifadesinin doğallığını değerlendirin; “Kısa sürede bu şehri ” olası yeni bağlam önerisidir, mevcut veri değiştirilmedi.')
    return notes


def batches(records):
    families = defaultdict(list)
    for record in records:
        families[record['design']['lemma_family_id']].append(record)
    result = {'ceren': [], 'hilal': []}
    for pos in ('NOUN', 'VERB'):
        ids = sorted(family for family, members in families.items() if members[0]['sample']['pos'] == pos)
        for number, family in enumerate(ids):
            assignee = 'ceren' if number % 2 == (0 if pos == 'NOUN' else 1) else 'hilal'
            result[assignee].extend(sorted(families[family], key=lambda r: r['sample']['sample_id']))
    if sorted(r['sample']['sample_id'] for members in result.values() for r in members) != sorted(r['sample']['sample_id'] for r in records):
        raise ValueError('Review batches must partition all samples exactly once')
    return result


def review_packet(assigned):
    lines = ['# Paylaşılan insan incelemesi — 240 aday', '',
             'İş bölümü kullanıcı tarafından iki kişi arasında paylaşılmak üzere istendi.',
             'Atamalar insan onayı değildir. Bütün karar hücreleri başlangıçta pending kalır.',
             'Cümle devamları yalnız inceleme içindir; model yalnız prefix + target görür.',
             'Notlar AI ön incelemesidir; dilbilgisi/doğallık kararı ve alternatif analizlerin kontrolü insana aittir.', '']
    for assignee, records in assigned.items():
        lines += [f'## {assignee.title()} — {len(records)} kayıt', '']
        families = defaultdict(list)
        for record in records:
            families[record['design']['lemma_family_id']].append(record)
        for family, members in sorted(families.items()):
            sample = members[0]['sample']
            lines += [f"### {family}: {sample['lemma']} / {sample['pos']}", '',
                      '| Kimlik | İnceleme cümlesi | Seçili morfem yolu | Token | Alternatif analiz | AI dikkat notu |',
                      '| --- | --- | --- | ---: | ---: | --- |']
            for record in members:
                sample, design = record['sample'], record['design']
                continuation = design['continuation_for_review']
                text = sample['prefix'] + '**' + sample['target'] + '**' + ('' if continuation == '.' else ' ') + continuation
                notes = ' '.join(attention_notes(record)) or 'Ek dikkat notu yok; insan kontrolü yine gerekli.'
                lines.append(f"| {sample['sample_id']} | {text} | {'+'.join(design['morpheme_ids'])} | {record['tokenization']['token_count']} | {len(sample['morphological_analyses'])} | {notes} |")
            lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def build_artifacts(directory):
    records = controlled.read_jsonl(directory / 'dataset.jsonl')
    groups = json.loads((directory / 'groups.json').read_bytes())
    controlled.validate_controlled(records, groups)
    assigned = batches(records)
    all_rows = list(csv.DictReader(io.StringIO(controlled.review_csv(records))))
    fields = list(all_rows[0])
    artifacts, assignments = {}, {}
    for assignee, members in assigned.items():
        ids = {record['sample']['sample_id'] for record in members}
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(row for row in all_rows if row['sample_id'] in ids)
        artifacts[f'{assignee}.csv'] = stream.getvalue()
        assignments[assignee] = {'assignee': 'Ceren' if assignee == 'ceren' else 'Hilal Ay',
                                 'sample_count': len(members),
                                 'pos_counts': dict(Counter(record['sample']['pos'] for record in members)),
                                 'family_ids': sorted({record['design']['lemma_family_id'] for record in members}),
                                 'sample_ids': sorted(ids)}
    attention = [{'sample_id': r['sample']['sample_id'], 'notes': attention_notes(r)} for r in records if attention_notes(r)]
    assignment = {'status': 'assigned_not_human_approved',
                  'source_input_sha256': {name: controlled.sha256(directory / name) for name in ('dataset.jsonl', 'groups.json', 'review_sheet.csv')},
                  'assignments': assignments, 'ai_attention_count': len(attention), 'ai_attention': attention,
                  'human_decisions_created': 0}
    artifacts['assignment.json'] = controlled.json_text(assignment)
    artifacts['review_packet.md'] = review_packet(assigned)
    return artifacts, assignment


def merge_partial(records, groups, previous, csv_text):
    controlled.validate_review(records, groups, previous)
    template_reader = csv.DictReader(io.StringIO(controlled.review_csv(records), newline=''))
    template = {row['sample_id']: row for row in template_reader}
    fields = template_reader.fieldnames
    previous_by_id = {row['sample_id']: row for row in previous['samples']}
    for sample_id, row in template.items():
        for field in controlled.REVIEW_FIELDS:
            row[field] = previous_by_id[sample_id][field] or ''
    partial = csv.DictReader(io.StringIO(csv_text, newline=''))
    if partial.fieldnames != fields:
        raise ValueError('Partial review columns must match the original sheet')
    seen = set()
    for row in partial:
        sample_id = row.get('sample_id')
        if sample_id not in template or sample_id in seen or None in row or any(value is None for value in row.values()):
            raise ValueError('Unknown, duplicate or malformed partial review row')
        seen.add(sample_id)
        template[sample_id] = row
    if not seen:
        raise ValueError('Partial review must contain at least one row')
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    writer.writerows(template.values())
    # Existing validator checks every immutable cell/hash and refuses to alter
    # another explicit decision. Missing rows retain their REAL previous state.
    return controlled.import_decisions(records, groups, previous, stream.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset-dir', type=Path, default=controlled.OUTPUT)
    parser.add_argument('--plan', type=Path, default=controlled.PLAN)
    mode = parser.add_subparsers(dest='mode', required=True)
    prepare = mode.add_parser('prepare')
    prepare.add_argument('--output-dir', type=Path, default=OUTPUT)
    prepare.add_argument('--check', action='store_true')
    merge = mode.add_parser('merge')
    merge.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    try:
        controlled.run(args.plan, args.dataset_dir, check=True)
        if args.mode == 'prepare':
            output = args.output_dir.resolve()
            if not output.is_relative_to(controlled.ROOT.resolve()) or output == controlled.ROOT.resolve():
                raise ValueError('Batch output must be inside the repository')
            artifacts, assignment = build_artifacts(args.dataset_dir)
            if args.check:
                if any((output / name).read_bytes() != value.encode('utf-8') for name, value in artifacts.items()):
                    raise ValueError('Review batch artifacts differ from the input release')
            else:
                output.mkdir(parents=True, exist_ok=False)
                for name, value in artifacts.items():
                    (output / name).write_text(value, encoding='utf-8', newline='\n')
            print(controlled.json_text({name: item['sample_count'] for name, item in assignment['assignments'].items()}))
        else:
            records = controlled.read_jsonl(args.dataset_dir / 'dataset.jsonl')
            groups = json.loads((args.dataset_dir / 'groups.json').read_bytes())
            previous = json.loads((args.dataset_dir / 'review.json').read_bytes())
            result = merge_partial(records, groups, previous, args.csv.read_text(encoding='utf-8-sig'))
            with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=args.dataset_dir, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(controlled.json_text(result))
            try:
                temporary.replace(args.dataset_dir / 'review.json')
            finally:
                temporary.unlink(missing_ok=True)
            print(controlled.json_text(dict(Counter(row['status'] for row in result['samples']))))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Shared review failed: {exc}\n')


if __name__ == '__main__':
    main()
