"""E6b: matched cross-lemma pairs, with both contexts and all eight inputs."""

from contextlib import redirect_stdout
from io import StringIO

if __package__:
    from . import analyze_supplementary_pairs as supplement, experiment_v07 as engine
else:
    import analyze_supplementary_pairs as supplement
    import experiment_v07 as engine


def load_design(config_path, directory):
    # Check rebuilds in memory and compares all bytes; keep CLI stdout machine-readable.
    with redirect_stdout(StringIO()):
        supplement.supplement.run(directory, check=True)
    supplement.input_hashes(directory)
    records, pairs = supplement.load_inputs(directory)
    return records, supplement.design_pairs(records, pairs)


def prepare():
    return engine.prepare('supplement', load_design)


if __name__ == '__main__':
    raise SystemExit(engine.cli(prepare))
