import re

from hey_cli.history import get_history_path, read_last_n_lines
from hey_cli.timestamp import short_ts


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
    # Timestamps should be short-format strings, not None
    for cmd, ts in result:
        assert not cmd.startswith(": ")
        assert ts is not None
        # Short format: YY-MM-DD-HH:MM:SS
        assert re.match(r"^\d{2}-\d{2}-\d{2}-\d{2}:\d{2}:\d{2}$", ts)


# --- T004: Timestamp parsing (zsh extended history, bash #epoch) ---


def test_zsh_extended_history_returns_tuples(tmp_path):
    """Zsh `: epoch:duration;cmd` lines produce (command, short_ts_string) tuples."""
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
    assert ts == short_ts(1234567890)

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
    """Mix of timestamped and plain lines: timestamped get short format, plain get None."""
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
    assert ts1 == short_ts(1234567890)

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
    assert ts1 == short_ts(1234567890)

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


def test_timestamp_is_short_format(tmp_path):
    """Timestamp strings match short format YY-MM-DD-HH:MM:SS."""
    history_file = tmp_path / "history"
    content = ": 1234567890:0;ls -la\n"
    history_file.write_text(content)
    result = read_last_n_lines(str(history_file), n=50)

    assert len(result) == 1
    cmd, ts = result[0]
    assert cmd == "ls -la"
    assert ts is not None

    # Verify short format: YY-MM-DD-HH:MM:SS
    short_pattern = re.compile(r"^\d{2}-\d{2}-\d{2}-\d{2}:\d{2}:\d{2}$")
    assert short_pattern.match(ts), f"Timestamp '{ts}' is not short format"

    # Verify the actual value matches short_ts
    assert ts == short_ts(1234567890)


# --- T011: Tests for JSONL session reading (US2) ---

import json
import os

from hey_cli.history import read_session, get_active_session_id


def _write_jsonl(path, entries):
    """Helper: write a list of dicts as JSONL to path."""
    with open(path, "w") as f:
        for entry in entries:
            f.write(json.dumps(entry) + "\n")


class TestReadSession:
    """Tests for read_session(session_id, limit)."""

    def test_valid_jsonl_returns_entries_in_reverse_order(self, tmp_path, monkeypatch):
        """read_session returns entries in reverse chronological order (newest first)."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        session_id = "test-session-123"
        jsonl_file = sessions_dir / f"{session_id}.jsonl"

        entries = [
            {"cmd": "ls", "ts": "26-02-22-15:55:00", "exit": 0, "cwd": "/tmp", "duration": 1},
            {"cmd": "pwd", "ts": "26-02-22-15:55:30", "exit": 0, "cwd": "/tmp", "duration": 0},
            {"cmd": "cat foo", "ts": "26-02-22-15:56:00", "exit": 1, "cwd": "/tmp", "duration": 2},
        ]
        _write_jsonl(str(jsonl_file), entries)

        monkeypatch.setenv("HOME", str(tmp_path))
        result = read_session(session_id)

        assert len(result) == 3
        # Newest first
        assert result[0]["cmd"] == "cat foo"
        assert result[1]["cmd"] == "pwd"
        assert result[2]["cmd"] == "ls"

    def test_limit_parameter(self, tmp_path, monkeypatch):
        """read_session with limit=2 returns only the last 2 entries."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        session_id = "test-session-limit"
        jsonl_file = sessions_dir / f"{session_id}.jsonl"

        entries = [
            {"cmd": f"cmd_{i}", "ts": f"26-02-22-15:{i:02d}:00", "exit": 0, "cwd": "/", "duration": 0}
            for i in range(10)
        ]
        _write_jsonl(str(jsonl_file), entries)

        monkeypatch.setenv("HOME", str(tmp_path))
        result = read_session(session_id, limit=2)

        assert len(result) == 2
        # Should be the last 2, newest first
        assert result[0]["cmd"] == "cmd_9"
        assert result[1]["cmd"] == "cmd_8"

    def test_missing_file_returns_empty(self, tmp_path, monkeypatch):
        """read_session with nonexistent session file returns empty list."""
        monkeypatch.setenv("HOME", str(tmp_path))
        result = read_session("nonexistent-session")
        assert result == []

    def test_malformed_lines_skipped(self, tmp_path, monkeypatch):
        """Malformed JSON lines are skipped gracefully."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        session_id = "test-session-malformed"
        jsonl_file = sessions_dir / f"{session_id}.jsonl"

        with open(str(jsonl_file), "w") as f:
            f.write('{"cmd":"ls","ts":"26-02-22-15:55:00","exit":0,"cwd":"/","duration":1}\n')
            f.write("not valid json\n")
            f.write('{"cmd":"pwd","ts":"26-02-22-15:56:00","exit":0,"cwd":"/","duration":0}\n')

        monkeypatch.setenv("HOME", str(tmp_path))
        result = read_session(session_id)

        assert len(result) == 2
        assert result[0]["cmd"] == "pwd"
        assert result[1]["cmd"] == "ls"

    def test_entries_include_stdout_stderr(self, tmp_path, monkeypatch):
        """Entries with stdout/stderr fields are preserved."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        session_id = "test-session-output"
        jsonl_file = sessions_dir / f"{session_id}.jsonl"

        entries = [
            {
                "cmd": "pip install foo",
                "ts": "26-02-22-15:55:00",
                "exit": 1,
                "cwd": "/tmp",
                "duration": 3,
                "stdout": "Collecting foo...",
                "stderr": "ERROR: No matching distribution",
            },
        ]
        _write_jsonl(str(jsonl_file), entries)

        monkeypatch.setenv("HOME", str(tmp_path))
        result = read_session(session_id)

        assert len(result) == 1
        assert result[0]["stdout"] == "Collecting foo..."
        assert result[0]["stderr"] == "ERROR: No matching distribution"


class TestGetActiveSessionId:
    """Tests for get_active_session_id()."""

    def test_reads_hey_session_id_env_var(self, monkeypatch):
        """Returns the value of HEY_SESSION_ID env var."""
        monkeypatch.setenv("HEY_SESSION_ID", "abc-123-def")
        assert get_active_session_id() == "abc-123-def"

    def test_returns_none_when_env_var_unset(self, monkeypatch):
        """Returns None when HEY_SESSION_ID is not set."""
        monkeypatch.delenv("HEY_SESSION_ID", raising=False)
        assert get_active_session_id() is None


# --- T018: Tests for session isolation (US3) ---


class TestSessionIsolation:
    """Tests verifying different session IDs produce different entries."""

    def test_different_sessions_return_different_entries(self, tmp_path, monkeypatch):
        """read_session with different session IDs returns different entries."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Session A
        a_file = sessions_dir / "session-aaa.jsonl"
        _write_jsonl(str(a_file), [
            {"cmd": "git status", "ts": "26-02-22-15:00:00", "exit": 0, "cwd": "/a", "duration": 1},
        ])

        # Session B
        b_file = sessions_dir / "session-bbb.jsonl"
        _write_jsonl(str(b_file), [
            {"cmd": "npm test", "ts": "26-02-22-15:00:00", "exit": 1, "cwd": "/b", "duration": 5},
        ])

        result_a = read_session("session-aaa")
        result_b = read_session("session-bbb")

        assert len(result_a) == 1
        assert result_a[0]["cmd"] == "git status"
        assert len(result_b) == 1
        assert result_b[0]["cmd"] == "npm test"

    def test_read_session_only_reads_specified_file(self, tmp_path, monkeypatch):
        """read_session does not read other session files."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Create two sessions with different entries
        _write_jsonl(str(sessions_dir / "session-x.jsonl"), [
            {"cmd": "cmd_x", "ts": "26-02-22-15:00:00", "exit": 0, "cwd": "/", "duration": 0},
        ])
        _write_jsonl(str(sessions_dir / "session-y.jsonl"), [
            {"cmd": "cmd_y", "ts": "26-02-22-15:00:00", "exit": 0, "cwd": "/", "duration": 0},
        ])

        result = read_session("session-x")
        cmds = [e["cmd"] for e in result]
        assert "cmd_x" in cmds
        assert "cmd_y" not in cmds
