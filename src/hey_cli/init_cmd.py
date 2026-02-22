"""Shell hook generation and installation for hey CLI."""

import os
import sys
import time


_BEGIN_MARKER = "# >>> hey init >>>"
_END_MARKER = "# <<< hey init <<<"

_ZSH_HOOK = r"""
_HEY_SESSION_ID=$(uuidgen 2>/dev/null || echo "${$}_$(date +%s)_${RANDOM}")
export HEY_SESSION_ID="$_HEY_SESSION_ID"
_HEY_SESSIONS_DIR="${HOME}/.config/hey/sessions"
mkdir -p "$_HEY_SESSIONS_DIR"
_HEY_HISTORY_FILE="${_HEY_SESSIONS_DIR}/${_HEY_SESSION_ID}.jsonl"

# Clean up session files older than 24h
find "$_HEY_SESSIONS_DIR" -name '*.jsonl' -mtime +0 -delete 2>/dev/null

_hey_preexec() {
    _HEY_CMD="$1"
    _HEY_START_TS=$(date +%s)
    _HEY_CWD="$PWD"
    _HEY_STDOUT_FILE=$(mktemp)
    _HEY_STDERR_FILE=$(mktemp)
    exec {_HEY_SAVED_STDOUT}>&1
    exec {_HEY_SAVED_STDERR}>&2
    exec 1> >(tee "$_HEY_STDOUT_FILE") 2> >(tee "$_HEY_STDERR_FILE" >&2)
}

_hey_precmd() {
    local exit_code=$?
    if [[ -z "$_HEY_CMD" ]]; then
        return
    fi

    exec 1>&${_HEY_SAVED_STDOUT} 2>&${_HEY_SAVED_STDERR}
    exec {_HEY_SAVED_STDOUT}>&- {_HEY_SAVED_STDERR}>&-

    local end_ts=$(date +%s)
    local duration=$(( end_ts - _HEY_START_TS ))
    local ts=$(date -r $_HEY_START_TS +"%y-%m-%d-%H:%M:%S" 2>/dev/null || date +"%y-%m-%d-%H:%M:%S")

    local stdout_content=""
    local stderr_content=""
    [[ -f "$_HEY_STDOUT_FILE" ]] && stdout_content=$(tail -50 "$_HEY_STDOUT_FILE")
    [[ -f "$_HEY_STDERR_FILE" ]] && stderr_content=$(tail -50 "$_HEY_STDERR_FILE")

    local json_cmd=$(printf '%s' "$_HEY_CMD" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_stdout=$(printf '%s' "$stdout_content" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_stderr=$(printf '%s' "$stderr_content" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_cwd=$(printf '%s' "$_HEY_CWD" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')

    local entry="{\"cmd\":${json_cmd},\"ts\":\"${ts}\",\"exit\":${exit_code},\"cwd\":${json_cwd},\"duration\":${duration}"
    [[ -n "$stdout_content" ]] && entry="${entry},\"stdout\":${json_stdout}"
    [[ -n "$stderr_content" ]] && entry="${entry},\"stderr\":${json_stderr}"
    entry="${entry}}"

    printf '%s\n' "$entry" >> "$_HEY_HISTORY_FILE"

    rm -f "$_HEY_STDOUT_FILE" "$_HEY_STDERR_FILE"
    unset _HEY_CMD _HEY_START_TS _HEY_CWD _HEY_STDOUT_FILE _HEY_STDERR_FILE
}

autoload -Uz add-zsh-hook
add-zsh-hook preexec _hey_preexec
add-zsh-hook precmd _hey_precmd
""".strip()

_BASH_HOOK = r"""
_HEY_SESSION_ID=$(uuidgen 2>/dev/null || echo "${$}_$(date +%s)_${RANDOM}")
export HEY_SESSION_ID="$_HEY_SESSION_ID"
_HEY_SESSIONS_DIR="${HOME}/.config/hey/sessions"
mkdir -p "$_HEY_SESSIONS_DIR"
_HEY_HISTORY_FILE="${_HEY_SESSIONS_DIR}/${_HEY_SESSION_ID}.jsonl"

# Clean up session files older than 24h
find "$_HEY_SESSIONS_DIR" -name '*.jsonl' -mtime +0 -delete 2>/dev/null

_hey_preexec() {
    _HEY_CMD="$(history 1 | sed 's/^[ ]*[0-9]*[ ]*//')"
    _HEY_START_TS=$(date +%s)
    _HEY_CWD="$PWD"
    _HEY_STDOUT_FILE=$(mktemp)
    _HEY_STDERR_FILE=$(mktemp)
    exec 11>&1 12>&2
    exec 1> >(tee "$_HEY_STDOUT_FILE") 2> >(tee "$_HEY_STDERR_FILE" >&2)
}

_hey_precmd() {
    local exit_code=$?
    if [[ -z "$_HEY_CMD" ]]; then
        return
    fi

    exec 1>&11 2>&12
    exec 11>&- 12>&-

    local end_ts=$(date +%s)
    local duration=$(( end_ts - _HEY_START_TS ))
    local ts=$(date -d @$_HEY_START_TS +"%y-%m-%d-%H:%M:%S" 2>/dev/null || date +"%y-%m-%d-%H:%M:%S")

    local stdout_content=""
    local stderr_content=""
    [[ -f "$_HEY_STDOUT_FILE" ]] && stdout_content=$(tail -50 "$_HEY_STDOUT_FILE")
    [[ -f "$_HEY_STDERR_FILE" ]] && stderr_content=$(tail -50 "$_HEY_STDERR_FILE")

    local json_cmd=$(printf '%s' "$_HEY_CMD" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_stdout=$(printf '%s' "$stdout_content" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_stderr=$(printf '%s' "$stderr_content" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')
    local json_cwd=$(printf '%s' "$_HEY_CWD" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()), end="")')

    local entry="{\"cmd\":${json_cmd},\"ts\":\"${ts}\",\"exit\":${exit_code},\"cwd\":${json_cwd},\"duration\":${duration}"
    [[ -n "$stdout_content" ]] && entry="${entry},\"stdout\":${json_stdout}"
    [[ -n "$stderr_content" ]] && entry="${entry},\"stderr\":${json_stderr}"
    entry="${entry}}"

    printf '%s\n' "$entry" >> "$_HEY_HISTORY_FILE"

    rm -f "$_HEY_STDOUT_FILE" "$_HEY_STDERR_FILE"
    unset _HEY_CMD _HEY_START_TS _HEY_CWD _HEY_STDOUT_FILE _HEY_STDERR_FILE
}

trap '_hey_preexec' DEBUG
PROMPT_COMMAND="_hey_precmd${PROMPT_COMMAND:+;$PROMPT_COMMAND}"
""".strip()


def cleanup_old_sessions():
    """Remove session JSONL files older than 24 hours."""
    sessions_dir = os.path.join(
        os.path.expanduser("~"), ".config", "hey", "sessions"
    )
    if not os.path.isdir(sessions_dir):
        return

    cutoff = time.time() - (24 * 3600)
    try:
        for name in os.listdir(sessions_dir):
            if not name.endswith(".jsonl"):
                continue
            filepath = os.path.join(sessions_dir, name)
            try:
                if os.path.getmtime(filepath) < cutoff:
                    os.unlink(filepath)
            except OSError:
                continue
    except OSError:
        pass


def _get_rc_path():
    """Get the shell rc file path based on $SHELL."""
    shell = os.environ.get("SHELL", "")
    home = os.path.expanduser("~")
    if "zsh" in shell:
        return os.path.join(home, ".zshrc")
    if "bash" in shell:
        return os.path.join(home, ".bashrc")
    return None


def _get_hook_code():
    """Get the shell hook code based on $SHELL."""
    shell = os.environ.get("SHELL", "")
    if "zsh" in shell:
        return _ZSH_HOOK
    if "bash" in shell:
        return _BASH_HOOK
    return None


def run_init():
    """Install the hey shell hook into the user's shell configuration.

    Detects zsh vs bash from $SHELL. Appends hook code between markers:
    # >>> hey init >>>
    ...
    # <<< hey init <<<

    Idempotent: replaces existing hook block if present.
    Prints instructions to stderr.
    """
    rc_path = _get_rc_path()
    if rc_path is None:
        print(
            "Error: Unsupported shell. Only zsh and bash are supported.",
            file=sys.stderr,
        )
        sys.exit(1)

    hook_code = _get_hook_code()

    # Ensure sessions directory exists
    sessions_dir = os.path.join(
        os.path.expanduser("~"), ".config", "hey", "sessions"
    )
    os.makedirs(sessions_dir, exist_ok=True)

    # Read existing rc file or start fresh
    existing = ""
    if os.path.exists(rc_path):
        with open(rc_path) as f:
            existing = f.read()

    # Build the hook block
    block = f"{_BEGIN_MARKER}\n{hook_code}\n{_END_MARKER}\n"

    # Replace existing block or append
    if _BEGIN_MARKER in existing and _END_MARKER in existing:
        start = existing.index(_BEGIN_MARKER)
        end = existing.index(_END_MARKER) + len(_END_MARKER)
        # Include trailing newline if present
        if end < len(existing) and existing[end] == "\n":
            end += 1
        new_content = existing[:start] + block + existing[end:]
    else:
        new_content = existing
        if new_content and not new_content.endswith("\n"):
            new_content += "\n"
        new_content += "\n" + block

    with open(rc_path, "w") as f:
        f.write(new_content)

    rc_name = os.path.basename(rc_path)
    print(
        f"hey: Shell hook installed in ~/{rc_name}\n"
        f"hey: Restart your terminal or run: source ~/{rc_name}",
        file=sys.stderr,
    )
