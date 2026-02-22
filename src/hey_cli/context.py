"""Context collection, exclusions, editor flow, and formatting for hey CLI."""

from datetime import datetime, timezone

from hey_cli.history import get_history_path, read_last_n_lines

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
        items.append({
            "type": "stdin",
            "content": stdin_data,
            "time": datetime.now(timezone.utc).isoformat(),
        })

    return items


def format_context_message(items):
    """Format context items into a string for the user message."""
    if not items:
        return ""

    parts = []
    for item in items:
        prefix = f"[{item['type']}]"
        parts.append(f"{prefix} {item['content']}")

    return "\n".join(parts)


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
