# Data Model: Context Controls (Feature 004)

**Date**: 2026-02-22

## Entities

### ContextItem

A single piece of terminal context to be sent to the LLM.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | `str` | Yes | One of: `"history"`, `"stdin"` (values `"input"`, `"output"` reserved for future) |
| `content` | `str` | Yes | The text content (post-redaction) |
| `time` | `str \| None` | Yes | ISO-8601 UTC timestamp, or `null` if unavailable |

**Validation rules**:
- `type` must be one of: `"history"`, `"stdin"`
- `content` must be a non-empty string (items with empty content after redaction are preserved with content `[REDACTED]`)
- `time` must be a valid ISO-8601 string or `None`

**JSON representation**:
```json
{"type": "history", "content": "git status", "time": "2026-02-22T10:30:00+00:00"}
```

### ContextPayload

The complete context array sent to the LLM. Ordered chronologically.

```json
[
  {"type": "history", "content": "git diff", "time": "2026-02-22T10:29:00+00:00"},
  {"type": "history", "content": "git status", "time": "2026-02-22T10:30:00+00:00"},
  {"type": "stdin", "content": "error: segfault at 0x0", "time": "2026-02-22T10:31:00+00:00"}
]
```

### ContextConfig

Context-related settings stored in `~/.config/hey/config.json` under the `"context"` key.

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `history_limit` | `int` | `20` | Number of recent history lines to include |
| `mode` | `str` | `"auto"` | Context source: `"auto"`, `"history"`, `"stdin"` |
| `redact` | `bool` | `true` | Enable automatic secret redaction |
| `redact_level` | `str` | `"basic"` | Redaction level: `"basic"`, `"aggressive"` |

**Validation rules**:
- `history_limit` must be a positive integer (1–500)
- `mode` must be one of: `"auto"`, `"history"`, `"stdin"`
- `redact_level` must be one of: `"basic"`, `"aggressive"`

**JSON representation** (within config.json):
```json
{
  "api_key": "sk-...",
  "model": "gpt-4o",
  "context": {
    "history_limit": 20,
    "mode": "auto",
    "redact": true,
    "redact_level": "basic"
  }
}
```

### RedactionPattern

Internal representation of a compiled regex pattern for redaction.

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Human-readable pattern name (e.g., `"openai_key"`) |
| `pattern` | `re.Pattern` | Compiled regex |
| `level` | `str` | `"basic"` or `"aggressive"` |
| `replace_group` | `str \| None` | Named group to redact (if `None`, replace entire match) |

Not persisted — compiled at module load time from hardcoded pattern definitions.

## Relationships

```
Config (config.json)
  └── context: ContextConfig
        ├── controls → ContextCollector (history_limit, mode)
        └── controls → Redactor (redact, redact_level)

ContextCollector
  ├── reads → shell history file (history items)
  ├── reads → sys.stdin (stdin items)
  └── produces → List[ContextItem]

Redactor
  ├── uses → List[RedactionPattern]
  └── transforms → List[ContextItem] (redacted)

ContextPayload = List[ContextItem] (final, serialized as JSON)
```

## State Transitions

### Context Collection Flow

```
[Start]
  → read config (mode, history_limit, redact settings)
  → collect raw context (based on mode)
  → apply redaction (if redact=true)
  → apply exclusions (if --exclude flags present)
  → serialize to JSON (ContextPayload)
  → [Ready to send / display]
```

### Debug Context Flow

```
[Start]
  → collect & redact context (same as above)
  → if --edit: open in $EDITOR, read back modified JSON
  → print JSON (pretty or --raw)
  → [Exit, no API call]
```
