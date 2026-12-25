"""Verify the two frozen releases independently of the builders and model stack."""

import hashlib
import json
from collections import Counter
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "data/releases/protocol_v0.7"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False).encode("utf-8"))


def read(path):
    return json.loads(path.read_bytes())


class FrozenReleases(unittest.TestCase):
    def check_release(self, cohort, file_hash, count, comparisons):
        path = RELEASES / cohort / "manifest.json"
        self.assertFalse(path.is_symlink())
        self.assertEqual(sha(path.read_bytes()), file_hash)
        release = read(path)
        self.assertEqual(release["status"], "frozen")
        report = (ROOT / release["pre_freeze_report"]).read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha(report), release["pre_freeze_sha256_lf"])
        pre = json.loads(report)
        self.assertEqual(release["protocol"], pre["protocol"])
        protocol = release["protocol"]
        document = (ROOT / protocol["path"]).read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha(document), protocol["document_sha256"])
        candidate = pre["candidates"][cohort]
        folder = path.parent / "inputs"
        self.assertEqual(folder, ROOT / release["dataset_dir"])
        self.assertEqual(folder.resolve(), folder)
        self.assertEqual({p.name for p in folder.iterdir()}, set(candidate["input_sha256"]))
        hashes = {}
        for p in folder.iterdir():
            self.assertTrue(p.is_file() and not p.is_symlink(), p)
            hashes[p.name] = sha(p.read_bytes())
            self.assertEqual(hashes[p.name], candidate["input_sha256"][p.name], p)
        self.assertEqual(hashes, release["input_sha256"])
        self.assertEqual(canonical(hashes), release["manifest_sha256"])
        self.assertEqual(canonical(hashes), candidate["manifest_sha256"])
        for file, expected in release["historical_evidence_sha256"].items():
            self.assertEqual(sha((ROOT / file).read_bytes()), expected, file)

        rows = [json.loads(line) for line in (folder / "dataset.jsonl").read_bytes().splitlines()]
        reviews = read(folder / "review.json")
        decisions = reviews["samples"]
        self.assertEqual(len(rows), count)
        self.assertEqual(len(decisions), count)
        self.assertEqual({r["dataset_version"] for r in rows}, {release["dataset_version"]})
        self.assertEqual(reviews["dataset_version"], release["dataset_version"])
        records = {r["sample"]["sample_id"]: canonical(r) for r in rows}
        self.assertEqual(len(records), count)
        self.assertEqual({d["sample_id"]: d["sample_sha256"] for d in decisions}, records)
        self.assertEqual({d["status"] for d in decisions}, {"approved"})
        self.assertEqual(Counter(d["reviewer"] for d in decisions), release["approved_by_reviewer"])
        groups = read(folder / ("groups.json" if cohort == "core" else "matched_pairs.json"))
        self.assertEqual(canonical({"groups": groups}), reviews["groups_sha256"])
        if cohort == "core":
            links = [(c["lower_affix_sample_id"], c["higher_affix_sample_id"])
                     for group in groups for c in group["contrasts"]]
        else:
            self.assertEqual(read(folder / "sha256.json"),
                             {k: v for k, v in hashes.items() if k != "sha256.json"})
            links = [(g["lower_sample_id"], g["higher_sample_id"]) for g in groups]
        self.assertEqual(len(links), comparisons)
        self.assertEqual(len(set(links)), comparisons)
        self.assertEqual({sid for pair in links for sid in pair}, set(records))

    def test_core(self):
        self.check_release("core", "559a2fee1fa6bb068ed0213f8f65b46a4692045e4b1e8d06375ba78b0b6f6d95",
                           240, 180)

    def test_supplement(self):
        self.check_release("supplement", "5281af01e3751251ffec6eaecdff160abe9ed82bae92d5724b17b41b1d5d6496",
                           140, 70)
