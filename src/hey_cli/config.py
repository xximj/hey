import json
import os

DEFAULT_CONFIG_PATH = os.path.expanduser("~/.config/hey/config.json")


def load_config(path=None):
    path = path or DEFAULT_CONFIG_PATH
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_config(config, path=None):
    path = path or DEFAULT_CONFIG_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(config, f, indent=2)
        f.write("\n")


def _mask_key(key):
    if len(key) <= 8:
        return "****"
    return key[:3] + "..." + key[-4:]


def run_config(path=None):
    import sys
    path = path or DEFAULT_CONFIG_PATH
    current = load_config(path)

    current_key = current.get("api_key", "")
    current_model = current.get("model", "gpt-4o")

    if current_key:
        key_prompt = f"API Key [current: {_mask_key(current_key)}]: "
    else:
        key_prompt = "API Key: "

    model_prompt = f"Model [current: {current_model}]: "

    new_key = input(key_prompt).strip()
    new_model = input(model_prompt).strip()

    config = {
        "api_key": new_key if new_key else current_key,
        "model": new_model if new_model else current_model,
    }

    save_config(config, path)
    print(f"Config saved to {path}", file=sys.stderr)


_VALID_MODES = ("auto", "history", "stdin")
_VALID_REDACT_LEVELS = ("basic", "aggressive")

_CTX_DEFAULTS = {
    "history_limit": 20,
    "mode": "auto",
    "redact": True,
    "redact_level": "basic",
}


def _prompt_int(label, current, lo=1, hi=500):
    """Prompt for an integer in [lo, hi]. Empty input keeps current value."""
    while True:
        raw = input(f"{label} [{current}]: ").strip()
        if not raw:
            return current
        try:
            val = int(raw)
        except ValueError:
            print(f"  Invalid: enter a number between {lo} and {hi}.")
            continue
        if val < lo or val > hi:
            print(f"  Invalid: must be between {lo} and {hi}.")
            continue
        return val


def _prompt_choice(label, current, choices):
    """Prompt for one of the allowed choices. Empty input keeps current."""
    opts = "/".join(choices)
    while True:
        raw = input(f"{label} ({opts}) [{current}]: ").strip()
        if not raw:
            return current
        if raw in choices:
            return raw
        print(f"  Invalid: choose one of {opts}.")


def _prompt_bool(label, current):
    """Prompt for true/false. Empty input keeps current."""
    while True:
        raw = input(f"{label} (true/false) [{current}]: ").strip().lower()
        if not raw:
            return current
        if raw in ("true", "t", "yes", "y", "1"):
            return True
        if raw in ("false", "f", "no", "n", "0"):
            return False
        print("  Invalid: enter true or false.")


def run_context_config(path=None):
    """Interactive context configuration for hey CLI."""
    import sys
    path = path or DEFAULT_CONFIG_PATH
    config = load_config(path)
    ctx = config.get("context", {})

    history_limit = ctx.get("history_limit", _CTX_DEFAULTS["history_limit"])
    mode = ctx.get("mode", _CTX_DEFAULTS["mode"])
    redact = ctx.get("redact", _CTX_DEFAULTS["redact"])
    redact_level = ctx.get("redact_level", _CTX_DEFAULTS["redact_level"])

    history_limit = _prompt_int("History limit", history_limit)
    mode = _prompt_choice("Mode", mode, _VALID_MODES)
    redact = _prompt_bool("Redact secrets", redact)
    redact_level = _prompt_choice("Redact level", redact_level, _VALID_REDACT_LEVELS)

    config["context"] = {
        "history_limit": history_limit,
        "mode": mode,
        "redact": redact,
        "redact_level": redact_level,
    }
    save_config(config, path)
    print(f"Context config saved to {path}", file=sys.stderr)
