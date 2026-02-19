import json
from unittest.mock import MagicMock, patch
import pytest


def _run_main(args, monkeypatch, config=None, config_path=None):
    """Helper to invoke main() with given args and optional config."""
    monkeypatch.setattr("sys.argv", ["hey"] + args)

    if config_path and config:
        import os
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, "w") as f:
            json.dump(config, f)

    from hey_cli.main import main
    return main


# --- US1: Core prompt flow ---

@patch("hey_cli.api.OpenAI")
def test_prompt_flow_prints_answer_to_stdout(
    mock_openai_cls, monkeypatch, capsys, tmp_path
):
    # Setup mock
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = "The answer is 42."
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    # Config
    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    json_data = {"api_key": "sk-test123", "model": "gpt-4o"}
    import os
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(json_data, f)

    # Make stdin look like a terminal (not piped)
    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))

    monkeypatch.setattr("sys.argv", ["hey", "what", "is", "2+2"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    assert "The answer is 42." in captured.out
    # Spinner output goes to stderr, not stdout
    assert "Thinking" not in captured.out


def test_missing_config_shows_error(monkeypatch, capsys, tmp_path):
    config_path = str(tmp_path / "nonexistent" / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    monkeypatch.setattr("sys.argv", ["hey", "hello"])
    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))

    from hey_cli.main import main
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 1

    captured = capsys.readouterr()
    assert "hey set config" in captured.err
