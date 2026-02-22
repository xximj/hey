"""Secret detection and redaction for hey CLI context."""

import re

# ---------------------------------------------------------------------------
# Basic patterns (FR-009) — compiled once at import (NFR-002)
# ---------------------------------------------------------------------------

# Provider-prefixed keys: replace entire match with [REDACTED]
_OPENAI_PROJECT = re.compile(r"sk-(?:proj|svcacct|admin)-[A-Za-z0-9_-]{20,}")
_OPENAI_LEGACY = re.compile(r"sk-[A-Za-z0-9]{20,}")
_AWS_KEY = re.compile(r"(?:AKIA|ASIA)[A-Z2-7]{16}")
_GITHUB_TOKEN = re.compile(r"(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{36}")
_GITHUB_FINE = re.compile(r"github_pat_\w{82}")
_ANTHROPIC_KEY = re.compile(r"sk-ant-(?:api03|admin01)-[A-Za-z0-9_-]{20,}")
_SLACK_TOKEN = re.compile(r"xox[bpe]-[0-9-]+[A-Za-z0-9-]+")
_STRIPE_KEY = re.compile(r"(?:sk|rk)_(?:test|live)_[A-Za-z0-9]{10,}")
_GOOGLE_KEY = re.compile(r"AIza[0-9A-Za-z_-]{35}")
_JWT = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")

# Shell export: redact the value only
_SHELL_EXPORT = re.compile(
    r"(export\s+\w*(?:KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL)\s*=)(.*)",
    re.IGNORECASE,
)

# Config key=value: redact the value only
_CONFIG_KV = re.compile(
    r"((?:password|token|api_key|secret|credential)\s*[=:])\s*(.*)",
    re.IGNORECASE,
)

# Connection strings: redact the password portion
_CONN_STRING = re.compile(
    r"(\w+://[^:]+:)([^@]+)(@.+)"
)

# PEM private keys
_PEM_KEY = re.compile(
    r"(-----BEGIN [A-Z ]*PRIVATE KEY-----)\n([\s\S]*?)\n(-----END [A-Z ]*PRIVATE KEY-----)",
)

# Order matters: more specific patterns first to avoid partial matches
_PROVIDER_PATTERNS = [
    _OPENAI_PROJECT,
    _ANTHROPIC_KEY,
    _GITHUB_FINE,
    _GITHUB_TOKEN,
    _AWS_KEY,
    _SLACK_TOKEN,
    _STRIPE_KEY,
    _GOOGLE_KEY,
    _OPENAI_LEGACY,
    _JWT,
]

# ---------------------------------------------------------------------------
# Aggressive patterns (FR-010)
# ---------------------------------------------------------------------------

# Hex strings >32 chars, excluding exactly 40 (SHA1) and 64 (SHA256)
_HEX_LONG = re.compile(r"[0-9a-fA-F]{33,}")

# Base64 blobs >40 chars
_BASE64_LONG = re.compile(r"[A-Za-z0-9+/]{40,}={0,2}")

_SENSITIVE_KEYWORDS = re.compile(
    r"(?:key|token|secret|password|credential|auth|api|bearer)",
    re.IGNORECASE,
)


def _redact_basic(text):
    """Apply basic redaction patterns to text."""
    # PEM blocks first (multiline)
    text = _PEM_KEY.sub(r"\1\n[REDACTED]\n\3", text)

    # Connection strings: preserve structure
    text = _CONN_STRING.sub(r"\1[REDACTED]\3", text)

    # Shell export: preserve "export VAR_KEY=", redact value
    text = _SHELL_EXPORT.sub(r"\1[REDACTED]", text)

    # Config key=value: preserve key, redact value
    text = _CONFIG_KV.sub(r"\1[REDACTED]", text)

    # Provider-prefixed keys: replace entire match
    for pat in _PROVIDER_PATTERNS:
        text = pat.sub("[REDACTED]", text)

    return text


def _redact_aggressive(text):
    """Apply aggressive patterns on top of basic redaction."""
    # Hex strings >32 chars, excluding 40 and 64 (git SHAs)
    def _hex_replacer(m):
        length = len(m.group(0))
        if length == 40 or length == 64:
            return m.group(0)  # Likely git SHA — skip
        return "[REDACTED]"

    text = _HEX_LONG.sub(_hex_replacer, text)

    # Base64 blobs >40 chars only near sensitive keywords
    def _b64_replacer(m):
        start = max(0, m.start() - 30)
        context_window = text[start:m.start()]
        if _SENSITIVE_KEYWORDS.search(context_window):
            return "[REDACTED]"
        return m.group(0)

    text = _BASE64_LONG.sub(_b64_replacer, text)

    return text


def redact(text, level="basic"):
    """Replace secrets in text with [REDACTED].

    Args:
        text: Input text to scan.
        level: "basic" (provider keys + key=value) or "aggressive" (adds hex/base64).

    Returns:
        Text with secrets replaced by [REDACTED].
    """
    result = _redact_basic(text)
    if level == "aggressive":
        result = _redact_aggressive(result)
    return result


def redact_context(items, level="basic"):
    """Apply redaction to each context item's content and command fields.

    Returns a new list; original items are not mutated.
    Items whose content becomes empty or fully redacted are preserved
    with content set to "[REDACTED]".
    """
    result = []
    for item in items:
        new_item = dict(item)
        new_item["content"] = redact(item["content"], level=level)
        # If content is empty or only whitespace after redaction, preserve as [REDACTED]
        if not new_item["content"].strip():
            new_item["content"] = "[REDACTED]"
        # Also redact the command field if present
        if "command" in new_item and new_item["command"]:
            new_item["command"] = redact(new_item["command"], level=level)
        result.append(new_item)
    return result
