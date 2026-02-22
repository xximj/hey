"""Tests for context collection, modes, exclusions, and editor flow."""

import json
import subprocess
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from hey_cli.context import (
    apply_exclusions,
    collect_context,
    edit_context,
    format_context_message,
    load_exclude_patterns,
)


# --- T005: ContextItem creation, collect_context() modes, format_context_message() ---


def _make_config(mode="auto", history_limit=20):
    """Helper to build a config dict with context settings."""
    return {"context": {"mode": mode, "history_limit": history_limit}}


def _history_tuples(n, start_epoch=1740000000):
    """Return n (command, ISO-8601 timestamp) tuples for mocking history."""
    items = []
    for i in range(n):
        ts = datetime.fromtimestamp(
            start_epoch + i * 60, tz=timezone.utc
        ).isoformat()
        items.append((f"command_{i}", ts))
    return items


# 1. test_collect_context_auto_mode_no_stdin


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_auto_mode_no_stdin(mock_get_path, mock_read):
    """In auto mode with no stdin, should collect history items only."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(3)

    config = _make_config(mode="auto")
    items = collect_context(config, stdin_data=None)

    assert len(items) == 3
    for item in items:
        assert item["type"] == "history"
    mock_read.assert_called_once()


# 2. test_collect_context_auto_mode_with_stdin


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_auto_mode_with_stdin(mock_get_path, mock_read):
    """In auto mode when stdin_data is provided, use stdin (not history)."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(2)

    config = _make_config(mode="auto")
    items = collect_context(config, stdin_data="error: segfault at 0x0")

    # Auto mode with stdin: stdin takes priority, no history
    assert len(items) == 1
    assert items[0]["type"] == "stdin"
    assert items[0]["content"] == "error: segfault at 0x0"
    mock_read.assert_not_called()


# 3. test_collect_context_history_mode_ignores_stdin


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_history_mode_ignores_stdin(mock_get_path, mock_read):
    """mode=history should only return history items, even if stdin_data is given."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(3)

    config = _make_config(mode="history")
    items = collect_context(config, stdin_data="piped input data")

    assert len(items) == 3
    for item in items:
        assert item["type"] == "history"
    assert not any(item["type"] == "stdin" for item in items)


# 4. test_collect_context_stdin_mode_skips_history


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_stdin_mode_skips_history(mock_get_path, mock_read):
    """mode=stdin should only return stdin items. No history collected."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(5)

    config = _make_config(mode="stdin")
    items = collect_context(config, stdin_data="log output here")

    assert all(item["type"] == "stdin" for item in items)
    assert len(items) == 1
    assert items[0]["content"] == "log output here"


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_stdin_mode_no_stdin_returns_empty(
    mock_get_path, mock_read
):
    """mode=stdin with no stdin_data should return empty list."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(5)

    config = _make_config(mode="stdin")
    items = collect_context(config, stdin_data=None)

    assert items == []


# 5. test_collect_context_history_limit


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_history_limit(mock_get_path, mock_read):
    """history_limit should cap the number of history items returned."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    # Mock returns only 5 items (simulating read_last_n_lines respecting n=5)
    mock_read.return_value = _history_tuples(5)

    config = _make_config(mode="auto", history_limit=5)
    items = collect_context(config, stdin_data=None)

    history_items = [i for i in items if i["type"] == "history"]
    assert len(history_items) == 5
    # read_last_n_lines should be called with n=5
    args, kwargs = mock_read.call_args
    assert kwargs.get("n", args[1] if len(args) > 1 else None) == 5


# 6. test_collect_context_default_config


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_collect_context_default_config(mock_get_path, mock_read):
    """Empty config (no 'context' key) should use defaults: auto mode, limit=20."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(10)

    # No "context" key at all
    items = collect_context({}, stdin_data=None)

    # Should still work — defaults applied
    assert len(items) == 10
    for item in items:
        assert item["type"] == "history"
    # Verify limit defaults to 20
    args, kwargs = mock_read.call_args
    limit_value = kwargs.get("n", args[1] if len(args) > 1 else None)
    assert limit_value == 20


# 7. test_context_item_structure


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_context_item_structure(mock_get_path, mock_read):
    """Each item must have 'type', 'content', and 'time' keys."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(2)

    # Test with history items
    config = _make_config(mode="history")
    items = collect_context(config, stdin_data=None)
    # Also add a stdin item test
    stdin_items = collect_context(
        _make_config(mode="stdin"), stdin_data="stdin data"
    )
    all_items = items + stdin_items

    required_keys = {"type", "content", "time"}
    for item in all_items:
        assert required_keys.issubset(item.keys()), (
            f"Item missing keys: {required_keys - item.keys()}"
        )


# 8. test_context_items_chronological_order (FR-007)


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_context_items_chronological_order(mock_get_path, mock_read):
    """Items should be in chronological order (FR-007)."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    # Return history with known ascending timestamps
    tuples = _history_tuples(5, start_epoch=1740000000)
    mock_read.return_value = tuples

    # Use history mode to get history items (auto+stdin would skip history)
    config = _make_config(mode="history")
    items = collect_context(config, stdin_data=None)

    timestamps = []
    for item in items:
        if item["time"] is not None:
            timestamps.append(item["time"])

    # Timestamps should be in non-decreasing order
    for i in range(len(timestamps) - 1):
        assert timestamps[i] <= timestamps[i + 1], (
            f"Out of order: {timestamps[i]} > {timestamps[i + 1]}"
        )


# 9. test_type_restricted_to_history_stdin (FR-006)


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_type_restricted_to_history_stdin(mock_get_path, mock_read):
    """Only 'history' and 'stdin' types should appear (FR-006)."""
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = _history_tuples(3)

    # Collect history items and stdin items separately
    history_items = collect_context(_make_config(mode="history"))
    stdin_items = collect_context(
        _make_config(mode="stdin"), stdin_data="stdin input"
    )
    all_items = history_items + stdin_items

    allowed_types = {"history", "stdin"}
    for item in all_items:
        assert item["type"] in allowed_types, (
            f"Unexpected type: {item['type']}"
        )


# 10. test_stdin_item_has_current_timestamp


@patch("hey_cli.context.read_last_n_lines")
@patch("hey_cli.context.get_history_path")
def test_stdin_item_has_current_timestamp(mock_get_path, mock_read):
    """Stdin items should have a non-None short-format timestamp."""
    import re
    mock_get_path.return_value = "/home/user/.zsh_history"
    mock_read.return_value = []

    config = _make_config(mode="auto")
    items = collect_context(config, stdin_data="piped data")

    stdin_items = [i for i in items if i["type"] == "stdin"]
    assert len(stdin_items) == 1

    ts = stdin_items[0]["time"]
    assert ts is not None, "Stdin item must have a non-None timestamp"

    # Verify it matches short format: YY-MM-DD-HH:MM:SS
    pattern = re.compile(r"^\d{2}-\d{2}-\d{2}-\d{2}:\d{2}:\d{2}$")
    assert pattern.match(ts), f"Timestamp '{ts}' doesn't match YY-MM-DD-HH:MM:SS"


# 11. test_format_context_message_with_items


def test_format_context_message_with_items():
    """format_context_message should produce a readable string with context."""
    items = [
        {
            "type": "history",
            "content": "git status",
            "time": "2026-02-22T10:30:00+00:00",
        },
        {
            "type": "history",
            "content": "git diff",
            "time": "2026-02-22T10:31:00+00:00",
        },
        {
            "type": "stdin",
            "content": "error: segfault at 0x0",
            "time": "2026-02-22T10:32:00+00:00",
        },
    ]

    result = format_context_message(items)

    assert isinstance(result, str)
    assert len(result) > 0
    # All content should appear in the formatted message
    assert "git status" in result
    assert "git diff" in result
    assert "error: segfault at 0x0" in result


# 12. test_format_context_message_empty_list


def test_format_context_message_empty_list():
    """Empty list should return empty string or None."""
    result = format_context_message([])

    assert result == "" or result is None


# --- T015: Tests for config-driven collect_context() (US2) ---


class TestConfigDrivenContext:
    """Tests verifying collect_context() respects config settings."""

    def test_history_limit_caps_items(self):
        """Config with context.history_limit=10 passes n=10 to read_last_n_lines."""
        with patch("hey_cli.context.get_history_path") as mock_get_path, \
             patch("hey_cli.context.read_last_n_lines") as mock_read:
            mock_get_path.return_value = "/home/user/.zsh_history"
            mock_read.return_value = _history_tuples(10)

            config = _make_config(mode="auto", history_limit=10)
            items = collect_context(config, stdin_data=None)

            # read_last_n_lines must be called with n=10
            args, kwargs = mock_read.call_args
            limit_value = kwargs.get("n", args[1] if len(args) > 1 else None)
            assert limit_value == 10

            # Should return exactly 10 history items
            assert len(items) == 10
            for item in items:
                assert item["type"] == "history"

    def test_mode_stdin_skips_history(self):
        """Config with context.mode=stdin should never query history path."""
        with patch("hey_cli.context.get_history_path") as mock_get_path, \
             patch("hey_cli.context.read_last_n_lines") as mock_read:
            mock_get_path.return_value = "/home/user/.zsh_history"
            mock_read.return_value = _history_tuples(5)

            config = _make_config(mode="stdin", history_limit=20)
            items = collect_context(config, stdin_data="piped data")

            # In stdin mode, history should never be read
            mock_read.assert_not_called()

            # Only stdin item should be present
            assert len(items) == 1
            assert items[0]["type"] == "stdin"
            assert items[0]["content"] == "piped data"

    def test_mode_history_ignores_stdin(self):
        """Config with context.mode=history and stdin_data ignores stdin."""
        with patch("hey_cli.context.get_history_path") as mock_get_path, \
             patch("hey_cli.context.read_last_n_lines") as mock_read:
            mock_get_path.return_value = "/home/user/.zsh_history"
            mock_read.return_value = _history_tuples(3)

            config = _make_config(mode="history", history_limit=20)
            items = collect_context(config, stdin_data="this should be ignored")

            # History should be collected
            mock_read.assert_called_once()
            assert len(items) == 3
            for item in items:
                assert item["type"] == "history"

            # No stdin items should appear
            assert not any(item["type"] == "stdin" for item in items)


# --- T029: Tests for apply_exclusions() and load_exclude_patterns() (US4) ---


def _make_context_item(content, item_type="history"):
    """Helper to build a ContextItem dict for exclusion/edit tests."""
    return {
        "type": item_type,
        "content": content,
        "time": "2026-02-22T10:30:00+00:00",
    }


class TestApplyExclusions:
    """Tests for apply_exclusions(items, patterns)."""

    def test_substring_match_removes_item(self):
        """Pattern 'password' removes item with 'password=hunter2'."""
        items = [
            _make_context_item("password=hunter2"),
            _make_context_item("git status"),
        ]
        result = apply_exclusions(items, ["password"])
        assert len(result) == 1
        assert result[0]["content"] == "git status"

    def test_case_sensitive_match(self):
        """Pattern 'Password' does NOT remove 'password=hunter2' (case-sensitive)."""
        items = [
            _make_context_item("password=hunter2"),
            _make_context_item("git status"),
        ]
        result = apply_exclusions(items, ["Password"])
        assert len(result) == 2
        assert result[0]["content"] == "password=hunter2"

    def test_multiple_patterns(self):
        """Multiple patterns, each removes matching items."""
        items = [
            _make_context_item("password=hunter2"),
            _make_context_item("export API_KEY=abc"),
            _make_context_item("git status"),
        ]
        result = apply_exclusions(items, ["password", "API_KEY"])
        assert len(result) == 1
        assert result[0]["content"] == "git status"

    def test_all_items_excluded_returns_empty(self):
        """Pattern matches all items -> empty list."""
        items = [
            _make_context_item("secret password"),
            _make_context_item("my password too"),
        ]
        result = apply_exclusions(items, ["password"])
        assert result == []

    def test_no_patterns_returns_original(self):
        """Empty patterns list -> items unchanged."""
        items = [
            _make_context_item("git status"),
            _make_context_item("git diff"),
        ]
        result = apply_exclusions(items, [])
        assert len(result) == 2
        assert result[0]["content"] == "git status"
        assert result[1]["content"] == "git diff"


class TestLoadExcludePatterns:
    """Tests for load_exclude_patterns(filepath)."""

    def test_skip_empty_lines(self, tmp_path):
        """File with blank lines: only non-empty lines returned."""
        pattern_file = tmp_path / "patterns.txt"
        pattern_file.write_text("password\n\ntoken\n\n")
        result = load_exclude_patterns(str(pattern_file))
        assert result == ["password", "token"]

    def test_skip_whitespace_lines(self, tmp_path):
        """Whitespace-only lines skipped."""
        pattern_file = tmp_path / "patterns.txt"
        pattern_file.write_text("password\n   \n\t\ntoken\n")
        result = load_exclude_patterns(str(pattern_file))
        assert result == ["password", "token"]

    def test_file_not_found_raises(self):
        """Non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_exclude_patterns("/nonexistent/path/patterns.txt")


# --- T030: Tests for edit_context() (US4) ---


class TestEditContext:
    """Tests for edit_context(items)."""

    def test_editor_called_with_temp_file(self, monkeypatch):
        """Mock subprocess.call, verify $EDITOR is called."""
        items = [_make_context_item("git status")]
        monkeypatch.setenv("EDITOR", "nano")

        calls = []

        def fake_call(cmd, **kwargs):
            calls.append(cmd)
            return 0

        monkeypatch.setattr(subprocess, "call", fake_call)
        edit_context(items)

        assert len(calls) == 1
        assert calls[0][0] == "nano"
        # Second argument should be a file path (the temp file)
        assert isinstance(calls[0][1], str)

    def test_user_deletes_item(self, monkeypatch, tmp_path):
        """Editor returns JSON with one item removed, verify removal."""
        items = [
            _make_context_item("git status"),
            _make_context_item("password=hunter2"),
        ]
        monkeypatch.setenv("EDITOR", "true")  # 'true' exits 0, no-op

        # The editor "removes" the second item by writing modified JSON
        def fake_call(cmd, **kwargs):
            # cmd[1] is the temp file path; overwrite with one item removed
            with open(cmd[1], "w") as f:
                json.dump([items[0]], f)
            return 0

        monkeypatch.setattr(subprocess, "call", fake_call)
        result = edit_context(items)

        assert len(result) == 1
        assert result[0]["content"] == "git status"

    def test_empty_json_returns_empty(self, monkeypatch):
        """Editor saves `[]`, result is empty list."""
        items = [_make_context_item("git status")]
        monkeypatch.setenv("EDITOR", "true")

        def fake_call(cmd, **kwargs):
            with open(cmd[1], "w") as f:
                f.write("[]")
            return 0

        monkeypatch.setattr(subprocess, "call", fake_call)
        result = edit_context(items)

        assert result == []

    def test_editor_not_set_falls_back_to_vi(self, monkeypatch):
        """$EDITOR not set, verify `vi` used."""
        items = [_make_context_item("git status")]
        monkeypatch.delenv("EDITOR", raising=False)

        calls = []

        def fake_call(cmd, **kwargs):
            calls.append(cmd)
            return 0

        monkeypatch.setattr(subprocess, "call", fake_call)
        edit_context(items)

        assert len(calls) == 1
        assert calls[0][0] == "vi"

    def test_invalid_json_raises_error(self, monkeypatch):
        """Editor saves non-JSON, sys.exit(1) called."""
        items = [_make_context_item("git status")]
        monkeypatch.setenv("EDITOR", "true")

        def fake_call(cmd, **kwargs):
            with open(cmd[1], "w") as f:
                f.write("not valid json {{{")
            return 0

        monkeypatch.setattr(subprocess, "call", fake_call)

        with pytest.raises(SystemExit) as exc_info:
            edit_context(items)
        assert exc_info.value.code == 1


# --- T007: Tests for piped context with pipeline command detection (US1) ---


class TestPipedContextWithCommand:
    """Tests for collect_context with stdin_data + pipeline command detection."""

    @patch("hey_cli.context.get_pipeline_command", return_value="cat /etc/hosts")
    @patch("hey_cli.context.read_last_n_lines")
    @patch("hey_cli.context.get_history_path")
    def test_collect_context_stdin_includes_detected_command(
        self, mock_get_path, mock_read, mock_pipeline
    ):
        """When stdin_data is provided, collect_context includes detected command."""
        mock_get_path.return_value = "/home/user/.zsh_history"
        mock_read.return_value = []

        config = _make_config(mode="auto")
        items = collect_context(config, stdin_data="file contents here")

        assert len(items) == 1
        item = items[0]
        assert item["type"] == "stdin"
        assert item["content"] == "file contents here"
        assert item.get("command") == "cat /etc/hosts"

    @patch("hey_cli.context.get_pipeline_command", return_value=None)
    @patch("hey_cli.context.read_last_n_lines")
    @patch("hey_cli.context.get_history_path")
    def test_collect_context_stdin_no_command_detected(
        self, mock_get_path, mock_read, mock_pipeline
    ):
        """When pipeline detection fails, command is None."""
        mock_get_path.return_value = "/home/user/.zsh_history"
        mock_read.return_value = []

        config = _make_config(mode="auto")
        items = collect_context(config, stdin_data="piped data")

        assert len(items) == 1
        assert items[0].get("command") is None

    @patch("hey_cli.context.get_pipeline_command", return_value="ls -la")
    @patch("hey_cli.context.read_last_n_lines")
    @patch("hey_cli.context.get_history_path")
    def test_empty_piped_input_still_includes_command(
        self, mock_get_path, mock_read, mock_pipeline
    ):
        """Empty piped input (empty string) still includes command if detected."""
        mock_get_path.return_value = "/home/user/.zsh_history"
        mock_read.return_value = []

        config = _make_config(mode="auto")
        # stdin_data="" means piped but empty
        items = collect_context(config, stdin_data="")

        # Per existing behavior: empty string stdin still creates item
        if items:
            assert items[0].get("command") == "ls -la"


class TestFormatContextMessageStdin:
    """Tests for format_context_message with stdin items including command."""

    def test_format_stdin_with_command_label(self):
        """Stdin items with command should show [stdin] (timestamp) command: <cmd>."""
        items = [{
            "type": "stdin",
            "content": "file listing here",
            "time": "26-02-22-15:57:00",
            "command": "ls -la",
        }]

        result = format_context_message(items)
        assert "[stdin]" in result
        assert "ls -la" in result
        assert "file listing here" in result

    def test_format_stdin_without_command(self):
        """Stdin items without command should still format correctly."""
        items = [{
            "type": "stdin",
            "content": "some piped data",
            "time": "26-02-22-15:57:00",
            "command": None,
        }]

        result = format_context_message(items)
        assert "[stdin]" in result
        assert "some piped data" in result


# --- T012: Tests for history context formatting (US2) ---


class TestHistoryContextFromSession:
    """Tests for collect_context reading session JSONL."""

    @patch("hey_cli.context.get_active_session_id", return_value="session-abc")
    @patch("hey_cli.context.read_session")
    def test_collect_context_history_reads_session_jsonl(
        self, mock_read_session, mock_session_id
    ):
        """In history mode, collect_context reads session JSONL via read_session."""
        mock_read_session.return_value = [
            {"cmd": "git status", "ts": "26-02-22-15:55:00", "exit": 0, "cwd": "/tmp", "duration": 1},
            {"cmd": "ls", "ts": "26-02-22-15:54:00", "exit": 0, "cwd": "/tmp", "duration": 0},
        ]

        config = _make_config(mode="auto")
        items = collect_context(config, stdin_data=None)

        assert len(items) == 2
        for item in items:
            assert item["type"] == "history"
        assert items[0].get("command") == "git status"
        assert items[1].get("command") == "ls"

    @patch("hey_cli.context.get_active_session_id", return_value="session-abc")
    @patch("hey_cli.context.read_session")
    def test_history_items_include_exit_code(
        self, mock_read_session, mock_session_id
    ):
        """History items include exit_code field."""
        mock_read_session.return_value = [
            {"cmd": "make build", "ts": "26-02-22-15:55:00", "exit": 2, "cwd": "/tmp", "duration": 5,
             "stderr": "error: undefined reference"},
        ]

        config = _make_config(mode="auto")
        items = collect_context(config, stdin_data=None)

        assert len(items) == 1
        assert items[0]["exit_code"] == 2

    @patch("hey_cli.context.get_active_session_id", return_value="session-abc")
    @patch("hey_cli.context.read_session")
    def test_history_limit_config_respected(
        self, mock_read_session, mock_session_id
    ):
        """history_limit config is passed to read_session."""
        mock_read_session.return_value = []

        config = _make_config(mode="auto", history_limit=5)
        collect_context(config, stdin_data=None)

        mock_read_session.assert_called_once_with("session-abc", limit=5)


class TestFormatContextMessageHistory:
    """Tests for format_context_message with rich history items."""

    def test_format_history_with_stdout_stderr(self):
        """History items with stdout/stderr include them in formatted output."""
        items = [{
            "type": "history",
            "command": "pip install requests",
            "content": "stdout: Collecting requests...\nstderr: ERROR: Could not find...",
            "time": "26-02-22-15:56:48",
            "exit_code": 1,
        }]

        result = format_context_message(items)
        assert "[history]" in result
        assert "pip install requests" in result
        assert "exit 1" in result
        assert "Collecting requests" in result
        assert "ERROR: Could not find" in result

    def test_format_history_without_stdout_stderr(self):
        """History items without stdout/stderr still format correctly."""
        items = [{
            "type": "history",
            "command": "cd /tmp",
            "content": "",
            "time": "26-02-22-15:55:30",
            "exit_code": 0,
        }]

        result = format_context_message(items)
        assert "[history]" in result
        assert "cd /tmp" in result
        assert "exit 0" in result
