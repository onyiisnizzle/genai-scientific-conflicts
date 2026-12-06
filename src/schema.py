"""Allowed conflict types and validation of model output."""
import json
import re

# Category names and definitions from the assignment brief (page 2).
CONFLICT_TYPES = {
    "contradictory_results": "The studies report opposing findings for the same question.",
    "methodological_disagreement": "Differences in methods, data, or experimental setups lead to different conclusions.",
    "replication_failure": "A later study cannot reproduce a result reported by an earlier study.",
    "definition_scope_mismatch": "The apparent conflict may come from different definitions, populations, or conditions.",
    "effect_size_disagreement": "Both studies find an effect in the same direction but estimate very different magnitudes.",
    "outdated_information": "A claim from an earlier paper is challenged by more recent evidence.",
}

REQUIRED_FIELDS = ("conflicting_claim", "conflict_type", "explanation")


def conflict_types_block() -> str:
    """The category list as it appears in the prompts."""
    return "\n".join(f"- {name}: {desc}" for name, desc in CONFLICT_TYPES.items())


def parse_json(raw: str):
    """Parse the model's reply. Tolerates ```json fences around the object."""
    text = raw.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    return json.loads(text)


def count_sentences(text: str) -> int:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return len([p for p in parts if p])


def validate(pred) -> tuple[list[str], list[str]]:
    """Return (errors, warnings). Errors make an output invalid; warnings are noted only."""
    errors, warnings = [], []
    if not isinstance(pred, dict):
        return ["output is not a JSON object"], warnings
    for field in REQUIRED_FIELDS:
        if not isinstance(pred.get(field), str) or not pred.get(field).strip():
            errors.append(f"missing or empty field: {field}")
    ctype = pred.get("conflict_type")
    if isinstance(ctype, str) and ctype not in CONFLICT_TYPES:
        errors.append(f"conflict_type not in allowed list: {ctype!r}")
    expl = pred.get("explanation")
    if isinstance(expl, str) and expl.strip():
        n = count_sentences(expl)
        if not 2 <= n <= 4:
            warnings.append(f"explanation has {n} sentences (expected 2-4)")
    return errors, warnings
