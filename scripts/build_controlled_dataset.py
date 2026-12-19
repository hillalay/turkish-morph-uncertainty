"""Build/check a separate v2 candidate release; never attest human decisions."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from functools import lru_cache
import hashlib
import io
import json
import logging
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from turkish_llm_morphology.models.nafie import MODEL_ID, REVISION
from turkish_llm_morphology.morphology import TurkishMorphAnalyzer
from turkish_llm_morphology.morphology.dataset import record_sha256
from turkish_llm_morphology.token_boundary import (
    MEASUREMENT_POLICY, TOKENIZATION_SETTINGS, target_char_spans,
    tokenize_aligned_target, validate_token_spans,
)

if __package__:
    from .build_dataset import build_records, jsonl
    from .validate_dataset import ROOT, read_jsonl, validate_dataset_records, load_nafie_tokenizer
else:
    from build_dataset import build_records, jsonl
    from validate_dataset import ROOT, read_jsonl, validate_dataset_records, load_nafie_tokenizer


SCHEMA_ID = 'urn:turkish-llm-morphology:schema:dataset:v2'
PLAN = ROOT / 'data/design/controlled_main_plan.v1.json'
OUTPUT = ROOT / 'data/main/controlled_v2_draft'
FORMS = ('f1', 'f2', 'f3', 'f4')
PATHS = {
    'NOUN': (('Noun', 'A3sg', 'Dat'), ('Noun', 'A3pl', 'Dat'),
             ('Noun', 'A3sg', 'P1sg', 'Dat'), ('Noun', 'A3pl', 'P1sg', 'Dat')),
    'VERB': (('Verb', 'Past', 'A3sg'), ('Verb', 'Past', 'A1sg'),
             ('Verb', 'Neg', 'Past', 'A3sg'), ('Verb', 'Neg', 'Past', 'A1sg')),
}
PAIRS = {
    'NOUN': (('number_without_possession', 'f1', 'f2'), ('number_with_possession', 'f3', 'f4'),
             ('possession_singular', 'f1', 'f3'), ('possession_plural', 'f2', 'f4')),
    'VERB': (('negation_third', 'f1', 'f3'), ('negation_first', 'f2', 'f4')),
}
IDENTIFIER = re.compile(r'[a-z0-9][a-z0-9._-]{0,127}')
REVIEW_FIELDS = ('status', 'reviewer', 'reviewed_at', 'notes')


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n'


def plan_seeds(plan):
    if (set(plan) != {'plan_version', 'dataset_version', 'status', 'source', 'families'}
            or plan['plan_version'] != 'controlled-main-plan-v1'
            or plan['status'] != 'draft_pending_human_review'
            or not isinstance(plan['dataset_version'], str) or not plan['dataset_version'].strip()
            or not isinstance(plan['source'], str) or not plan['source'].strip()
            or not isinstance(plan['families'], list) or not plan['families']):
        raise ValueError('Unsupported or empty controlled plan')
    seeds, designs, families, lemmas, contexts = [], {}, set(), set(), {}
    for family in plan['families']:
        if set(family) != {'lemma_family_id', 'lemma', 'pos', 'forms', 'contexts'}:
            raise ValueError('Unexpected family fields')
        family_id, pos, lemma = (family[key] for key in ('lemma_family_id', 'pos', 'lemma'))
        if (not isinstance(family_id, str) or not IDENTIFIER.fullmatch(family_id)
                or family_id in families or pos not in PATHS or (pos, lemma) in lemmas):
            raise ValueError('Duplicate or unsupported lemma family')
        families.add(family_id)
        lemmas.add((pos, lemma))
        if set(family['forms']) != set(FORMS) or len(set(family['forms'].values())) != 4:
            raise ValueError(f'{family_id}: exactly four different target forms required')
        if (not isinstance(family['contexts'], list) or len(family['contexts']) != 2
                or len({context['context_template_id'] for context in family['contexts']}) != 2):
            raise ValueError(f'{family_id}: two distinct contexts required')
        for number, context in enumerate(family['contexts'], 1):
            if set(context) != {'context_template_id', 'prefix', 'continuation_for_review'}:
                raise ValueError('Unexpected context fields')
            context_id = context['context_template_id']
            if not IDENTIFIER.fullmatch(context_id):
                raise ValueError('Invalid context identifier')
            content = (context['prefix'], context['continuation_for_review'])
            if context_id in contexts and contexts[context_id] != content:
                raise ValueError('A context ID cannot name different texts')
            contexts[context_id] = content
            if not context['continuation_for_review'].strip() or not context['prefix'][:-1].strip():
                raise ValueError('Context and review continuation must not be empty')
            for form_id, tags in zip(FORMS, PATHS[pos]):
                target = family['forms'][form_id]
                target_char_spans(context['prefix'], target, MEASUREMENT_POLICY)
                sample_id = f'{family_id}-c{number:02d}-{form_id}'
                seeds.append({'sample_id': sample_id, 'prefix': context['prefix'], 'target': target,
                              'lemma': lemma, 'pos': pos, 'morphemes': list(tags)})
                designs[sample_id] = {
                    'lemma_family_id': family_id, 'context_template_id': context_id,
                    'comparison_group_id': f'{family_id}-c{number:02d}', 'form_id': form_id,
                    'morpheme_ids': list(tags), 'word_char_length': len(target),
                    'continuation_for_review': context['continuation_for_review'],
                }
    return seeds, designs


@lru_cache(maxsize=1)
def validator():
    schema_dir = ROOT / 'data/schema'
    base = json.loads((schema_dir / 'dataset.schema.json').read_bytes())
    schema = json.loads((schema_dir / 'dataset.v2.schema.json').read_bytes())
    Draft202012Validator.check_schema(schema)
    registry = Registry().with_resource(base['$id'], Resource.from_contents(base))
    return Draft202012Validator(schema, registry=registry)


def comparison_groups(records):
    grouped = defaultdict(list)
    for record in records:
        grouped[record['design']['comparison_group_id']].append(record)
    groups = []
    for group_id, members in sorted(grouped.items()):
        first = members[0]
        by_form = {r['design']['form_id']: r['sample']['sample_id'] for r in members}
        if len(members) != 4 or set(by_form) != set(FORMS):
            raise ValueError(f'{group_id}: incomplete or repeated form membership')
        groups.append({
            'comparison_group_id': group_id,
            'lemma_family_id': first['design']['lemma_family_id'],
            'context_template_id': first['design']['context_template_id'],
            'pos': first['sample']['pos'], 'members': by_form,
            'contrasts': [{'contrast_id': f'{group_id}-{kind}', 'contrast_type': kind,
                           'lower_affix_sample_id': by_form[low], 'higher_affix_sample_id': by_form[high]}
                          for kind, low, high in PAIRS[first['sample']['pos']]],
        })
    return groups


def validate_controlled(records, groups, *, tokenizer=None):
    if not records:
        raise ValueError('Controlled dataset must not be empty')
    for record in records:
        errors = list(validator().iter_errors(record))
        if errors:
            raise ValueError(f'v2 schema: {errors[0].message}')
    validate_dataset_records([r['sample'] for r in records])
    versions, seen_text, family_identity, lemma_identity, context_text = set(), set(), {}, {}, {}
    blocks, family_contexts = defaultdict(list), defaultdict(set)
    for record in records:
        sample, design, tokens = (record[key] for key in ('sample', 'design', 'tokenization'))
        versions.add(record['dataset_version'])
        family_id, group_id = design['lemma_family_id'], design['comparison_group_id']
        identity = (sample['pos'], sample['lemma'])
        if (family_id in family_identity and family_identity[family_id] != identity
                or identity in lemma_identity and lemma_identity[identity] != family_id):
            raise ValueError('Lemma family identity is inconsistent')
        family_identity[family_id], lemma_identity[identity] = identity, family_id
        context = (sample['prefix'], design['continuation_for_review'])
        context_id = design['context_template_id']
        if context_id in context_text and context_text[context_id] != context:
            raise ValueError('Context identity is inconsistent')
        context_text[context_id] = context
        family_contexts[family_id].add(context_id)
        text_key = (sample['prefix'], sample['target'])
        if text_key in seen_text:
            raise ValueError('Duplicate prefix/target')
        seen_text.add(text_key)
        if sample['pos'] not in PATHS:
            raise ValueError('Only NOUN/VERB controlled groups are supported')
        form_index = FORMS.index(design['form_id'])
        tags = PATHS[sample['pos']][form_index]
        if tuple(design['morpheme_ids']) != tags or design['word_char_length'] != len(sample['target']):
            raise ValueError('Form tags or character length disagree')
        selected = sample['morphological_analyses'][sample['selected_analysis_index']]
        visible_tags = [tag for tag in tags if tag not in ('Verb', 'Noun', 'A3sg')]
        if ([affix['label'] for affix in selected['affixes']] != visible_tags
                or sample['affix_count'] != (1, 2, 2, 3)[form_index]):
            raise ValueError('Selected overt morphology disagrees with the controlled form')
        features = sample['morphological_features']
        if sample['pos'] == 'NOUN':
            if features['case'] != 'dative' or features['number'] != ('singular' if form_index in (0, 2) else 'plural'):
                raise ValueError('Noun form must preserve dative and the specified number')
        elif (features['tense'] != 'past' or features['mood'] != 'indicative'
              or features['number'] != 'singular'
              or features['person'] != ('third' if form_index in (0, 2) else 'first')
              or features['polarity'] != ('positive' if form_index < 2 else 'negative')):
            raise ValueError('Verb form changes a controlled feature')
        linguistic, measured = target_char_spans(sample['prefix'], sample['target'], MEASUREMENT_POLICY)
        alignment = tokens['alignment']
        count = tokens['token_count']
        start = len(tokens['prefix_token_ids'])
        if (count != len(tokens['target_token_ids'])
                or alignment['target_token_indices'] != list(range(start, start + count))
                or alignment['linguistic_target_char_span'] != linguistic
                or alignment['measured_target_char_span'] != measured):
            raise ValueError('Token counts or target boundaries disagree')
        validate_token_spans(alignment['target_token_indices'], alignment['target_token_char_spans'], measured)
        if tokenizer is not None and tokenize_record(tokenizer, sample) != tokens:
            raise ValueError('Saved tokenization differs from the pinned tokenizer')
        blocks[group_id].append(record)
    if len(versions) != 1 or any(len(contexts) != 2 for contexts in family_contexts.values()):
        raise ValueError('Mixed versions or incomplete two-context families')
    for group_id, members in blocks.items():
        block_keys = {(r['design']['lemma_family_id'], r['design']['context_template_id'],
                       r['sample']['prefix'], tuple(r['tokenization']['prefix_token_ids'])) for r in members}
        if len(block_keys) != 1:
            raise ValueError(f'{group_id}: contrasts require the same family, context and prefix IDs')
    if groups != comparison_groups(records):
        raise ValueError('Comparison manifest differs from the complete controlled groups')


def tokenize_record(tokenizer, sample):
    result = tokenize_aligned_target(tokenizer, sample['prefix'], sample['target'])
    if result['status'] != 'ok':
        raise ValueError(f"{sample['sample_id']}: {result['error']['message']}")
    start = result['alignment']['target_token_indices'][0]
    return {'status': 'ok', 'prefix_token_ids': result['input_ids'][:start],
            'target_token_ids': result['input_ids'][start:],
            'token_count': len(result['input_ids']) - start, 'alignment': result['alignment']}


def build(plan, analyzer, tokenizer):
    seeds, designs = plan_seeds(plan)
    samples, evidence = build_records(seeds, analyzer)
    records = [{'schema_id': SCHEMA_ID, 'dataset_version': plan['dataset_version'], 'sample': sample,
                'design': designs[sample['sample_id']], 'tokenization': tokenize_record(tokenizer, sample)}
               for sample in samples]
    groups = comparison_groups(records)
    validate_controlled(records, groups)
    return records, groups, evidence


def review_template(records, groups):
    return {'dataset_version': records[0]['dataset_version'], 'groups_sha256': record_sha256({'groups': groups}),
            'samples': [{'sample_id': r['sample']['sample_id'], 'sample_sha256': record_sha256(r),
                         'status': 'pending', 'reviewer': None, 'reviewed_at': None, 'notes': ''}
                        for r in records]}


def validate_review(records, groups, review, *, require_approved=False):
    template = review_template(records, groups)
    if (set(review) != set(template) or review['dataset_version'] != template['dataset_version']
            or review['groups_sha256'] != template['groups_sha256']):
        raise ValueError('Review version/group manifest is stale')
    entries = review['samples']
    by_id = {r['sample_id']: r for r in entries}
    if len(by_id) != len(entries) or set(by_id) != {r['sample']['sample_id'] for r in records}:
        raise ValueError('Review IDs must match without duplicates')
    for expected in template['samples']:
        entry = by_id[expected['sample_id']]
        if (set(entry) != set(expected) or entry['sample_sha256'] != expected['sample_sha256']
                or entry['status'] not in ('pending', 'approved', 'rejected')
                or not isinstance(entry['notes'], str)):
            raise ValueError('Stale or invalid review entry')
        if entry['status'] == 'pending':
            if entry['reviewer'] is not None or entry['reviewed_at'] is not None:
                raise ValueError('Pending review must not imply an attestation')
        else:
            if not isinstance(entry['reviewer'], str) or not entry['reviewer'].strip():
                raise ValueError('Explicit reviewer required')
            if not isinstance(entry['reviewed_at'], str):
                raise ValueError('Explicit timezone-aware review date required')
            when = datetime.fromisoformat(entry['reviewed_at'])
            if when.tzinfo is None or when.utcoffset() is None:
                raise ValueError('Review date must have a timezone')
            if entry['status'] == 'rejected' and not entry['notes'].strip():
                raise ValueError('Rejected samples require a reason')
        if require_approved and entry['status'] != 'approved':
            raise ValueError(f"Human review pending/rejected: {entry['sample_id']}")


def summary(records, groups):
    cells, tokens = Counter(), Counter()
    for record in records:
        sample = record['sample']
        cells[f"{sample['pos']}:{sample['affix_count']}"] += 1
        tokens[str(record['tokenization']['token_count'])] += 1
    return {'status': 'draft_not_frozen', 'sample_count': len(records),
            'lemma_family_count': len({r['design']['lemma_family_id'] for r in records}),
            'comparison_group_count': len(groups), 'contrast_count': sum(len(g['contrasts']) for g in groups),
            'pos_affix_counts': dict(sorted(cells.items())), 'target_token_counts': dict(sorted(tokens.items())),
            'word_char_length_range': [min(r['design']['word_char_length'] for r in records),
                                       max(r['design']['word_char_length'] for r in records)],
            'exclusions': [], 'frequency_controlled': False,
            'notes': ['Not independent rows; inference must respect lemma-family dependence.',
                      'Shared-prefix first-token entropy cannot identify target morphology.',
                      'No automatic grammaticality, protocol approval or human-review claim.']}


def review_csv(records):
    stream = io.StringIO(newline='')
    fields = ('sample_id', 'lemma_family_id', 'comparison_group_id', 'pos', 'lemma', 'form_id',
              'prefix', 'target', 'continuation_for_review', 'affix_count', 'morpheme_ids',
              'word_char_length', 'token_count', 'sample_sha256', *REVIEW_FIELDS)
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for r in records:
        row = {**r['sample'], **r['design'], 'token_count': r['tokenization']['token_count'],
               'sample_sha256': record_sha256(r)}
        row['morpheme_ids'] = '+'.join(row['morpheme_ids'])
        row.update(status='pending', reviewer='', reviewed_at='', notes='')
        writer.writerow({key: row[key] for key in fields})
    return stream.getvalue()


def import_decisions(records, groups, previous, csv_text):
    """Import explicitly completed review cells, refusing changed source rows."""
    validate_review(records, groups, previous)
    expected_reader = csv.DictReader(io.StringIO(review_csv(records), newline=''))
    expected = {row['sample_id']: row for row in expected_reader}
    reader = csv.DictReader(io.StringIO(csv_text, newline=''))
    if reader.fieldnames != expected_reader.fieldnames:
        raise ValueError('Review CSV columns differ; use a copy of review_sheet.csv')
    result = review_template(records, groups)
    entries, seen = {}, set()
    previous_by_id = {entry['sample_id']: entry for entry in previous['samples']}
    for row in reader:
        sample_id = row.get('sample_id')
        if sample_id not in expected or sample_id in seen or None in row or any(value is None for value in row.values()):
            raise ValueError('Duplicate, missing, unknown or malformed review CSV row')
        seen.add(sample_id)
        if any(row[field] != expected[sample_id][field] for field in reader.fieldnames if field not in REVIEW_FIELDS):
            raise ValueError('Review CSV content changed; regenerate and re-review the candidate')
        entry = {'sample_id': sample_id, 'sample_sha256': row['sample_sha256'],
                 'status': row['status'], 'reviewer': row['reviewer'] or None,
                 'reviewed_at': row['reviewed_at'] or None, 'notes': row['notes']}
        old = previous_by_id[sample_id]
        if old['status'] != 'pending' and old != entry:
            raise ValueError('Import would overwrite a previous decision; retain it or explicitly revise the review record')
        entries[sample_id] = entry
    if seen != set(expected):
        raise ValueError('Review CSV must contain every sample exactly once')
    result['samples'] = [entries[r['sample']['sample_id']] for r in records]
    validate_review(records, groups, result)
    return result


def run(plan_path, output, *, check=False, require_reviewed=False):
    plan_path, output = plan_path.resolve(), output.resolve()
    # Generation only creates a new workspace directory. Checking an existing
    # release is read-only and must not silently rewrite human decisions.
    if not output.is_relative_to(ROOT.resolve()) or output == ROOT.resolve():
        raise ValueError('Output must be a separate directory within the repository')
    if not check and output.exists():
        raise ValueError('Output already exists; use --check or choose a new release directory')
    if not check and require_reviewed:
        raise ValueError('Cannot create a release with human approval; build a draft then review it')
    logging.getLogger('zeyrek.rulebasedanalyzer').setLevel(logging.ERROR)
    plan = json.loads(plan_path.read_bytes())
    tokenizer = load_nafie_tokenizer()
    records, groups, evidence = build(plan, TurkishMorphAnalyzer(), tokenizer)
    artifacts = {'dataset.jsonl': jsonl(records), 'groups.json': json_text(groups),
                 'analyses.jsonl': jsonl(evidence), 'summary.json': json_text(summary(records, groups)),
                 'review_sheet.csv': review_csv(records)}
    if check:
        for name, content in artifacts.items():
            if (output / name).read_bytes() != content.encode('utf-8'):
                raise ValueError(f'Saved artifact differs from deterministic build: {name}')
        review = json.loads((output / 'review.json').read_bytes())
        validate_review(records, groups, review, require_approved=require_reviewed)
        metadata = json.loads((output / 'metadata.json').read_bytes())
        expected = provenance(plan_path, output, records, tokenizer)
        if metadata != expected:
            raise ValueError('Source, environment, schema, or output provenance differs from metadata')
    else:
        review = review_template(records, groups)
        validate_review(records, groups, review)
        output.mkdir(parents=True, exist_ok=False)
        for name, content in {**artifacts, 'review.json': json_text(review)}.items():
            (output / name).write_text(content, encoding='utf-8', newline='\n')
        (output / 'metadata.json').write_text(json_text(provenance(plan_path, output, records, tokenizer)), encoding='utf-8', newline='\n')
    statuses = Counter(entry['status'] for entry in review['samples'])
    return {**summary(records, groups), 'human_review': dict(statuses), 'frozen': False,
            'release_gate': 'approved_reviews_only_protocol_still_required' if require_reviewed else 'not_requested'}


def provenance(plan_path, output, records, tokenizer):
    from importlib.metadata import version
    sources = [plan_path, Path(__file__), ROOT / 'scripts/build_dataset.py',
               ROOT / 'scripts/validate_dataset.py', ROOT / 'src/turkish_llm_morphology/models/nafie.py',
               ROOT / 'data/schema/dataset.schema.json', ROOT / 'data/schema/dataset.v2.schema.json',
               ROOT / 'src/turkish_llm_morphology/token_boundary.py',
               *sorted((ROOT / 'src/turkish_llm_morphology/morphology').glob('*.py'))]
    names = ('dataset.jsonl', 'groups.json', 'analyses.jsonl', 'summary.json', 'review_sheet.csv')
    return {'dataset_version': records[0]['dataset_version'], 'status': 'draft_not_frozen',
            'source_hash_policy': 'utf8_lf_v1: source CRLF is normalized to LF; output SHA-256 uses exact bytes',
            'source_sha256': {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for path in sources},
            'output_sha256': {name: sha256(output / name) for name in names},
            'tokenizer': {'model_id': MODEL_ID, 'revision': REVISION,
                          'measurement_policy': MEASUREMENT_POLICY, 'settings': TOKENIZATION_SETTINGS,
                          'backend_sha256': hashlib.sha256(tokenizer.backend_tokenizer.to_str().encode('utf-8')).hexdigest(),
                          'special_token_ids': sorted(tokenizer.all_special_ids)},
            'packages': {name: version(name) for name in ('zeyrek', 'nltk', 'transformers', 'tokenizers')},
            'review_manifest': 'review.json is mutable attestation; each decision binds the complete v2 record and group manifest.',
            'generated_sample_count': len(records), 'model_inference_performed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=PLAN)
    parser.add_argument('--output-dir', type=Path, default=OUTPUT)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--require-reviewed', action='store_true')
    parser.add_argument('--import-review-csv', type=Path, help='import only explicitly filled decision cells from a copied review sheet')
    args = parser.parse_args()
    if args.import_review_csv and (args.check or args.require_reviewed):
        parser.error('--import-review-csv is separate from --check/--require-reviewed')
    try:
        report = run(args.plan, args.output_dir, check=args.check or bool(args.import_review_csv), require_reviewed=args.require_reviewed)
        if args.import_review_csv:
            records = read_jsonl(args.output_dir / 'dataset.jsonl')
            groups = json.loads((args.output_dir / 'groups.json').read_bytes())
            previous = json.loads((args.output_dir / 'review.json').read_bytes())
            decisions = import_decisions(records, groups, previous, args.import_review_csv.read_text(encoding='utf-8-sig'))
            with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=args.output_dir, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(json_text(decisions))
            try:
                temporary.replace(args.output_dir / 'review.json')
            finally:
                temporary.unlink(missing_ok=True)
            report['human_review'] = dict(Counter(entry['status'] for entry in decisions['samples']))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, f'Controlled dataset failed: {exc}\n')
    print(json_text(report))


if __name__ == '__main__':
    main()
