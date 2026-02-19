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
