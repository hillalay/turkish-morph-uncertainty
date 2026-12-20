"""Rebuild the approved cross-lemma supplement offline, without loading model weights."""

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
from importlib.metadata import version
import json
import logging
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from turkish_llm_morphology.morphology.dataset import record_sha256

if __package__:
    from . import build_controlled_dataset as core
    from .validate_dataset import ROOT, validate_morphology_records
else:
    import build_controlled_dataset as core
    from validate_dataset import ROOT, validate_morphology_records


COHORT = 'controlled_length_matched_supplement_v1'
PLAN = ROOT / 'data/design' / f'{COHORT}.json'
DECISION = ROOT / 'data/review_batches' / COHORT / 'decision.json'
OUTPUT = ROOT / 'data/supplementary' / COHORT
SCHEMAS = ROOT / 'data/schema'
SCHEMA = SCHEMAS / 'dataset.length_matched.v1.schema.json'
CONTRAST = {'NOUN': 'possession_plural', 'VERB': 'negation_first'}
PAIR_POS = {f'{pos[0]}{i:02d}': pos for pos, count in [('NOUN', 18), ('VERB', 17)]
            for i in range(1, count + 1)}
ROLES = ('lower', 'higher')


@lru_cache(maxsize=1)
def validator():
    registry = Registry()
    for name in ('dataset.schema.json', 'dataset.v2.schema.json'):
        schema = json.loads((SCHEMAS / name).read_bytes())
        registry = registry.with_resource(schema['$id'], Resource.from_contents(schema))
    schema = json.loads(SCHEMA.read_bytes())
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=registry)


def plan_seeds(plan):
    if set(plan) != {'cohort_id', 'pairs'} or plan['cohort_id'] != COHORT:
        raise ValueError('Wrong supplementary cohort')
    pairs = plan['pairs']
    if [p['matched_pair_id'] for p in pairs] != list(PAIR_POS):
        raise ValueError('Expected each pair N01–N18 and V01–V17 exactly once in order')
    lemmas, targets, seeds, designs = set(), set(), [], {}
    for pair in pairs:
        pid, pos = pair['matched_pair_id'], pair['pos']
        if pos != PAIR_POS[pid] or len(pair['prefixes']) != 2 or len(set(pair['prefixes'])) != 2:
            raise ValueError(f'{pid}: wrong POS or missing distinct contexts')
        for role in ROLES:
            member = pair[role]
            lemma, target = member['lemma'], member['target']
            if lemma in lemmas or target in targets:
                raise ValueError(f'{pid}: reused lemma or target')
            lemmas.add(lemma)
            targets.add(target)
        for suffix, prefix in zip('ab', pair['prefixes']):
            cid = f'{pid}-{suffix}'
            for role, path_index in zip(ROLES, (1, 3)):
                member = pair[role]
                sid = f'lm-{cid.lower()}-{role}'
                tags = list(core.PATHS[pos][path_index])
                seeds.append(dict(sample_id=sid, prefix=prefix, target=member['target'],
                                  lemma=member['lemma'], pos=pos, morphemes=tags))
                designs[sid] = dict(
                    matched_pair_id=pid, comparison_id=cid, role=role,
                    lemma_family_id=f'lm-{pid.lower()}-{role}', context_template_id=f'lm-{cid.lower()}',
                    continuation_for_review=pair['continuation_for_review'], morpheme_ids=tags)
    return seeds, designs


def build(plan, analyzer, tokenizer):
    seeds, designs = plan_seeds(plan)
    samples, evidence = core.build_records(seeds, analyzer)
    validate_morphology_records(samples, analyzer, tokenizer)
    members = {p['matched_pair_id']: p for p in plan['pairs']}
    records = []
    for sample, proof in zip(samples, evidence):
        sid = sample['sample_id']
        design = designs[sid]
        role = design['role']
        reviewed = members[design['matched_pair_id']][role]
        selected = proof['analyses'][sample['selected_analysis_index']]
        segments = [m['surface'] for m in selected['morphemes']]
        if (segments != reviewed['segments'] or ''.join(segments) != sample['target']
                or sample['affix_count'] != (2 if role == 'lower' else 3)):
            raise ValueError(f'{sid}: selected analysis differs from the reviewed form')
        tokens = core.tokenize_record(tokenizer, sample)
        if tokens['token_count'] != 2 or tokens['target_token_ids'] != reviewed['target_token_ids']:
            raise ValueError(f'{sid}: tokenization differs from the reviewed form')
        # Offset relative to the linguistic target, excluding its measured leading space.
        split = tokens['alignment']['target_token_char_spans'][0][1] - len(sample['prefix'])
        design.update(word_char_length=len(sample['target']), stem_char_length=len(selected['stem']),
                      internal_token_boundary=split)
        record = dict(schema_id=validator().schema['$id'], dataset_version=COHORT, cohort_id=COHORT,
                      sample=sample, design=design, tokenization=tokens)
        validator().validate(record)
        records.append(record)
    return records, evidence


def comparison_manifest(records):
    """Keep both family identities. Two contexts share one matched-pair ID."""
    if len(records) != 4 * len(PAIR_POS):
        raise ValueError('Incomplete supplementary cohort')
    comparisons, seen_samples, family_lemmas = [], set(), {}
    for lower, higher in zip(records[::2], records[1::2]):
        a, b = lower['design'], higher['design']
        x, y = lower['sample'], higher['sample']
        left, right = lower['tokenization'], higher['tokenization']
        cid = a['comparison_id']
        for record in (lower, higher):
            sample, design = record['sample'], record['design']
            family, lemma = design['lemma_family_id'], sample['lemma']
            if sample['sample_id'] in seen_samples or family_lemmas.setdefault(family, lemma) != lemma:
                raise ValueError(f'{cid}: repeated sample or inconsistent lemma family')
            seen_samples.add(sample['sample_id'])
        if (any(a[k] != b[k] for k in ('matched_pair_id', 'comparison_id', 'context_template_id',
                                        'continuation_for_review'))
                or (a['role'], b['role']) != ROLES or a['lemma_family_id'] == b['lemma_family_id']
                or x['lemma'] == y['lemma'] or x['pos'] != y['pos'] or x['prefix'] != y['prefix']
                or left['prefix_token_ids'] != right['prefix_token_ids']):
            raise ValueError(f'{cid}: invalid cross-lemma membership or prefix')
        lengths = a['word_char_length'], b['word_char_length']
        counts = left['token_count'], right['token_count']
        transition = [x['affix_count'], y['affix_count']]
        if lengths[0] != lengths[1] or counts != (2, 2) or transition != [2, 3]:
            raise ValueError(f'{cid}: invalid length, token count or affix transition')
        comparisons.append(dict(
            cohort_id=COHORT, matched_pair_id=a['matched_pair_id'], comparison_id=cid,
            lower_sample_id=x['sample_id'], higher_sample_id=y['sample_id'],
            lower_lemma_family_id=a['lemma_family_id'], higher_lemma_family_id=b['lemma_family_id'],
            context_template_id=a['context_template_id'], pos=x['pos'], contrast_type=CONTRAST[x['pos']],
            affix_transition=transition, word_char_length=lengths[0], token_count=counts[0],
            character_length_match=lengths[0] == lengths[1], token_count_match=counts[0] == counts[1],
            lower_internal_boundary=a['internal_token_boundary'], higher_internal_boundary=b['internal_token_boundary'],
            internal_token_boundary_match=a['internal_token_boundary'] == b['internal_token_boundary']))
    expected_ids = [f'{pid}-{suffix}' for pid in PAIR_POS for suffix in 'ab']
    if ([row['comparison_id'] for row in comparisons] != expected_ids
            or len(family_lemmas) != 70 or len(set(family_lemmas.values())) != 70):
        raise ValueError('Incomplete comparisons or non-disjoint lemma pairs')
    return comparisons


def reviewed_hashes(plan, records, evidence, comparisons):
    return {name: record_sha256({name: items}) for name, items in (
        ('plan', plan), ('records', records), ('analyses', evidence), ('comparisons', comparisons))}


def apply_decision(plan, records, evidence, comparisons, decision):
    """Replay one explicit batch decision only on its exact reviewed inputs."""
    if (decision['cohort_id'] != COHORT or decision['matched_pair_ids'] != list(PAIR_POS)
            or decision['reviewed_sha256'] != reviewed_hashes(plan, records, evidence, comparisons)):
        raise ValueError('Reviewed inputs changed. Stop for human review.')
    if decision['status'] != 'approved' or not decision['notes'].strip():
        raise ValueError('Missing explicit approval or notes')
    manifest = [dict(row, human_review_status=decision['status']) for row in comparisons]
    review = core.review_template(records, manifest)
    for entry in review['samples']:
        entry.update({key: decision[key] for key in core.REVIEW_FIELDS})
    core.validate_review(records, manifest, review, require_approved=True)
    return manifest, review


def summary(records, evidence, comparisons, review):
    matched = [row for row in comparisons if row['internal_token_boundary_match']]
    pair_ids = sorted({row['matched_pair_id'] for row in matched})
    return dict(
        cohort_id=COHORT, status='draft_not_frozen', frequency_controlled=False,
        sample_count=len(records), lemma_family_count=len({r['design']['lemma_family_id'] for r in records}),
        matched_pair_count=len({r['matched_pair_id'] for r in comparisons}),
        pairs_by_pos={pos: len({r['matched_pair_id'] for r in comparisons if r['pos'] == pos})
                      for pos in CONTRAST},
        comparison_count=len(comparisons), affix_counts=Counter(r['sample']['affix_count'] for r in records),
        word_char_lengths=Counter(r['design']['word_char_length'] for r in records),
        target_token_counts=Counter(r['tokenization']['token_count'] for r in records),
        character_length_matches=sum(r['character_length_match'] for r in comparisons),
        token_count_matches=sum(r['token_count_match'] for r in comparisons),
        internal_boundary_matching_pairs=pair_ids, internal_boundary_matching_comparisons=len(matched),
        analyses_per_sample=Counter(len(e['analyses']) for e in evidence),
        review_counts=Counter(e['status'] for e in review['samples']),
        reviewers=Counter(e['reviewer'] for e in review['samples']),
        proposed_resampling_unit='complete matched lemma pair across both contexts',
        model_inference_performed=False)


def review_packet(records, evidence, comparisons, review):
    lines = ['# Uzunluğu eşleştirilmiş ek veri kümesi', '', COHORT, '',
             f"İnceleyen **{review['samples'][0]['reviewer']}** · {len(records)} onaylı kayıt · dondurulmadı", '',
             'Kalın sözcük hedeftir. Sonrasındaki metin yalnız inceleme içindir.',
             'Sınır, ilk tokenın hedef içinde bittiği karakter sayısıdır. Baştaki boşluk sayılmaz.',
             'Her çiftin iki bağlamı aynı inceleme birimidir. ∅ yüzeyde görünmeyen biçimi gösterir.']
    for index, row in enumerate(records):
        comparison = comparisons[index // 2]
        sample, design = row['sample'], row['design']
        if index % 4 == 0:
            lines += ['', f"## {design['matched_pair_id']} · {sample['pos']} · {comparison['contrast_type']}", '',
                      '| Kimlik | İnceleme cümlesi | Ek | Karakter | Token ID | Sınır |',
                      '| --- | --- | ---: | ---: | --- | ---: |']
        continuation = design['continuation_for_review']
        sentence = sample['prefix'] + '**' + sample['target'] + '**' + (
            '' if continuation == '.' else ' ') + continuation
        lines.append(f"| {sample['sample_id']} | {sentence} | {sample['affix_count']} | "
                     f"{design['word_char_length']} | {row['tokenization']['target_token_ids']} | "
                     f"{design['internal_token_boundary']} |")
        if index % 4 == 3:
            lines.append('')
            for member, source in zip(records[index-1:index+1], evidence[index-1:index+1]):
                s = member['sample']
                for i, analysis in enumerate(source['analyses']):
                    label = 'Seçili' if i == s['selected_analysis_index'] else 'Alternatif'
                    path = ' + '.join(f"{m['id']}({m['surface'] or '∅'})" for m in analysis['morphemes'])
                    lines.append(f"- **{s['target']}** · {label} · {analysis['dictionary_id']} · {path}")
    return '\n'.join(lines) + '\n'


def metadata(tokenizer):
    package = ROOT / 'src/turkish_llm_morphology'
    sources = [PLAN, DECISION, SCHEMA, SCHEMAS / 'dataset.schema.json', SCHEMAS / 'dataset.v2.schema.json',
               Path(__file__).resolve(), ROOT / 'scripts/build_controlled_dataset.py',
               ROOT / 'scripts/build_dataset.py', ROOT / 'scripts/validate_dataset.py',
               package / 'models/nafie.py', package / 'token_boundary.py',
               *sorted((package / 'morphology').glob('*.py'))]
    return dict(cohort_id=COHORT, status='draft_not_frozen', model_inference_performed=False,
                source_sha256_lf={p.relative_to(ROOT).as_posix(): hashlib.sha256(
                    p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in sources},
                packages={k: version(k) for k in ('zeyrek', 'nltk', 'transformers', 'tokenizers')},
                tokenizer=dict(model_id=core.MODEL_ID, revision=core.REVISION, settings=core.TOKENIZATION_SETTINGS,
                               measurement_policy=core.MEASUREMENT_POLICY,
                               backend_sha256=hashlib.sha256(tokenizer.backend_tokenizer.to_str().encode()).hexdigest()))


def artifacts(plan, decision, analyzer, tokenizer):
    records, evidence = build(plan, analyzer, tokenizer)
    comparisons = comparison_manifest(records)
    manifest, review = apply_decision(plan, records, evidence, comparisons, decision)
    files = {'dataset.jsonl': core.jsonl(records), 'analyses.jsonl': core.jsonl(evidence),
             'matched_pairs.json': core.json_text(manifest), 'review.json': core.json_text(review),
             'summary.json': core.json_text(summary(records, evidence, manifest, review)),
             'review_packet.md': review_packet(records, evidence, manifest, review),
             'metadata.json': core.json_text(metadata(tokenizer))}
    files['sha256.json'] = core.json_text({k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()})
    return files


def run(output, *, check):
    output = output.resolve()
    if not output.is_relative_to(ROOT) or output == ROOT or (not check and output.exists()):
        raise ValueError('Use a new repository directory or --check for an existing release')
    logging.getLogger('zeyrek.rulebasedanalyzer').setLevel(logging.ERROR)
    files = artifacts(json.loads(PLAN.read_bytes()), json.loads(DECISION.read_bytes()),
                      core.TurkishMorphAnalyzer(), core.load_nafie_tokenizer())
    if check:
        if {p.name for p in output.iterdir()} != set(files):
            raise ValueError('Supplementary release files differ')
        for name, content in files.items():
            if (output / name).read_bytes() != content.encode():
                raise ValueError(f'Rebuilt supplementary artifact differs: {name}')
    else:
        output.mkdir(parents=True, exist_ok=False)
        for name, content in files.items():
            (output / name).write_text(content, encoding='utf-8', newline='\n')
    print(files['summary.json'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=OUTPUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    run(args.output_dir, check=args.check)
