"""Teacher-forced target NLL and optional predictive entropy and rank."""

import math

from turkish_llm_morphology.models.nafie import MODEL_ID, REVISION, validate_logits
from turkish_llm_morphology.result_contract import RESULT_V3_SCHEMA_ID, v3_result_config
from turkish_llm_morphology.token_boundary import (
    MEASUREMENT_POLICY, RESULT_SCHEMA_ID, evaluation_config_id, tokenize_aligned_target,
)


def compute_token_nll(logits, input_ids, target_token_indices: list[int], vocab_size: int,
                      *, include_uncertainty: bool = False) -> dict:
    import torch

    if input_ids.ndim != 2 or input_ids.shape[0] != 1 or input_ids.shape[1] < 2:
        raise ValueError("One sequence with at least one context and one target token is required")
    if input_ids.dtype != torch.long:
        raise ValueError("input_ids must have dtype torch.long")
    if logits.ndim != 3 or not torch.is_floating_point(logits):
        raise ValueError("logits must be a floating-point [1, sequence_length, vocab_size] tensor")
    validate_logits(logits, tuple(input_ids.shape), vocab_size)
    if logits.device != input_ids.device:
        raise ValueError("logits and input_ids must be on the same device")
    if vocab_size < 1 or input_ids.min().item() < 0 or input_ids.max().item() >= vocab_size:
        raise ValueError("input_ids are outside the model vocabulary")
    if (not target_token_indices
            or any(type(index) is not int for index in target_token_indices)
            or target_token_indices[0] < 1
            or target_token_indices != list(range(target_token_indices[0], input_ids.shape[1]))):
        raise ValueError("Target indices must be a contiguous suffix with a preceding context token")

    start = target_token_indices[0]
    with torch.inference_mode():
        shifted_logits = logits[0, start - 1:-1, :]
        fp32_logits = shifted_logits.float()
        if not torch.isfinite(fp32_logits).all().item():
            raise RuntimeError("Target logits cannot be represented as finite FP32 values")
        target_ids = input_ids[0, start:].unsqueeze(-1)
        vocab_logprobs = torch.log_softmax(fp32_logits, dim=-1)
        logprobs = vocab_logprobs.gather(-1, target_ids).squeeze(-1).tolist()
        if any(not math.isfinite(value) or value > 0 for value in logprobs):
            raise RuntimeError("Target token log probabilities must be finite and <= 0")

        if include_uncertainty:
            probabilities = vocab_logprobs.exp()
            # Zero-probability alternatives contribute zero, including log p = -inf.
            vocab_logprobs.masked_fill_(vocab_logprobs.isneginf(), 0.0)
            entropies = (-probabilities.mul_(vocab_logprobs).sum(dim=-1)).tolist()
            target_logits = shifted_logits.gather(-1, target_ids)
            ranks = ((shifted_logits > target_logits).sum(dim=-1) + 1).tolist()

    word_nll = -sum(logprobs)
    result = {
        "token_count": len(logprobs), "token_logprobs": logprobs,
        "word_nll": word_nll, "token_normalized_nll": word_nll / len(logprobs),
    }
    if include_uncertainty:
        result["uncertainty"] = {
            "vocab_size": vocab_size,
            "token_predictive_entropies": entropies,
            "token_target_ranks": ranks,
            "mean_token_predictive_entropy": sum(entropies) / len(entropies),
            "mean_token_target_rank": sum(ranks) / len(ranks),
        }
    return result


def evaluate_sample(model, tokenizer, sample: dict, tokenization_config: dict,
                    *, include_uncertainty: bool = False, result_schema_id: str = RESULT_SCHEMA_ID) -> dict:
    """Evaluate one sample; only alignment failures are returned as model results."""
    if result_schema_id == RESULT_V3_SCHEMA_ID:
        identity = v3_result_config(tokenization_config)
        include_uncertainty = True
    elif result_schema_id == RESULT_SCHEMA_ID:
        identity = {
            "schema_id": RESULT_SCHEMA_ID, "model_id": MODEL_ID, "model_revision": REVISION,
            "measurement_policy": MEASUREMENT_POLICY, "tokenization_config": tokenization_config,
            "evaluation_config_id": evaluation_config_id(MEASUREMENT_POLICY, tokenization_config),
        }
    else:
        raise ValueError(f"Unsupported result schema: {result_schema_id!r}")

    aligned = tokenize_aligned_target(tokenizer, sample["prefix"], sample["target"])
    full_ids = aligned.pop("input_ids", None)
    record = {
        **identity, "sample_id": sample["sample_id"],
        "token_count": None, "token_logprobs": None,
        "word_nll": None, "token_normalized_nll": None,
        **aligned,
    }
    if record["status"] == "alignment_error":
        if include_uncertainty:
            record["uncertainty"] = None
        return record

    import torch

    vocab_size = model.config.vocab_size
    if result_schema_id == RESULT_V3_SCHEMA_ID:
        expected_vocab_size = identity["measurement_config"]["vocab_size"]
        if type(vocab_size) is not int or vocab_size != expected_vocab_size:
            raise ValueError(f"Model config vocab_size {vocab_size!r} does not match pinned size {expected_vocab_size}")

    if len(full_ids) > model.config.max_position_embeddings:
        raise ValueError("Input exceeds the model context window; truncation is disabled")
    input_ids = torch.tensor([full_ids], dtype=torch.long, device=model.device)
    model.eval()
    # Upstream ignores attention_mask; this single sequence has no padding.
    with torch.inference_mode():
        outputs = model(input_ids=input_ids, attention_mask=torch.ones_like(input_ids),
                        return_dict=True, output_hidden_states=False)
        if result_schema_id == RESULT_V3_SCHEMA_ID and outputs.logits.dtype != torch.float16:
            raise RuntimeError("v3 requires FP16 forward logits")
        record.update(compute_token_nll(
            outputs.logits, input_ids, record["alignment"]["target_token_indices"],
            vocab_size, include_uncertainty=include_uncertainty,
        ))
    return record
