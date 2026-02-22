"""Minimal Markdown-to-ANSI terminal renderer."""

import os
import re
import sys

_BOLD = "\x1b[1m"
_DIM = "\x1b[2m"
_REVERSE = "\x1b[7m"
_RESET = "\x1b[0m"

_RE_BOLD = re.compile(r"\*\*(.+?)\*\*")
_RE_CODE = re.compile(r"`(.+?)`")


def _use_ansi(stream=None):
    if stream is None:
        stream = sys.stdout
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    try:
        return stream.isatty()
    except Exception:
        return False


def _inline(line, use_ansi):
    if use_ansi:
        line = _RE_BOLD.sub(lambda m: _BOLD + m.group(1) + _RESET, line)
        line = _RE_CODE.sub(lambda m: _REVERSE + m.group(1) + _RESET, line)
    else:
        line = _RE_BOLD.sub(r"\1", line)
        line = _RE_CODE.sub(r"\1", line)
    return line


def render(text):
    if not text:
        return text
    use_ansi = _use_ansi()
    in_fence = False
    out = []
    for line in text.splitlines():
        stripped = line.strip()

        # Fenced code block toggle
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue

        # Inside code block — literal content
        if in_fence:
            if use_ansi:
                out.append(f"  {_DIM}\u2502{_RESET} {line}")
            else:
                out.append(f"  {line}")
            continue

        # Horizontal rule
        if re.fullmatch(r"[-*_]{3,}", stripped):
            out.append("\u2500" * 40)
            continue

        # Heading
        m = re.match(r"^(#{1,4}) (.+)", line)
        if m:
            prefix = m.group(1)
            content = _inline(m.group(2), use_ansi)
            visible_len = len(prefix) + 1 + len(m.group(2))
            if use_ansi:
                out.append(f"{_BOLD}{prefix} {content}{_RESET}")
            else:
                out.append(f"{prefix} {content}")
            underline_char = "═" if prefix == "#" else "─"
            out.append(underline_char * visible_len)
            continue

        # Unordered list
        m = re.match(r"^(\s*)[-*+] (.+)", line)
        if m:
            out.append(f"{m.group(1)}  \u2022 {_inline(m.group(2), use_ansi)}")
            continue

        # Ordered list
        m = re.match(r"^(\s*)(\d+)[.)] (.+)", line)
        if m:
            out.append(
                f"{m.group(1)}  {m.group(2)}. {_inline(m.group(3), use_ansi)}"
            )
            continue

        # Regular line
        out.append(_inline(line, use_ansi))

    return "\n".join(out)
