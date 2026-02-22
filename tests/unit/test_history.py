import re

from hey_cli.history import get_history_path, read_last_n_lines


# --- T023: Shell detection ---


def test_zsh_detection(monkeypatch):
    monkeypatch.setenv("SHELL", "/bin/zsh")
    path = get_history_path()
    assert path is not None
    assert path.endswith(".zsh_history")


def test_bash_detection(monkeypatch):
    monkeypatch.setenv("SHELL", "/bin/bash")
    path = get_history_path()
    assert path is not None
    assert path.endswith(".bash_history")


def test_unknown_shell(monkeypatch):
    monkeypatch.setenv("SHELL", "/bin/fish")
    path = get_history_path()
    assert path is None


def test_no_shell_env(monkeypatch):
    monkeypatch.delenv("SHELL", raising=False)
    path = get_history_path()
    assert path is None


# --- T024: Tail reading (updated to expect tuples) ---


def test_read_last_50_from_100_lines(tmp_path):
    history_file = tmp_path / "history"
    lines = [f"command_{i}" for i in range(100)]
    history_file.write_text("\n".join(lines) + "\n")
    result = read_last_n_lines(str(history_file), n=50)
    assert len(result) == 50
    assert result[-1] == ("command_99", None)
    assert result[0] == ("command_50", None)


def test_read_empty_file(tmp_path):
    history_file = tmp_path / "history"
    history_file.write_text("")
    result = read_last_n_lines(str(history_file))
    assert result == []


def test_read_missing_file():
    result = read_last_n_lines("/nonexistent/path/history")
    assert result == []


def test_read_fewer_lines_than_n(tmp_path):
    history_file = tmp_path / "history"
    history_file.write_text("cmd1\ncmd2\ncmd3\n")
    result = read_last_n_lines(str(history_file), n=50)
    assert result == [("cmd1", None), ("cmd2", None), ("cmd3", None)]


def test_zsh_timestamp_stripping(tmp_path):
    history_file = tmp_path / "history"
    content = ": 1234567890:0;ls -la\n: 1234567891:0;pwd\n: 1234567892:0;echo hello\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)
    commands = [cmd for cmd, _ts in result]
    assert "ls -la" in commands
    assert "pwd" in commands
    assert "echo hello" in commands
    # Timestamps should be ISO-8601 strings, not None
    for cmd, ts in result:
        assert not cmd.startswith(": ")
        assert ts is not None
        assert "2009-02-13" in ts


# --- T004: Timestamp parsing (zsh extended history, bash #epoch) ---


def test_zsh_extended_history_returns_tuples(tmp_path):
    """Zsh `: epoch:duration;cmd` lines produce (command, iso8601_string) tuples."""
    history_file = tmp_path / "history"
    content = (
        ": 1234567890:0;ls -la\n"
        ": 1234567891:0;pwd\n"
        ": 1234567892:0;echo hello\n"
    )
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 3
    # Each entry is a tuple
    for item in result:
        assert isinstance(item, tuple)
        assert len(item) == 2

    cmd, ts = result[0]
    assert cmd == "ls -la"
    assert ts is not None
    # epoch 1234567890 -> 2009-02-13T23:31:30+00:00
    assert "2009-02-13" in ts
    assert "23:31:30" in ts

    cmd2, ts2 = result[1]
    assert cmd2 == "pwd"
    assert ts2 is not None

    cmd3, ts3 = result[2]
    assert cmd3 == "echo hello"
    assert ts3 is not None


def test_zsh_without_timestamps_returns_none(tmp_path):
    """Plain commands (no `: epoch:` prefix) produce (command, None) tuples."""
    history_file = tmp_path / "history"
    content = "ls -la\npwd\necho hello\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 3
    for cmd, ts in result:
        assert ts is None
    assert result[0] == ("ls -la", None)
    assert result[1] == ("pwd", None)
    assert result[2] == ("echo hello", None)


def test_zsh_mixed_timestamps(tmp_path):
    """Mix of timestamped and plain lines: timestamped get ISO-8601, plain get None."""
    history_file = tmp_path / "history"
    content = (
        ": 1234567890:0;ls -la\n"
        "plain_command\n"
        ": 1234567892:0;echo hello\n"
    )
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 3

    cmd1, ts1 = result[0]
    assert cmd1 == "ls -la"
    assert ts1 is not None
    assert "2009-02-13" in ts1

    cmd2, ts2 = result[1]
    assert cmd2 == "plain_command"
    assert ts2 is None

    cmd3, ts3 = result[2]
    assert cmd3 == "echo hello"
    assert ts3 is not None


def test_bash_epoch_parsing(tmp_path):
    """Bash history: `#epoch` line followed by command line produces correct timestamps."""
    history_file = tmp_path / "history"
    content = (
        "#1234567890\n"
        "ls -la\n"
        "#1234567891\n"
        "pwd\n"
        "#1234567892\n"
        "echo hello\n"
    )
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 3

    cmd1, ts1 = result[0]
    assert cmd1 == "ls -la"
    assert ts1 is not None
    # epoch 1234567890 -> 2009-02-13T23:31:30+00:00
    assert "2009-02-13" in ts1
    assert "23:31:30" in ts1

    cmd2, ts2 = result[1]
    assert cmd2 == "pwd"
    assert ts2 is not None

    cmd3, ts3 = result[2]
    assert cmd3 == "echo hello"
    assert ts3 is not None


def test_bash_without_timestamps(tmp_path):
    """Plain bash file with no #epoch lines: all timestamps are None."""
    history_file = tmp_path / "history"
    content = "ls -la\npwd\necho hello\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 3
    for cmd, ts in result:
        assert ts is None
    assert result[0] == ("ls -la", None)
    assert result[1] == ("pwd", None)
    assert result[2] == ("echo hello", None)


def test_return_type_is_list_of_tuples(tmp_path):
    """Result is a list and each element is a tuple of (str, str|None)."""
    history_file = tmp_path / "history"
    content = ": 1234567890:0;ls\nplain_cmd\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert isinstance(result, list)
    for item in result:
        assert isinstance(item, tuple)
        assert len(item) == 2
        cmd, ts = item
        assert isinstance(cmd, str)
        assert ts is None or isinstance(ts, str)


def test_timestamp_is_iso8601_utc(tmp_path):
    """Timestamp strings match ISO-8601 format and are in UTC."""
    history_file = tmp_path / "history"
    # Use a known epoch: 1234567890 -> 2009-02-13T23:31:30+00:00
    content = ": 1234567890:0;ls -la\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 1
    cmd, ts = result[0]
    assert cmd == "ls -la"
    assert ts is not None

    # Verify ISO-8601 format: YYYY-MM-DDTHH:MM:SS+00:00 (or ending in Z)
    iso8601_pattern = re.compile(
        r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\+00:00|Z)$"
    )
    assert iso8601_pattern.match(ts), f"Timestamp '{ts}' is not ISO-8601 UTC"

    # Verify the actual value for epoch 1234567890
    assert ts.startswith("2009-02-13T23:31:30")
