import io
import json
import sys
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
    assert "hey config api" in captured.err


# --- Render integration tests ---


@patch("hey_cli.api.OpenAI")
def test_piped_output_no_ansi_codes(
    mock_openai_cls, monkeypatch, capsys, tmp_path
):
    """When stdout is piped, output MUST contain zero ANSI escape codes."""
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = "## Heading\n**bold** and `code`"
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({"api_key": "sk-test", "model": "gpt-4o"}, f)

    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
    # Simulate piped stdout (not a tty)
    monkeypatch.setattr("sys.stdout", io.StringIO())
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr("sys.argv", ["hey", "test"])

    from hey_cli.main import main
    main()

    output = sys.stdout.getvalue()
    assert "\x1b" not in output
    assert "Heading" in output
    assert "bold" in output


@patch("hey_cli.api.OpenAI")
def test_terminal_output_has_ansi_codes(
    mock_openai_cls, monkeypatch, capsys, tmp_path
):
    """When stdout is a terminal, Markdown MUST be rendered with ANSI codes."""
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = "## Heading\n**bold** text"
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({"api_key": "sk-test", "model": "gpt-4o"}, f)

    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr("sys.argv", ["hey", "test"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    assert "\x1b[1m" in captured.out  # bold ANSI code
    assert "Heading" in captured.out
    assert "##" not in captured.out


# --- T032: Integration tests for hey init, hey config api, hey config ---


class TestInitCommandE2E:
    """Integration tests for hey init shell hook installation."""

    def test_init_produces_output(self, monkeypatch, capsys, tmp_path):
        """hey init produces shell hook output on stderr."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        monkeypatch.setattr("sys.argv", ["hey", "init"])

        from hey_cli.main import main
        main()

        captured = capsys.readouterr()
        # Should output instructions about sourcing the shell config
        output = captured.out + captured.err
        assert "hey init" in output or "hook" in output.lower() or "zsh" in output.lower()

    def test_init_creates_sessions_dir(self, monkeypatch, capsys, tmp_path):
        """hey init creates the sessions directory."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        monkeypatch.setattr("sys.argv", ["hey", "init"])

        from hey_cli.main import main
        main()

        import os
        sessions_dir = os.path.join(str(tmp_path), ".config", "hey", "sessions")
        assert os.path.isdir(sessions_dir)


class TestConfigApiE2E:
    """Integration tests for hey config api command."""

    def test_config_api_interactive_flow(self, monkeypatch, capsys, tmp_path):
        """hey config api runs the interactive config flow."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)

        inputs = iter(["sk-test-key", "gpt-4o-mini"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
        monkeypatch.setattr("sys.argv", ["hey", "config", "api"])

        from hey_cli.main import main
        main()

        data = json.loads((tmp_path / "config.json").read_text())
        assert data["api_key"] == "sk-test-key"
        assert data["model"] == "gpt-4o-mini"

    def test_config_subcommand_list(self, monkeypatch, capsys, tmp_path):
        """hey config without subcommand lists available subcommands."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        monkeypatch.setattr("sys.argv", ["hey", "config"])

        from hey_cli.main import main
        main()

        captured = capsys.readouterr()
        output = captured.out + captured.err
        assert "api" in output
        assert "context" in output

    def test_set_config_shows_deprecation_error(self, monkeypatch, capsys, tmp_path):
        """hey set config shows an error suggesting hey config api."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        monkeypatch.setattr("sys.argv", ["hey", "set", "config"])

        from hey_cli.main import main
        with pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 1

        captured = capsys.readouterr()
        assert "hey config api" in captured.err
