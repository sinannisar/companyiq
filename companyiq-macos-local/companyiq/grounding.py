"""Fail-closed reference and exact-evidence validation.

This validates reference membership and verbatim quotes, not logical entailment.
Semantic faithfulness still depends on the model; that limitation is documented.
"""

import re

from companyiq.models import Source

INSUFFICIENT = (
    "The available documents do not contain sufficient information to answer "
    "this question reliably. Try a more specific question or upload a relevant document."
)


def normalize(value: str) -> str:
    return " ".join(value.split()).casefold()


def validate_answer(payload: dict, retrieved: list[Source]) -> tuple[str, list[Source]]:
    if payload.get("supported") is not True:
        return INSUFFICIENT, []
    claims = payload.get("claims")
    if not isinstance(claims, list) or not 1 <= len(claims) <= 12:
        return INSUFFICIENT, []
    by_id = {source.id: source for source in retrieved}
    used = []
    lines = []
    for claim in claims:
        if not isinstance(claim, dict):
            return INSUFFICIENT, []
        text = claim.get("text")
        evidence = claim.get("evidence")
        if not isinstance(text, str) or not text.strip() or len(text) > 2500:
            return INSUFFICIENT, []
        # Model-supplied references/pages/links aren't allowed to masquerade as
        # server-produced citation metadata. Plain factual prose only.
        if re.search(r"\[|\]|\bhttps?://|<[^>]*>", text, flags=re.I):
            return INSUFFICIENT, []
        if not isinstance(evidence, list) or not evidence or len(evidence) > 6:
            return INSUFFICIENT, []
        claim_ids = []
        for item in evidence:
            if not isinstance(item, dict):
                return INSUFFICIENT, []
            source_id, quote = item.get("source_id"), item.get("quote")
            if not isinstance(source_id, str) or not isinstance(quote, str):
                return INSUFFICIENT, []
            source = by_id.get(source_id)
            normalized_quote = normalize(quote)
            if source is None or len(normalized_quote) < 12:
                return INSUFFICIENT, []
            if normalized_quote not in normalize(source.text):
                return INSUFFICIENT, []
            if source_id not in claim_ids:
                claim_ids.append(source_id)
            if source_id not in used:
                used.append(source_id)
        lines.append(f"{text.strip()} " + " ".join(f"[{source_id}]" for source_id in claim_ids))
    answer = "\n\n".join(lines)
    return answer, [by_id[source_id] for source_id in used]
