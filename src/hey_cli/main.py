import json
import os
import sys

from hey_cli.config import DEFAULT_CONFIG_PATH, load_config

CONFIG_PATH = os.environ.get("HEY_CONFIG_PATH", DEFAULT_CONFIG_PATH)

SYSTEM_PROMPT = (
    "You are a concise terminal assistant. "
    "Answer questions helpfully and briefly. "
    "When suggesting commands, prefer the user's detected shell."
)

# Flags that take a value argument
_VALUE_FLAGS = {"--exclude", "--exclude-file"}
# Boolean flags
_BOOL_FLAGS = {"--no-redact", "--no-context", "--raw", "--edit"}


def _extract_flags(args):
    """Extract known flags from args, return (flags_dict, remaining_args)."""
    flags = {
        "no_redact": False,
        "no_context": False,
        "raw": False,
        "edit": False,
        "exclude": [],
        "exclude_file": None,
    }
    remaining = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--no-redact":
            flags["no_redact"] = True
        elif arg == "--no-context":
            flags["no_context"] = True
        elif arg == "--raw":
            flags["raw"] = True
        elif arg == "--edit":
            flags["edit"] = True
        elif arg == "--exclude" and i + 1 < len(args):
            i += 1
            flags["exclude"].append(args[i])
        elif arg == "--exclude-file" and i + 1 < len(args):
            i += 1
            flags["exclude_file"] = args[i]
        else:
            remaining.append(arg)
        i += 1
    return flags, remaining


def main():
    args = sys.argv[1:]

    if not args:
        print(
            "Usage: hey <prompt...>\n"
            "       hey config api\n"
            "       hey config context\n"
            "       hey debug context\n"
            "       hey init",
            file=sys.stderr,
        )
        sys.exit(1)

    if args[0] == "init":
        from hey_cli.init_cmd import run_init
        run_init()
        return

    if args[0] == "config" and len(args) >= 2 and args[1] == "api":
        from hey_cli.config import run_config
        run_config()
        return

    if args[0] == "config" and len(args) >= 2 and args[1] == "context":
        from hey_cli.config import run_context_config
        run_context_config(CONFIG_PATH)
        return

    if args[0] == "config" and len(args) == 1:
        print(
            "Available subcommands:\n"
            "  hey config api       Configure API key and model\n"
            "  hey config context   Configure context settings",
            file=sys.stderr,
        )
        return

    if args[0] == "set":
        print(
            'Unknown command. Did you mean "hey config api"?',
            file=sys.stderr,
        )
        sys.exit(1)

    if args[0] == "debug" and len(args) >= 2 and args[1] == "context":
        flags, _ = _extract_flags(args[2:])
        _run_debug_context(flags)
        return

    flags, remaining = _extract_flags(args)
    prompt = " ".join(remaining)
    if not prompt:
        print("Error: No prompt provided.", file=sys.stderr)
        sys.exit(1)
    _run_prompt(prompt, flags)


def _run_debug_context(flags):
    """Display context as JSON without making an API call."""
    config = load_config(CONFIG_PATH)
    items = _collect_and_process_context(config, flags)

    if flags.get("edit"):
        from hey_cli.context import edit_context
        items = edit_context(items)

    if flags.get("raw"):
        print(json.dumps(items, separators=(",", ":")))
    else:
        print(json.dumps(items, indent=2))


def _collect_and_process_context(config, flags):
    """Collect, redact, and filter context items."""
    if flags.get("no_context"):
        return []

    from hey_cli.context import collect_context

    # Detect stdin: distinguish "not piped" (None) from "piped but empty" ("")
    stdin_data = None
    if not sys.stdin.isatty():
        piped = sys.stdin.read()
        stdin_data = piped.strip() if (piped and piped.strip()) else ""

    items = collect_context(config, stdin_data=stdin_data)

    # Hint if no session hook and trying to use history
    if not items:
        ctx_config = config.get("context", {})
        mode = ctx_config.get("mode", "auto")
        if mode in ("auto", "history"):
            from hey_cli.history import get_active_session_id
            if not get_active_session_id():
                print(
                    'hint: Run "hey init" to set up shell integration for rich context.',
                    file=sys.stderr,
                )

    # Redaction (applied by default unless --no-redact)
    ctx_config = config.get("context", {})
    if ctx_config.get("redact", True) and not flags.get("no_redact"):
        from hey_cli.redact import redact_context
        level = ctx_config.get("redact_level", "basic")
        items = redact_context(items, level=level)

    # Exclusions
    exclude_patterns = list(flags.get("exclude", []))
    if flags.get("exclude_file"):
        from hey_cli.context import load_exclude_patterns
        try:
            exclude_patterns.extend(
                load_exclude_patterns(flags["exclude_file"])
            )
        except FileNotFoundError:
            print(
                f"Error: Exclude file not found: {flags['exclude_file']}",
                file=sys.stderr,
            )
            sys.exit(1)
    if exclude_patterns:
        from hey_cli.context import apply_exclusions
        items = apply_exclusions(items, exclude_patterns)

    return items


def _run_prompt(prompt, flags):
    config = load_config(CONFIG_PATH)
    if not config.get("api_key"):
        print(
            'Error: No API key configured. Run "hey config api" to set up.',
            file=sys.stderr,
        )
        sys.exit(1)

    items = _collect_and_process_context(config, flags)

    from hey_cli.context import format_context_message
    context_str = format_context_message(items)
    user_content = _build_user_message(prompt, context_str)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]

    from hey_cli.spinner import Spinner
    spinner = Spinner()
    spinner.start()

    try:
        from hey_cli.api import ask
        answer = ask(config, messages)
    except Exception as exc:
        spinner.stop()
        _handle_api_error(exc)
        return
    spinner.stop()

    if not answer:
        print(
            "Error: No response received. Try rephrasing your question.",
            file=sys.stderr,
        )
        sys.exit(1)

    from hey_cli.render import render
    print(render(answer))


def _build_user_message(prompt, context=None):
    if context:
        return f"Recent terminal context:\n{context}\n\nQuestion: {prompt}"
    return prompt


def _handle_api_error(exc):
    try:
        from openai import AuthenticationError, APIConnectionError, APIError
    except ImportError:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if isinstance(exc, AuthenticationError):
        print(
            'Error: Invalid API key. Run "hey config api" to update it.',
            file=sys.stderr,
        )
    elif isinstance(exc, APIConnectionError):
        print(
            "Error: Could not reach OpenAI API. Check your internet connection.",
            file=sys.stderr,
        )
    elif isinstance(exc, APIError):
        print(f"Error: OpenAI API error: {exc.message}", file=sys.stderr)
    else:
        print(f"Error: {exc}", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
