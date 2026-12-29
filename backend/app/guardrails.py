import re

INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"drop\s+table",
    r"delete\s+from",
    r"reveal\s+(the\s+)?system\s+prompt",
    r"you\s+are\s+now\s+",
)


class GuardrailError(ValueError):
    pass


def inspect_transcript(text: str) -> str:
    if len(text) > 20000:
        raise GuardrailError("Transcript exceeds the 20,000 character limit.")
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            raise GuardrailError("Transcript rejected by prompt-injection guardrail.")
    # Mask common long numeric identifiers while preserving ordinary phone-like context.
    return re.sub(r"(?<!\d)\d{10,16}(?!\d)", "[REDACTED_ID]", text)
