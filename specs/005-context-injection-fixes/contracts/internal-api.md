# Internal API Contracts: Context Injection Fixes

**Feature**: 005-context-injection-fixes
**Date**: 2026-02-22

This is a CLI tool with no external API. These contracts define the internal module interfaces that change in this feature.

---

## 1. `pipeline.get_pipeline_command() -> str | None`

**Module**: `src/hey_cli/pipeline.py`

Detects the originating command in a shell pipeline when stdin is piped.

**Signature**:
```python
def get_pipeline_command() -> str | None:
    """Detect the command piping into this process via process group inspection.

    Returns the command string of the pipeline predecessor, or None if
    detection fails (short-lived process, not in a pipeline, etc.).
    """
```

**Behavior**:
- Returns `None` if stdin is not a pipe (`not stat.S_ISFIFO(os.fstat(0).st_mode)`)
- Uses `ps -o pid,args -g PGID` (macOS) or `ps -o pid,args --pgrp PGID` (Linux)
- Falls back to `ps -eo pid,pgid,args` with Python filtering
- Returns the args of the sibling process with the highest PID less than own PID
- Timeout: 2 seconds for `ps` subprocess

---

## 2. `timestamp.short_ts(epoch: int | float | None = None) -> str`

**Module**: `src/hey_cli/timestamp.py`

Formats timestamps in the short `YY-MM-DD-HH:MM:SS` format.

**Signature**:
```python
def short_ts(epoch: int | float | None = None) -> str:
    """Format a timestamp in short format. Uses current time if epoch is None."""
```

**Examples**:
- `short_ts(1740236208)` → `"25-02-22-17:56:48"` (local time)
- `short_ts()` → current local time in short format

---

## 3. `history.read_session(session_id: str, limit: int = 20) -> list[dict]`

**Module**: `src/hey_cli/history.py` (rewritten)

Reads history entries from a session's JSONL file.

**Signature**:
```python
def read_session(session_id: str, limit: int = 20) -> list[dict]:
    """Read the last `limit` entries from a session's JSONL file.

    Returns entries in reverse chronological order (newest first).
    Returns empty list if file is missing or unreadable.
    """
```

**Return format**: List of dicts matching the Session History Entry data model.

---

## 4. `history.get_active_session_id() -> str | None`

**Module**: `src/hey_cli/history.py`

Gets the session ID for the current terminal session.

**Signature**:
```python
def get_active_session_id() -> str | None:
    """Get the active session ID from the HEY_SESSION_ID environment variable.

    Returns None if the variable is not set (shell hook not installed).
    """
```

---

## 5. `init_cmd.run_init() -> None`

**Module**: `src/hey_cli/init_cmd.py`

Generates and installs the shell hook.

**Signature**:
```python
def run_init() -> None:
    """Install the hey shell hook into the user's shell configuration.

    Detects zsh vs bash from $SHELL. Appends hook code between markers:
    # >>> hey init >>>
    ...
    # <<< hey init <<<

    Idempotent: replaces existing hook block if present.
    Prints instructions to stderr.
    """
```

---

## 6. `context.collect_context(config, stdin_data=None) -> list[dict]` (updated)

**Module**: `src/hey_cli/context.py`

Updated to read from session JSONL files and include stdout/stderr in context items.

**Changes from current**:
- When `use_history` is True: reads session JSONL via `history.read_session()` instead of shell history via `history.read_last_n_lines()`
- When `use_stdin` is True: also calls `pipeline.get_pipeline_command()` to detect the originating command
- All timestamps use short format via `timestamp.short_ts()`
- Context items now include `command` field and richer `content`

---

## 7. `context.format_context_message(items) -> str` (updated)

**Module**: `src/hey_cli/context.py`

Updated format to include stdout/stderr in the output.

**New format**:
```
[history] (26-02-22-15:56:48) pip install requests → exit 1
stdout: Collecting requests...
stderr: ERROR: Could not find...

[history] (26-02-22-15:55:30) git status → exit 0
stdout: On branch main...

[stdin] (26-02-22-15:57:00) command: ls -la
<piped output here>
```

---

## 8. Command Routing Changes (main.py)

| Old Command | New Command | Action |
|-------------|-------------|--------|
| `hey set config` | `hey config api` | Interactive API key/model setup |
| — | `hey init` | Install shell hook |
| — | `hey config` (no subcommand) | Show available subcommands |
