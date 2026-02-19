import os
import re

_ZSH_TS_RE = re.compile(r"^: \d+:\d+;")


def get_history_path():
    shell = os.environ.get("SHELL", "")
    if "zsh" in shell:
        return os.path.expanduser("~/.zsh_history")
    if "bash" in shell:
        return os.path.expanduser("~/.bash_history")
    return None


def read_last_n_lines(filepath, n=50, chunk_size=8192):
    try:
        with open(filepath, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            if size == 0:
                return []

            lines = []
            remaining = size

            while remaining > 0 and len(lines) <= n:
                read_size = min(chunk_size, remaining)
                remaining -= read_size
                f.seek(remaining)
                chunk = f.read(read_size)
                parts = chunk.split(b"\n")
                if lines:
                    parts[-1] = parts[-1] + lines[0].encode(
                        "utf-8", errors="replace"
                    ) if isinstance(lines[0], str) else parts[-1] + lines[0]
                    lines = []
                for part in parts:
                    if isinstance(part, bytes):
                        try:
                            lines.append(part.decode("utf-8", errors="replace"))
                        except Exception:
                            continue
                    else:
                        lines.append(part)

        # Clean up: strip, filter empty, strip zsh timestamps
        result = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            line = _ZSH_TS_RE.sub("", line)
            result.append(line)

        return result[-n:]
    except (FileNotFoundError, PermissionError):
        return []
