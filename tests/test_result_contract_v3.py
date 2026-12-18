import copy
import importlib.util
import json
import math
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from jsonschema import Draft202012Validator

from scripts import run_morphology_baseline as baseline
from scripts.validate_dataset import ContractValidationError, SCHEMA_DIR, validate_result_records
from tests.test_token_nll import CharacterTokenizer, make_model, tokenization_config
from turkish_llm_morphology.result_contract import (
    NAFIE_VOCAB_SIZE, RESULT_V3_SCHEMA_ID, v3_config_id, v3_result_config,
)
from turkish_llm_morphology.token_nll import evaluate_sample


@unittest.skipUnless(importlib.util.find_spec("torch"), "optional PyTorch environment is not installed")
class ResultContractV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch

        cls.torch = torch
        cls.sample = baseline.preflight()[0]
        cls.config = tokenization_config()
        cls.legacy = evaluate_sample(make_model(), CharacterTokenizer(), cls.sample, cls.config)
        cls.extended_v2 = evaluate_sample(
            make_model(), CharacterTokenizer(), cls.sample, cls.config, include_uncertainty=True,
        )
        cls.success = evaluate_sample(
            make_model(NAFIE_VOCAB_SIZE, torch.float16), CharacterTokenizer(), cls.sample, cls.config,
            result_schema_id=RESULT_V3_SCHEMA_ID,
        )

    def validate(self, record):
        validate_result_records([record], [self.sample])

    def evaluate_v3(self, model, sample=None):
        return evaluate_sample(
            model, CharacterTokenizer(), sample or self.sample, self.config,
            result_schema_id=RESULT_V3_SCHEMA_ID,
        )

    def test_schema_is_valid_and_legacy_records_still_validate(self):
        schema = json.loads((SCHEMA_DIR / "model_result.v3.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validate_result_records([self.legacy, self.success], [self.sample])
        validate_result_records([self.extended_v2, self.success], [self.sample])
        self.assertEqual(self.legacy["evaluation_config_id"], self.extended_v2["evaluation_config_id"])
        with self.assertRaisesRegex(ContractValidationError, "duplicate result key"):
            validate_result_records([self.legacy, self.extended_v2], [self.sample])

    def test_archived_experiment_001_roundtrip_and_hashes(self):
        path = baseline.OUTPUT
        metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
        rows = baseline.read_jsonl(path / "results.jsonl")
        self.assertEqual(len(rows), 40)
        checks = baseline.validate_outputs(rows, baseline.preflight(), path, metadata["input_sha256"])
        self.assertEqual(checks, metadata["validation"])
        for name, digest in metadata["output_sha256"].items():
            self.assertEqual(baseline.sha256(path / name), digest)

    def test_success_requires_nll_uncertainty_alignment_and_config(self):
        for field in ("token_count", "token_logprobs", "word_nll", "token_normalized_nll",
                      "uncertainty", "alignment", "measurement_config", "evaluation_config_id"):
            with self.subTest(field=field):
                record = copy.deepcopy(self.success)
                del record[field]
                with self.assertRaisesRegex(ContractValidationError, "required property"):
                    self.validate(record)
        for field in self.success["uncertainty"]:
            with self.subTest(uncertainty_field=field):
                record = copy.deepcopy(self.success)
                del record["uncertainty"][field]
                with self.assertRaisesRegex(ContractValidationError, "required property"):
                    self.validate(record)

    def test_alignment_error_keeps_identity_but_has_null_metrics(self):
        model = make_model()
        with patch("turkish_llm_morphology.token_nll.tokenize_aligned_target", return_value={
            "status": "alignment_error", "alignment": None,
            "error": {"code": "TARGET_ALIGNMENT_FAILED", "message": "Fixture alignment failure"},
        }):
            record = self.evaluate_v3(model)
        self.validate(record)
        self.assertEqual(model.seen, [])
        self.assertEqual(record["evaluation_config_id"], self.success["evaluation_config_id"])
        for field in ("token_count", "token_logprobs", "word_nll", "token_normalized_nll", "uncertainty", "alignment"):
            with self.subTest(field=field):
                self.assertIsNone(record[field])
                with self.assertRaises(ContractValidationError):
                    self.validate({**record, field: self.success[field]})
        for replacement in ({"error": None}, {"status": "computation_error"},
                            {"evaluation_config_id": "measurement-v1:sha256:" + "0" * 64}):
            with self.subTest(replacement=replacement), self.assertRaises(ContractValidationError):
                self.validate({**record, **replacement})

    def test_entropy_rank_and_vocabulary_are_validated(self):
        n = self.success["token_count"]
        for field, value in (
            ("vocab_size", NAFIE_VOCAB_SIZE + 1),
            ("token_predictive_entropies", [math.nan] * n),
            ("token_predictive_entropies", [math.log(NAFIE_VOCAB_SIZE) + 1e-3] * n),
            ("mean_token_predictive_entropy", 0),
            ("token_target_ranks", [NAFIE_VOCAB_SIZE + 1] * n),
            ("token_target_ranks", [1] * (n + 1)),
            ("token_target_ranks", [1.5] * n),
            ("mean_token_target_rank", math.inf),
        ):
            with self.subTest(field=field, value=value):
                record = copy.deepcopy(self.success)
                record["uncertainty"][field] = value
                with self.assertRaises(ContractValidationError):
                    self.validate(record)

    def test_config_id_is_order_independent_and_binds_measurement_inputs(self):
        expected = v3_result_config(self.config)
        reorder = dict(reversed(list(self.config.items())))
        self.assertEqual(v3_result_config(reorder), expected)
        for field, value in (("tokenizers_version", "different"), ("transformers_version", "different")):
            revised = {**self.config, field: value}
            self.assertNotEqual(v3_result_config(revised)["evaluation_config_id"], expected["evaluation_config_id"])
            with self.assertRaisesRegex(ContractValidationError, "evaluation_config_id"):
                self.validate({**self.success, "tokenization_config": revised})
            self.validate({**self.success, **v3_result_config(revised)})
        for changes in (
            {"model_revision": "different"},
            {"measurement_config": {**expected["measurement_config"], "vocab_size": 42}},
            {"measurement_config": {**expected["measurement_config"], "rank_tie_policy": "ordinal"}},
            {"measurement_config": {**expected["measurement_config"], "log_softmax_dtype": "float16"}},
            {"tokenization_config": {**self.config, "tokenizer_revision": "different"}},
        ):
            with self.subTest(changes=changes):
                identity = {key: value for key, value in (expected | changes).items() if key != "evaluation_config_id"}
                self.assertNotEqual(v3_config_id(identity), expected["evaluation_config_id"])
                with self.assertRaises(ContractValidationError):
                    self.validate({**self.success, **identity, "evaluation_config_id": v3_config_id(identity)})

    def test_evaluator_rejects_config_and_logits_that_disagree_with_profile(self):
        wrong_config = make_model()
        with self.assertRaisesRegex(ValueError, "does not match pinned size"):
            self.evaluate_v3(wrong_config)
        self.assertEqual(wrong_config.seen, [])

        model = make_model(NAFIE_VOCAB_SIZE, self.torch.float16)
        for width, dtype, error in (
            (512, self.torch.float16, "Unexpected logits shape"),
            (NAFIE_VOCAB_SIZE, self.torch.float32, "requires FP16 forward logits"),
        ):
            with self.subTest(width=width, dtype=dtype):
                logits = self.torch.zeros((1, len(self.sample["prefix"] + self.sample["target"]), width), dtype=dtype)
                with patch.object(model, "forward", return_value=SimpleNamespace(logits=logits)):
                    with self.assertRaisesRegex(RuntimeError, error):
                        self.evaluate_v3(model)
