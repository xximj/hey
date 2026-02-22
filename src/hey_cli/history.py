import json
import os
import re

from hey_cli.timestamp import short_ts

_ZSH_TS_RE = re.compile(r"^: (\d+):\d+;(.*)$")
_BASH_EPOCH_RE = re.compile(r"^#(\d+)$")


# --- New session-based history (US2) ---


def get_active_session_id() -> str | None:
    """Get the active session ID from the HEY_SESSION_ID environment variable.

    Returns None if the variable is not set (shell hook not installed).
    """
    return os.environ.get("HEY_SESSION_ID")


def read_session(session_id: str, limit: int = 20) -> list[dict]:
    """Read the last `limit` entries from a session's JSONL file.

    Returns entries in reverse chronological order (newest first).
    Returns empty list if file is missing or unreadable.
    """
    sessions_dir = os.path.join(
        os.path.expanduser("~"), ".config", "hey", "sessions"
    )
    filepath = os.path.join(sessions_dir, f"{session_id}.jsonl")

    try:
        with open(filepath) as f:
            lines = f.readlines()
    except (FileNotFoundError, PermissionError):
        return []

    entries = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    # Return last `limit` entries in reverse order (newest first)
    return list(reversed(entries[-limit:]))


# --- Legacy shell history functions (used by fallback) ---


def get_history_path():
    shell = os.environ.get("SHELL", "")
    if "zsh" in shell:
        return os.path.expanduser("~/.zsh_history")
    if "bash" in shell:
        return os.path.expanduser("~/.bash_history")
    return None


def _epoch_to_short(epoch_str):
    """Convert epoch string to short timestamp format."""
    return short_ts(int(epoch_str))


def read_last_n_lines(filepath, n=20, chunk_size=8192):
    """Read last n lines from a history file, returning (command, timestamp) tuples."""
    try:
        with open(filepath, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            if size == 0:
                return []

            raw_lines = []
            remaining = size

            while remaining > 0 and len(raw_lines) <= n * 2:
                read_size = min(chunk_size, remaining)
                remaining -= read_size
                f.seek(remaining)
                chunk = f.read(read_size)
                parts = chunk.split(b"\n")
                if raw_lines:
                    parts[-1] = parts[-1] + (
                        raw_lines[0].encode("utf-8", errors="replace")
                        if isinstance(raw_lines[0], str)
                        else parts[-1] + raw_lines[0]
                    )[len(parts[-1]):]
                    # Simpler: just concatenate
                    first = raw_lines[0]
                    if isinstance(first, str):
                        first = first.encode("utf-8", errors="replace")
                    parts[-1] = parts[-1] + first
                    raw_lines = []
                for part in parts:
                    if isinstance(part, bytes):
                        try:
                            raw_lines.append(
                                part.decode("utf-8", errors="replace")
                            )
                        except Exception:
                            continue
                    else:
                        raw_lines.append(part)

        # Parse lines into (command, timestamp) tuples
        result = []
        pending_bash_ts = None

        for line in raw_lines:
            line = line.strip()
            if not line:
                continue

            # Check for bash #epoch timestamp line
            bash_match = _BASH_EPOCH_RE.match(line)
            if bash_match:
                pending_bash_ts = bash_match.group(1)
                continue

            # Check for zsh `: epoch:duration;command` format
            zsh_match = _ZSH_TS_RE.match(line)
            if zsh_match:
                epoch_str = zsh_match.group(1)
                cmd = zsh_match.group(2)
                result.append((cmd, _epoch_to_short(epoch_str)))
                pending_bash_ts = None
                continue

            # Plain line — use pending bash timestamp if available
            ts = _epoch_to_short(pending_bash_ts) if pending_bash_ts else None
            result.append((line, ts))
            pending_bash_ts = None

        return result[-n:]
    except (FileNotFoundError, PermissionError):
        return []
