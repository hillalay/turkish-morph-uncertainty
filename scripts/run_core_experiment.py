"""E6a: within-family core comparisons under protocol v0.7."""

if __package__:
    from . import analyze_controlled_pairs as core, experiment_v07 as engine
else:
    import analyze_controlled_pairs as core
    import experiment_v07 as engine


def load_design(config_path, directory):
    _, records, groups, report = engine.legacy.prepare(config_path)
    if not report['ready']:
        raise ValueError('; '.join(report['blockers']))
    return records, core.design_pairs(records, groups)


def prepare():
    return engine.prepare('core', load_design)


if __name__ == '__main__':
    raise SystemExit(engine.cli(prepare))
