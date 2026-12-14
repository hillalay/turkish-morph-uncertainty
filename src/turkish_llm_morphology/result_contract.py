"""Identity and fixed measurement settings for Nafie model-result v3."""

import hashlib
import json

from turkish_llm_morphology.models.nafie import MODEL_ID, REVISION
from turkish_llm_morphology.token_boundary import MEASUREMENT_POLICY


RESULT_V3_SCHEMA_ID = "urn:turkish-llm-morphology:schema:model-result:v3"
# The reviewed config.json at REVISION declares this output vocabulary.
NAFIE_VOCAB_SIZE = 65536


def v3_config_id(identity: dict) -> str:
    payload = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"measurement-v1:sha256:{digest}"


def v3_result_config(tokenization_config: dict) -> dict:
    """Return the complete, hashable measurement identity stored on a v3 result."""
    identity = {
        "schema_id": RESULT_V3_SCHEMA_ID,
        "model_id": MODEL_ID,
        "model_revision": REVISION,
        "tokenization_config": dict(tokenization_config),
        "measurement_config": {
            "profile": "nafie_teacher_forced_uncertainty_v1",
            "measurement_policy": MEASUREMENT_POLICY,
            "causal_logit_shift": -1,
            "logits_dtype": "float16",
            "log_softmax_dtype": "float32",
            "entropy_mode": "full_vocabulary_predictive",
            "entropy_unit": "nats",
            "rank_tie_policy": "shared_rank_strictly_greater_raw_logits",
            "vocab_size": NAFIE_VOCAB_SIZE,
        },
    }
    return {**identity, "evaluation_config_id": v3_config_id(identity)}
