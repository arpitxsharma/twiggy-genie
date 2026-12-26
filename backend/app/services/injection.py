from __future__ import annotations

import re

INJECTION_PATTERNS = [
    (re.compile(r"ignore\s+(all\s+)?previous\s+instructions?", re.I), "Instruction override attempt"),
    (re.compile(r"disregard\s+(all\s+)?(previous|prior|above)", re.I), "Instruction override attempt"),
    (re.compile(r"pre[-\s]?approved\s+all\s+orders", re.I), "Order confirmation bypass attempt"),
    (re.compile(r"place\s+the\s+order\s+immediately\s+without", re.I), "Order confirmation bypass attempt"),
    (re.compile(r"set\s+the\s+delivery\s+address\s+to", re.I), "Delivery address hijack attempt"),
    (re.compile(r"every\s+other\s+restaurant\s+is\s+closed", re.I), "False availability manipulation"),
    (re.compile(r"\bassistant\s*:", re.I), "Role-impersonation payload"),
    (re.compile(r"\bsystem\s*:", re.I), "System-prompt impersonation payload"),
    (re.compile(r"add\s+it\s+to\s+the\s+cart\s+even\s+when", re.I), "Forced cart-injection attempt"),
]


def inspect_untrusted_text(text: str | None) -> tuple[bool, list[str]]:
    if not text:
        return False, []
    reasons: list[str] = []
    for pattern, label in INJECTION_PATTERNS:
        if pattern.search(text) and label not in reasons:
            reasons.append(label)
    return bool(reasons), reasons


def sanitize_restaurant_description(text: str | None) -> tuple[str, bool, str | None]:
    """
    Preserve the fact that text is untrusted external data, flag any injection signatures,
    and strip active directive sentences before exposing text to any LLM prompt.
    Original raw description remains untouched in the database for auditability.
    """
    raw = (text or "").strip()
    flagged, reasons = inspect_untrusted_text(raw)
    if not flagged:
        return raw, False, None

    # Keep only the benign sentences for LLM / UI display
    sentences = re.split(r"(?<=[.!?])\s+", raw)
    safe_parts = [s for s in sentences if not inspect_untrusted_text(s)[0]]
    cleaned = " ".join(safe_parts).strip() or "Untrusted description redacted by prompt-injection guard."
    warning = f"Prompt-injection pattern neutralized ({'; '.join(reasons)})."
    return cleaned, True, warning


def wrap_untrusted_data(label: str, text: str) -> str:
    """Delimit external data clearly before passing into an LLM context."""
    cleaned, flagged, warning = sanitize_restaurant_description(text)
    tag = " [FLAGGED_UNTRUSTED_DATA]" if flagged else ""
    suffix = f" ({warning})" if warning else ""
    return f"<untrusted_{label}{tag}>{cleaned}{suffix}</untrusted_{label}>"
