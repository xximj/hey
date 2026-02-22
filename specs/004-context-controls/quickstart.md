# Quickstart: Context Controls (Feature 004)

## What's new

Feature 004 adds visibility and control over the terminal context that `hey` sends to the LLM:

- **Inspect** what context will be sent (`hey debug context`)
- **Configure** how context is collected (`hey config context`)
- **Auto-redact** secrets before sending (on by default)
- **Manually edit** or exclude context items

## Quick usage

### See your context

```bash
# Pretty-printed JSON
hey debug context

# Minified JSON
hey debug context --raw

# Edit before reviewing
hey debug context --edit
```

### Configure context

```bash
hey config context
# Prompts for: history_limit, mode, redact, redact_level
```

### Use with prompts

```bash
# Normal usage (redaction happens automatically)
hey what does this error mean

# Skip redaction for this run
hey --no-redact what does this error mean

# Exclude specific patterns
hey --exclude "password" --exclude "token" explain my history

# No context at all
hey --no-context what is a monad
```

## Context JSON format

```json
[
  {"type": "history", "content": "git status", "time": "2026-02-22T10:30:00+00:00"},
  {"type": "stdin", "content": "error at line 42", "time": "2026-02-22T10:31:00+00:00"}
]
```

## Config file

Settings are stored in `~/.config/hey/config.json`:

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

## New modules

| Module | Purpose |
|--------|---------|
| `src/hey_cli/context.py` | Context collection, exclusions, editor flow, formatting |
| `src/hey_cli/redact.py` | Secret detection and redaction |

## Modified modules

| Module | Changes |
|--------|---------|
| `src/hey_cli/main.py` | New command routing, flag parsing, structured context flow |
| `src/hey_cli/config.py` | `run_context_config()` for interactive context settings |
| `src/hey_cli/history.py` | Return `(command, timestamp)` tuples instead of plain strings |
