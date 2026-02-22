import os
import re
from datetime import datetime, timezone

_ZSH_TS_RE = re.compile(r"^: (\d+):\d+;(.*)$")
_BASH_EPOCH_RE = re.compile(r"^#(\d+)$")


def get_history_path():
    shell = os.environ.get("SHELL", "")
    if "zsh" in shell:
        return os.path.expanduser("~/.zsh_history")
    if "bash" in shell:
        return os.path.expanduser("~/.bash_history")
    return None


def _epoch_to_iso(epoch_str):
    """Convert epoch string to ISO-8601 UTC."""
    return datetime.fromtimestamp(
        int(epoch_str), tz=timezone.utc
    ).isoformat()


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
                result.append((cmd, _epoch_to_iso(epoch_str)))
                pending_bash_ts = None
                continue

            # Plain line — use pending bash timestamp if available
            ts = _epoch_to_iso(pending_bash_ts) if pending_bash_ts else None
            result.append((line, ts))
            pending_bash_ts = None

        return result[-n:]
    except (FileNotFoundError, PermissionError):
        return []
