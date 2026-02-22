# Research: Context Injection Fixes

**Feature**: 005-context-injection-fixes
**Date**: 2026-02-22

## R1: Pipeline Command Detection

### Decision
Use process group ID (PGID) inspection via `ps` to detect sibling processes in a pipeline. Cross-platform (macOS + Linux) with ~2ms latency.

### Rationale
All processes in a shell pipeline share the same PGID. When `cmd1 | cmd2 | hey` executes, the shell forks all three as siblings with the same process group. `hey` can call `os.getpgrp()` and query `ps` for all processes in that group.

### Implementation
```python
# macOS: ps -o pid,args -g PGID (~2ms)
# Linux: ps -o pid,args --pgrp PGID (~2ms)
# Fallback: ps -eo pid,pgid,args + filter in Python (~25ms)
```

Pipeline order is inferred from PID ordering (sequential allocation).

### Alternatives Considered

| Alternative | Rejected Because |
|-------------|------------------|
| `lsof` pipe tracing (macOS) | ~200ms per hop. Precise but too slow for interactive use. |
| `/proc/PID/cmdline` (Linux only) | Linux-only. Used as supplementary on Linux but not primary. |
| User-supplied `-c` flag | Bad UX — user must repeat command string manually. |
| Shell hook records pipeline | Adds coupling between hook and pipe detection. |

### Known Limitations
- **Short-lived commands**: If a pipeline stage exits before `ps` runs (e.g., `echo "hi" | hey`), it won't appear in the process list. Fallback: label as "piped input" without command name.
- **PID ordering heuristic**: PIDs are usually sequential but not guaranteed by the kernel. Works in practice.

---

## R2: Shell Hook for Output Capture

### Decision
Use `preexec`/`precmd` hooks (zsh: native, bash: `PROMPT_COMMAND` + `trap DEBUG`) with fd redirection via `exec > >(tee file)` to capture stdout/stderr per command.

### Rationale
Shell history files only store commands. To capture stdout/stderr, the hook redirects shell output through `tee` in `preexec` and restores original fds in `precmd`. This is transparent to the user — output still appears on screen.

### Implementation
```zsh
# preexec: exec > >(tee stdout_file) 2> >(tee stderr_file >&2)
# precmd: exec 1>&SAVED_STDOUT 2>&SAVED_STDERR; write JSONL entry
```

### Alternatives Considered

| Alternative | Rejected Because |
|-------------|------------------|
| Metadata only (no stdout/stderr) | User explicitly requires stdout/stderr in context. |
| `script` command wrapping | Cannot separate stdout from stderr. Includes terminal control chars. Cannot be injected via preexec. |
| Command rewriting via DEBUG trap | Extremely fragile — breaks aliases, builtins, compound commands. |
| Explicit `hey capture -- CMD` | Requires user to predict which commands they'll want context for. |

### Known Limitations
- **Interactive programs**: `vim`, `ssh`, `less`, `top`, etc. may behave unexpectedly with fd redirection. Mitigation: maintain a skip-list of known interactive commands and bypass capture for them.
- **Race condition**: Process substitution `>(tee ...)` is asynchronous. A small sync delay in `precmd` may be needed.
- **Bash differences**: Bash lacks `exec {varname}>&1` syntax. Must hardcode fd numbers (11, 12).

---

## R3: Session Isolation

### Decision
Use `uuidgen` to generate a unique session ID per terminal session. Each session writes to `~/.config/hey/sessions/<session-id>.jsonl`. Fresh file per UUID — no explicit flush needed.

### Rationale
UUIDs guarantee no collisions across concurrent tabs/windows. Each session file is independent. When a terminal closes, the session ID is lost and the file becomes orphaned (cleaned up on next `hey init` or session start).

### Implementation
```zsh
_HEY_SESSION_ID=$(uuidgen)
# Fallback: ${$}_$(date +%s)_${RANDOM}
_HEY_HISTORY_FILE="${HOME}/.config/hey/sessions/${_HEY_SESSION_ID}.jsonl"
```

### Alternatives Considered

| Alternative | Rejected Because |
|-------------|------------------|
| Shell PID (`$$`) | PIDs are recycled. Subshells inherit `$$`. Collision risk. |
| TTY device name | Reused across sessions. Same TTY may serve different sessions. |
| `TERM_SESSION_ID` | macOS-only, not set by all terminal emulators. |
| Single shared file with session tags | Requires file locking. Complex concurrent access handling. |

### Cleanup Strategy
On shell hook initialization (`_hey_precmd` first run or explicit cleanup), delete session files older than 24 hours from `~/.config/hey/sessions/`. This handles crashed sessions that left orphaned files.

---

## R4: File Format and Concurrency

### Decision
Use JSONL (one JSON object per line) with append-only writes. No file locking needed for session-per-file design.

### Rationale
Each session writes to its own file — no concurrent writers. POSIX guarantees atomic `write()` calls up to `PIPE_BUF` (4096 bytes) with `O_APPEND`. A typical JSONL entry is well under 4KB. The reader (`hey`) ignores malformed lines gracefully.

### Implementation
```python
# Writer (shell hook): printf '%s\n' "$json_line" >> "$file"
# Reader (hey CLI): json.loads(line) with try/except JSONDecodeError
```

---

## R5: Timestamp Format

### Decision
Use `strftime("%y-%m-%d-%H:%M:%S")` for the short format `YY-MM-DD-HH:MM:SS`. Local time (not UTC) for readability.

### Rationale
Matches the user's requested format (`26-02-22-15:56:48`). Local time is more intuitive for a single-user CLI tool — the user sees timestamps that match their clock.

### Implementation
```python
def short_ts(epoch: int | float | None = None) -> str:
    t = time.localtime(epoch) if epoch else time.localtime()
    return time.strftime("%y-%m-%d-%H:%M:%S", t)
```

---

## R6: Zsh vs Bash Hook Differences

### Decision
Support both zsh and bash. Detect shell via `$SHELL` variable. Generate shell-specific hook code in `hey init`.

| Feature | Zsh | Bash |
|---------|-----|------|
| Preexec | `add-zsh-hook preexec` (native) | `trap DEBUG` + `PROMPT_COMMAND` combo |
| Command string | `$1` in preexec | `history 1 \| sed 's/^[ ]*[0-9]*[ ]*//'` |
| Named fd save | `exec {var}>&1` (dynamic) | Hardcode fd 11, 12 |
| Hook registration | `add-zsh-hook` (composable) | Append to `PROMPT_COMMAND` (check for conflicts) |

### Bash Preexec Pattern
Bundle the minimal preexec pattern inline (inspired by `bash-preexec` but minimal):
```bash
# Use PS0 (bash 4.4+) for timing + trap DEBUG for command capture
# PROMPT_COMMAND for postcmd
```
