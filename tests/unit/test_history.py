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


# --- T024: Tail reading ---


def test_read_last_50_from_100_lines(tmp_path):
    history_file = tmp_path / "history"
    lines = [f"command_{i}" for i in range(100)]
    history_file.write_text("\n".join(lines) + "\n")
    result = read_last_n_lines(str(history_file), n=50)
    assert len(result) == 50
    assert result[-1] == "command_99"
    assert result[0] == "command_50"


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
    assert result == ["cmd1", "cmd2", "cmd3"]


def test_zsh_timestamp_stripping(tmp_path):
    history_file = tmp_path / "history"
    content = ": 1234567890:0;ls -la\n: 1234567891:0;pwd\n: 1234567892:0;echo hello\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)
    assert "ls -la" in result
    assert "pwd" in result
    assert "echo hello" in result
    # No timestamp prefixes
    for line in result:
        assert not line.startswith(": ")
