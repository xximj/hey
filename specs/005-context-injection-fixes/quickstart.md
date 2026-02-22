# Quickstart: Context Injection Fixes

**Feature**: 005-context-injection-fixes

## Prerequisites

- Python 3.10+
- `openai>=2.0.0` (already installed)
- zsh or bash shell
- `hey` CLI installed (`pip install -e .`)

## Setup

### 1. Install shell hook

```bash
hey init
```

This adds a shell hook to your `.zshrc` or `.bashrc` that captures command output for context injection. Restart your terminal or run `source ~/.zshrc` after.

### 2. Configure API (new command)

```bash
hey config api
```

This replaces the old `hey set config` command. Same interactive flow — prompts for API key and model.

## What Changed

### Piped commands now include the originating command

Before:
```
$ ls -la | hey "what are these?"
# AI only saw the file listing, not that it came from ls -la
```

After:
```
$ ls -la | hey "what are these?"
# AI sees: command "ls -la" + its output
```

### History includes stdout/stderr

Before:
```
$ hey "why did my build fail?"
# AI only saw: you ran "make", "git status", etc. (just commands)
```

After:
```
$ hey "why did my build fail?"
# AI sees: you ran "make" → exit code 2, stderr: "error: undefined reference to..."
```

### Session-scoped history

- Each terminal tab/window has its own isolated history
- Closing a terminal clears that session's context
- No stale data from old sessions

### Short timestamps

Before: `2026-02-22T15:56:48+00:00`
After: `26-02-22-15:56:48`

## Testing

```bash
# Run all tests
pytest

# Run only this feature's tests
pytest tests/unit/test_pipeline.py tests/unit/test_init_cmd.py tests/unit/test_timestamp.py tests/unit/test_history.py tests/unit/test_context.py

# Lint
ruff check .
```

## Key Files

| File | Purpose |
|------|---------|
| `src/hey_cli/pipeline.py` | Detect piped command via process tree |
| `src/hey_cli/init_cmd.py` | `hey init` — install shell hook |
| `src/hey_cli/timestamp.py` | Short timestamp formatting |
| `src/hey_cli/history.py` | Read session JSONL files (rewritten) |
| `src/hey_cli/context.py` | Context collection with new format |
| `src/hey_cli/main.py` | Updated command routing |
| `src/hey_cli/config.py` | `hey config api` (renamed from `hey set config`) |
