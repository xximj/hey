import sys

from hey_cli.config import DEFAULT_CONFIG_PATH, load_config

CONFIG_PATH = DEFAULT_CONFIG_PATH

SYSTEM_PROMPT = (
    "You are a concise terminal assistant. "
    "Answer questions helpfully and briefly. "
    "When suggesting commands, prefer the user's detected shell."
)


def main():
    args = sys.argv[1:]

    if not args:
        print("Usage: hey <prompt...>\n       hey set config", file=sys.stderr)
        sys.exit(1)

    if args[0] == "set" and len(args) >= 2 and args[1] == "config":
        from hey_cli.config import run_config
        run_config()
        return

    prompt = " ".join(args)
    _run_prompt(prompt)


def _run_prompt(prompt):
    config = load_config(CONFIG_PATH)
    if not config.get("api_key"):
        print(
            'Error: No API key configured. Run "hey set config" to set up.',
            file=sys.stderr,
        )
        sys.exit(1)

    # Detect context: piped stdin takes priority, else shell history
    context = None
    if not sys.stdin.isatty():
        piped = sys.stdin.read()
        if piped and piped.strip():
            context = piped.strip()
    else:
        from hey_cli.history import get_history_path, read_last_n_lines
        history_path = get_history_path()
        if history_path:
            lines = read_last_n_lines(history_path, n=50)
            if lines:
                context = "\n".join(lines)

    # Build user message with optional context
    user_content = _build_user_message(prompt, context)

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
            'Error: Invalid API key. Run "hey set config" to update it.',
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
