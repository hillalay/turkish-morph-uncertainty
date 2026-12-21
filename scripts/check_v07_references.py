"""F0c/F1 standalone verification. Never enters either cohort measurement loop."""

from datetime import datetime, timezone
import json

if __package__:
    from . import experiment_v07 as engine, run_core_experiment as core, run_supplementary_experiment as extra
else:
    import experiment_v07 as engine
    import run_core_experiment as core
    import run_supplementary_experiment as extra


def check():
    prepared = [core.prepare(), extra.prepare()]
    output = engine.ROOT / 'experiments' / 'protocol_v0.7_reference_checks' / datetime.now(
        timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True, exist_ok=False)
    meta = dict(mode='historical_references_only', status='running', started_at_utc=engine.legacy.now(),
                reference_controls_passed=False, cohort_measurements=0,
                inputs=[dict(config=c, readiness=r) for c, _, r in prepared])
    print(output, flush=True)
    engine.legacy.baseline.save_metadata(output, meta)
    try:
        score = engine.runtime.start(prepared, meta)
        engine.runtime.references(output, score, meta)
        for cohort in prepared:
            engine.verify_unchanged(cohort)
        meta['status'] = 'ok'
    except (Exception, KeyboardInterrupt) as exc:
        meta.update(status='error', error=dict(type=type(exc).__name__, message=str(exc)))
        raise
    finally:
        meta['finished_at_utc'] = engine.legacy.now()
        controls = output / 'reference_controls.jsonl'
        if controls.exists():
            meta['output_sha256'] = {controls.name: engine.sha256(controls)}
        engine.legacy.baseline.save_metadata(output, meta)
    return meta


if __name__ == '__main__':
    print(json.dumps(check()['reference_comparisons'], indent=2))
