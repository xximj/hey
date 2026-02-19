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
