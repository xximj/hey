"""Context collection, exclusions, editor flow, and formatting for hey CLI."""

from hey_cli.history import (
    get_active_session_id,
    get_history_path,
    read_last_n_lines,
    read_session,
)
from hey_cli.pipeline import get_pipeline_command
from hey_cli.timestamp import short_ts

_CONTEXT_DEFAULTS = {
    "history_limit": 20,
    "mode": "auto",
    "redact": True,
    "redact_level": "basic",
}


def collect_context(config, stdin_data=None):
    """Collect context items based on config mode and history limit.

    Returns a list of ContextItem dicts with type/content/time keys.
    """
    ctx_config = config.get("context", {})
    mode = ctx_config.get("mode", _CONTEXT_DEFAULTS["mode"])
    history_limit = ctx_config.get(
        "history_limit", _CONTEXT_DEFAULTS["history_limit"]
    )

    items = []

    # In auto mode: stdin if piped (not None), else history
    # In history mode: always history, ignore stdin
    # In stdin mode: only stdin
    use_history = (
        mode == "history"
        or (mode == "auto" and stdin_data is None)
    )
    use_stdin = (
        mode == "stdin"
        or (mode == "auto" and stdin_data is not None)
    )

    if use_history:
        session_id = get_active_session_id()
        if session_id:
            # Session-based history (rich entries with stdout/stderr)
            entries = read_session(session_id, limit=history_limit)
            for entry in entries:
                stdout = entry.get("stdout", "")
                stderr = entry.get("stderr", "")
                content_parts = []
                if stdout:
                    content_parts.append(f"stdout: {stdout}")
                if stderr:
                    content_parts.append(f"stderr: {stderr}")
                items.append({
                    "type": "history",
                    "command": entry.get("cmd", ""),
                    "content": "\n".join(content_parts),
                    "time": entry.get("ts", ""),
                    "exit_code": entry.get("exit"),
                })
        else:
            # Fallback: legacy shell history (command strings only)
            history_path = get_history_path()
            if history_path:
                tuples = read_last_n_lines(history_path, n=history_limit)
                for cmd, ts in tuples:
                    items.append({
                        "type": "history",
                        "content": cmd,
                        "time": ts,
                    })

    if use_stdin and stdin_data:
        cmd = get_pipeline_command()
        item = {
            "type": "stdin",
            "content": stdin_data,
            "time": short_ts(),
            "command": cmd,
        }
        items.append(item)

    return items


def format_context_message(items):
    """Format context items into a string for the user message."""
    if not items:
        return ""

    parts = []
    for item in items:
        item_type = item["type"]
        ts = item.get("time", "")
        ts_str = f" ({ts})" if ts else ""

        if item_type == "stdin":
            cmd = item.get("command")
            if cmd:
                header = f"[stdin]{ts_str} command: {cmd}"
            else:
                header = f"[stdin]{ts_str}"
            content = item.get("content", "")
            if content:
                parts.append(f"{header}\n{content}")
            else:
                parts.append(header)
        elif item_type == "history":
            cmd = item.get("command", "")
            exit_code = item.get("exit_code")
            if cmd and exit_code is not None:
                header = f"[history]{ts_str} {cmd} → exit {exit_code}"
            elif cmd:
                header = f"[history]{ts_str} {cmd}"
            else:
                header = f"[history]{ts_str} {item.get('content', '')}"
            content = item.get("content", "")
            if content and cmd:
                parts.append(f"{header}\n{content}")
            else:
                parts.append(header)
        else:
            parts.append(f"[{item_type}] {item.get('content', '')}")

    return "\n\n".join(parts)


def apply_exclusions(items, patterns):
    """Remove context items whose content matches any pattern.

    Matching is case-sensitive substring on the 'content' field.
    """
    if not patterns:
        return items
    return [
        item for item in items
        if not any(pat in item["content"] for pat in patterns)
    ]


def load_exclude_patterns(filepath):
    """Load exclude patterns from a file, one per line.

    Skips empty lines and whitespace-only lines.
    Raises FileNotFoundError if file does not exist.
    """
    with open(filepath) as f:
        lines = f.readlines()
    return [line.strip() for line in lines if line.strip()]


def edit_context(items):
    """Open $EDITOR for manual context editing.

    Writes context JSON to a temp file, opens editor, reads back.
    Falls back to 'vi' if $EDITOR is not set.
    Exits with code 1 if edited JSON is invalid.
    """
    import json
    import os
    import subprocess
    import sys
    import tempfile

    editor = os.environ.get("EDITOR", "vi")

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False
    ) as tmp:
        json.dump(items, tmp, indent=2)
        tmp_path = tmp.name

    try:
        subprocess.call([editor, tmp_path])
        with open(tmp_path) as f:
            raw = f.read()
        try:
            edited = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"Error: Invalid JSON after editing: {exc}", file=sys.stderr)
            sys.exit(1)
        return edited
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
