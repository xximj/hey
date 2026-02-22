import json
from unittest.mock import MagicMock, patch


@patch("hey_cli.api.OpenAI")
def test_piped_stdin_used_as_context(mock_openai_cls, monkeypatch, capsys, tmp_path):
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = "That's a segfault."
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({"api_key": "sk-test", "model": "gpt-4o"}, f)

    # Simulate piped stdin
    fake_stdin = MagicMock()
    fake_stdin.isatty.return_value = False
    fake_stdin.read.return_value = "segfault at 0x0"
    monkeypatch.setattr("sys.stdin", fake_stdin)

    monkeypatch.setattr("sys.argv", ["hey", "explain", "this"])

    from hey_cli.main import main
    main()

    # Verify the API was called with context in the message
    call_args = client.chat.completions.create.call_args
    messages = call_args.kwargs["messages"]
    user_msg = messages[1]["content"]
    assert "segfault at 0x0" in user_msg
    assert "explain this" in user_msg


@patch("hey_cli.api.OpenAI")
def test_empty_piped_stdin_no_crash(mock_openai_cls, monkeypatch, capsys, tmp_path):
    client = MagicMock()
    mock_openai_cls.return_value = client
    choice = MagicMock()
    choice.message.content = "Hello!"
    completion = MagicMock()
    completion.choices = [choice]
    client.chat.completions.create.return_value = completion

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({"api_key": "sk-test", "model": "gpt-4o"}, f)

    # Simulate piped but empty stdin
    fake_stdin = MagicMock()
    fake_stdin.isatty.return_value = False
    fake_stdin.read.return_value = "   \n  "
    monkeypatch.setattr("sys.stdin", fake_stdin)

    monkeypatch.setattr("sys.argv", ["hey", "hello"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    assert "Hello!" in captured.out

    # Context should NOT appear (empty/whitespace stdin)
    call_args = client.chat.completions.create.call_args
    messages = call_args.kwargs["messages"]
    user_msg = messages[1]["content"]
    assert "Recent terminal context" not in user_msg


# --- T009: US1 — hey debug context tests ---


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_debug_context_outputs_pretty_json(
    mock_get_path, mock_read, monkeypatch, capsys, tmp_path
):
    """hey debug context outputs pretty-printed JSON to stdout."""
    mock_get_path.return_value = str(tmp_path / ".zsh_history")
    mock_read.return_value = [
        ("git status", "2026-02-22T10:30:00+00:00"),
        ("git diff", "2026-02-22T10:31:00+00:00"),
    ]

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({"model": "gpt-4o"}, f)  # No API key needed

    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
    monkeypatch.setattr("sys.argv", ["hey", "debug", "context"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["type"] == "history"
    assert data[0]["content"] == "git status"
    assert "time" in data[0]


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_debug_context_no_api_call(
    mock_get_path, mock_read, monkeypatch, capsys, tmp_path
):
    """hey debug context works without API key (no API call made)."""
    mock_get_path.return_value = str(tmp_path / ".zsh_history")
    mock_read.return_value = [("ls", None)]

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({}, f)  # No API key at all

    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
    monkeypatch.setattr("sys.argv", ["hey", "debug", "context"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert isinstance(data, list)


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_debug_context_piped_stdin(
    mock_get_path, mock_read, monkeypatch, capsys, tmp_path
):
    """Piped stdin appears as type stdin item in debug context."""
    mock_get_path.return_value = str(tmp_path / ".zsh_history")
    mock_read.return_value = []

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({}, f)

    fake_stdin = MagicMock()
    fake_stdin.isatty.return_value = False
    fake_stdin.read.return_value = "error: segfault"
    monkeypatch.setattr("sys.stdin", fake_stdin)
    monkeypatch.setattr("sys.argv", ["hey", "debug", "context"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert any(item["type"] == "stdin" for item in data)
    stdin_item = [i for i in data if i["type"] == "stdin"][0]
    assert stdin_item["content"] == "error: segfault"


# --- T010: US1 — --raw flag ---


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_debug_context_raw_minified(
    mock_get_path, mock_read, monkeypatch, capsys, tmp_path
):
    """hey debug context --raw outputs minified (single-line) JSON."""
    mock_get_path.return_value = str(tmp_path / ".zsh_history")
    mock_read.return_value = [
        ("git status", "2026-02-22T10:30:00+00:00"),
    ]

    config_path = str(tmp_path / "config.json")
    monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
    monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
    with open(config_path, "w") as f:
        json.dump({}, f)

    monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
    monkeypatch.setattr("sys.argv", ["hey", "debug", "context", "--raw"])

    from hey_cli.main import main
    main()

    captured = capsys.readouterr()
    output = captured.out.strip()
    # Minified: single line, no spaces after colons/commas
    assert "\n" not in output
    data = json.loads(output)
    assert isinstance(data, list)


# --- T031: Tests for --no-context flag (US4) ---


class TestNoContextFlag:
    """Tests for --no-context flag (FR-019)."""

    @patch("hey_cli.api.OpenAI")
    def test_no_context_sends_zero_items(
        self, mock_openai_cls, monkeypatch, capsys, tmp_path
    ):
        """With --no-context flag, _collect_and_process_context returns empty list."""
        client = MagicMock()
        mock_openai_cls.return_value = client
        choice = MagicMock()
        choice.message.content = "Hello!"
        completion = MagicMock()
        completion.choices = [choice]
        client.chat.completions.create.return_value = completion

        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        with open(config_path, "w") as f:
            json.dump({"api_key": "sk-test", "model": "gpt-4o"}, f)

        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr(
            "sys.argv", ["hey", "--no-context", "what is python"]
        )

        from hey_cli.main import main
        main()

        # The API should be called with no context in the user message
        call_args = client.chat.completions.create.call_args
        messages = call_args.kwargs["messages"]
        user_msg = messages[1]["content"]
        # With no context, the user message should NOT contain "Recent terminal context"
        assert "Recent terminal context" not in user_msg
        # The prompt should still be there
        assert "what is python" in user_msg

    @patch("hey_cli.context.read_last_n_lines")
    @patch("hey_cli.context.get_history_path")
    def test_no_context_skips_collection(
        self, mock_get_path, mock_read, monkeypatch, capsys, tmp_path
    ):
        """With --no-context, collect_context is never called."""
        mock_get_path.return_value = str(tmp_path / ".zsh_history")
        mock_read.return_value = [
            ("git status", "2026-02-22T10:30:00+00:00"),
        ]

        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        with open(config_path, "w") as f:
            json.dump({"model": "gpt-4o"}, f)  # No API key needed

        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr(
            "sys.argv", ["hey", "debug", "context", "--no-context"]
        )

        from hey_cli.main import main
        main()

        # collect_context should never be called (skipped entirely)
        mock_read.assert_not_called()

        # Output should be an empty JSON array
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data == []


# --- T027: US6 — Config rename command routing tests ---


class TestConfigApiRouting:
    """Tests for hey config api routing (replaces hey set config)."""

    def test_config_api_routes_to_run_config(self, monkeypatch, tmp_path, capsys):
        """'hey config api' should route to run_config()."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)

        inputs = iter(["sk-test123", "gpt-4o"])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr("sys.argv", ["hey", "config", "api"])

        from hey_cli.main import main
        main()

        # Should have saved config
        import json as _json
        data = _json.loads((tmp_path / "config.json").read_text())
        assert data["api_key"] == "sk-test123"

    def test_set_config_prints_error(self, monkeypatch, tmp_path, capsys):
        """'hey set config' should print error to stderr and exit 1."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr("sys.argv", ["hey", "set", "config"])

        import sys as _sys
        from hey_cli.main import main
        try:
            main()
            assert False, "Should have called sys.exit"
        except SystemExit as e:
            assert e.code == 1

        captured = capsys.readouterr()
        assert "hey config api" in captured.err

    def test_config_alone_prints_subcommands(self, monkeypatch, tmp_path, capsys):
        """'hey config' alone should list available subcommands."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr("sys.argv", ["hey", "config"])

        from hey_cli.main import main
        main()

        captured = capsys.readouterr()
        output = captured.out + captured.err
        assert "api" in output
        assert "context" in output

    def test_config_context_still_works(self, monkeypatch, tmp_path, capsys):
        """'hey config context' should still route to run_context_config."""
        config_path = str(tmp_path / "config.json")
        monkeypatch.setattr("hey_cli.config.DEFAULT_CONFIG_PATH", config_path)
        monkeypatch.setattr("hey_cli.main.CONFIG_PATH", config_path)
        with open(config_path, "w") as f:
            json.dump({"context": {"history_limit": 20, "mode": "auto", "redact": True, "redact_level": "basic"}}, f)

        inputs = iter(["", "", "", ""])
        monkeypatch.setattr("builtins.input", lambda prompt="": next(inputs))
        monkeypatch.setattr("sys.stdin", MagicMock(isatty=lambda: True))
        monkeypatch.setattr("sys.argv", ["hey", "config", "context"])

        from hey_cli.main import main
        main()

        # Should not crash and config should remain valid
        data = json.loads((tmp_path / "config.json").read_text())
        assert "context" in data
