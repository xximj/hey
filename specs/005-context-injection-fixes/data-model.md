# Data Model: Context Injection Fixes

**Feature**: 005-context-injection-fixes
**Date**: 2026-02-22

## Entities

### 1. Session History Entry

Each command executed in a terminal session produces one entry in the session's JSONL file.

**Storage**: `~/.config/hey/sessions/<session-id>.jsonl` (one JSON object per line)

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `cmd` | string | yes | The command string as typed by the user |
| `ts` | string | yes | Short-format timestamp (`YY-MM-DD-HH:MM:SS`) when command started |
| `exit` | integer | yes | Exit code of the command |
| `cwd` | string | yes | Working directory when the command was executed |
| `duration` | integer | yes | Execution time in seconds |
| `stdout` | string | no | Captured stdout (last 50 lines). Omitted if empty or capture was skipped. |
| `stderr` | string | no | Captured stderr (last 50 lines). Omitted if empty or capture was skipped. |
| `stdout_lines` | integer | no | Total lines of stdout before truncation. Present only if truncated. |
| `stderr_lines` | integer | no | Total lines of stderr before truncation. Present only if truncated. |

**Example Entry**:
```json
{"cmd":"pip install nonexistent-pkg","ts":"26-02-22-15:56:48","exit":1,"cwd":"/Users/majid/project","duration":3,"stdout":"Looking in indexes: https://pypi.org/simple/","stderr":"ERROR: Could not find a version that satisfies the requirement nonexistent-pkg","stderr_lines":5}
```

**Validation Rules**:
- `cmd` must be non-empty
- `ts` must match pattern `\d{2}-\d{2}-\d{2}-\d{2}:\d{2}:\d{2}`
- `exit` must be an integer (0-255)
- `stdout`/`stderr` each limited to last 50 lines at capture time

---

### 2. Context Item (internal)

The in-memory representation used by `collect_context()` and passed through the redaction/formatting pipeline.

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | yes | `"history"` or `"stdin"` |
| `command` | string | yes | The command string (for history: from entry; for stdin: detected via process tree) |
| `content` | string | yes | Formatted content — command + stdout/stderr for display |
| `time` | string | yes | Short-format timestamp |
| `exit_code` | integer | no | Exit code (for history entries) |

---

### 3. Config (updated)

**Storage**: `~/.config/hey/config.json`

**Structure**:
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

No schema changes to config. The `context.mode` values remain: `auto`, `history`, `stdin`.

---

### 4. Session File Lifecycle

```
Terminal opens
    └─> Shell hook initializes
        └─> Generate UUID session ID
        └─> Create ~/.config/hey/sessions/<uuid>.jsonl (empty)
        └─> Clean up session files older than 24h
            │
            ├─> Command 1 executed
            │   └─> Append JSONL entry (cmd, ts, exit, cwd, duration, stdout, stderr)
            │
            ├─> Command 2 executed
            │   └─> Append JSONL entry
            │
            ├─> User runs: hey "what happened?"
            │   └─> hey reads <uuid>.jsonl
            │   └─> Formats entries newest-first
            │   └─> Applies redaction
            │   └─> Sends as context to AI
            │
Terminal closes
    └─> Session ID lost
    └─> JSONL file becomes orphaned (cleaned up by next session)
```

## Relationships

```
Config ─────────────── Controls ──────────────── Context Collection
  │                                                    │
  │ history_limit, mode,                               │ reads
  │ redact, redact_level                               │
  │                                                    ▼
  │                                          Session JSONL File
  │                                           (per terminal tab)
  │                                                    │
  │                                                    │ entries
  │                                                    ▼
  │                                          Context Items (in-memory)
  │                                                    │
  │                                          ┌─────────┤
  │                                          │         │
  │                                     Redaction   Formatting
  │                                          │         │
  │                                          └────┬────┘
  │                                               │
  │                                               ▼
  └──────────────────── API Key ──────────> AI API Request
                        Model                (user message with context)
```
