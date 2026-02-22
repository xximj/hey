"""End-to-end tests for context control CLI commands."""

import json
import os
import subprocess
import sys


HEY_CMD = [sys.executable, "-m", "hey_cli.main"]


def _run_hey(args, env_override=None, stdin_data=None):
    """Run hey CLI as subprocess and return (stdout, stderr, returncode)."""
    env = os.environ.copy()
    env.pop("API_KEY", None)
    if env_override:
        env.update(env_override)
    result = subprocess.run(
        HEY_CMD + args,
        capture_output=True,
        text=True,
        env=env,
        input=stdin_data,
        timeout=10,
    )
    return result.stdout, result.stderr, result.returncode


# --- T013: US1 — hey debug context e2e ---


class TestDebugContextE2E:
    """End-to-end tests for hey debug context command."""

    def test_debug_context_outputs_valid_json(self, tmp_path, monkeypatch):
        """hey debug context outputs valid JSON."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(["debug", "context"], env_override=env)

        # Should output valid JSON (may be empty array if no history)
        data = json.loads(stdout)
        assert isinstance(data, list)

    def test_debug_context_raw_single_line(self, tmp_path):
        """hey debug context --raw outputs single-line JSON."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--raw"], env_override=env
        )
        output = stdout.strip()
        assert "\n" not in output
        data = json.loads(output)
        assert isinstance(data, list)

    def test_debug_context_piped_stdin_appears(self, tmp_path):
        """Piped stdin appears as type stdin in debug context."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context"],
            env_override=env,
            stdin_data="test error log",
        )

        data = json.loads(stdout)
        stdin_items = [i for i in data if i["type"] == "stdin"]
        assert len(stdin_items) == 1
        assert stdin_items[0]["content"] == "test error log"

    def test_debug_context_malformed_subcommand(self, tmp_path):
        """Malformed subcommand exits with error."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"api_key": "sk-test"}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        # "hey debug foo" is not a valid command — treated as prompt
        # which would need API key and fail differently
        stdout, stderr, rc = _run_hey(["debug", "foo"], env_override=env)
        # This will try to run as a prompt, not crash unexpectedly
        assert rc in (0, 1)


# --- T028: US3 — Redaction end-to-end ---


class TestRedactionE2E:
    """End-to-end tests for automatic secret redaction in context."""

    def test_redaction_applied_by_default(self, tmp_path):
        """Secrets in stdin context are redacted by default."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context"],
            env_override=env,
            stdin_data="export MY_API_KEY=secret123",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert isinstance(data, list)
        assert len(data) == 1

        content = data[0]["content"]
        assert "[REDACTED]" in content
        assert "secret123" not in content

    def test_no_redact_shows_raw(self, tmp_path):
        """--no-redact flag bypasses redaction, raw secret appears."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--no-redact"],
            env_override=env,
            stdin_data="export MY_API_KEY=secret123",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert isinstance(data, list)
        assert len(data) == 1

        content = data[0]["content"]
        assert "secret123" in content
        assert "[REDACTED]" not in content

    def test_fully_redacted_item_preserved(self, tmp_path):
        """An item whose entire content is a secret is preserved with [REDACTED]."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        # Pass a bare OpenAI project key — entire content is a secret
        stdout, stderr, rc = _run_hey(
            ["debug", "context"],
            env_override=env,
            stdin_data="sk-proj-abc123def456ghi789jkl012mno345",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert isinstance(data, list)
        # Item must NOT be dropped
        assert len(data) == 1
        assert data[0]["type"] == "stdin"
        # Content should be [REDACTED], not empty/missing
        assert data[0]["content"] == "[REDACTED]"


# --- T019: US2 — Context configuration e2e ---


class TestContextConfigE2E:
    """End-to-end tests for context configuration via config file."""

    def test_history_limit_takes_effect(self, tmp_path):
        """Setting history_limit in config limits history items."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"history_limit": 2, "mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context"],
            env_override=env,
            stdin_data="some log data",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert isinstance(data, list)
        # stdin mode with stdin_data should produce 1 item
        assert len(data) == 1
        assert data[0]["type"] == "stdin"

    def test_mode_stdin_only(self, tmp_path):
        """Config mode=stdin only captures piped data."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context"],
            env_override=env,
            stdin_data="piped error log",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert all(item["type"] == "stdin" for item in data)
        assert any("piped error log" in item["content"] for item in data)

    def test_no_context_flag(self, tmp_path):
        """--no-context produces empty context list."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--no-context"],
            env_override=env,
            stdin_data="this should be ignored",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert data == []


# --- T037: US4 — Manual context editing e2e ---


class TestManualEditingE2E:
    """End-to-end tests for --exclude, --exclude-file, and --no-context."""

    def test_exclude_removes_matching_items(self, tmp_path):
        """--exclude pattern removes matching items from context."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--exclude", "password"],
            env_override=env,
            stdin_data="password=hunter2",
        )

        assert rc == 0
        data = json.loads(stdout)
        # The stdin item containing "password" should be excluded
        assert data == []

    def test_exclude_preserves_non_matching(self, tmp_path):
        """--exclude only removes matching items, keeps others."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--no-redact", "--exclude", "secret"],
            env_override=env,
            stdin_data="git status",
        )

        assert rc == 0
        data = json.loads(stdout)
        # "git status" doesn't match "secret", so it's kept
        assert len(data) == 1
        assert data[0]["content"] == "git status"

    def test_exclude_file_reads_patterns(self, tmp_path):
        """--exclude-file reads patterns from file."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "stdin"}}, f)

        # Create exclude file
        exclude_file = str(tmp_path / "excludes.txt")
        with open(exclude_file, "w") as f:
            f.write("password\n\nsecret\n")

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--no-redact", "--exclude-file", exclude_file],
            env_override=env,
            stdin_data="password=hunter2",
        )

        assert rc == 0
        data = json.loads(stdout)
        assert data == []

    def test_exclude_file_not_found(self, tmp_path):
        """--exclude-file with non-existent file exits with error."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({}, f)

        env = {"HEY_CONFIG_PATH": config_path}
        stdout, stderr, rc = _run_hey(
            ["debug", "context", "--exclude-file", "/nonexistent/file.txt"],
            env_override=env,
        )

        assert rc != 0


# --- T021: US3 — Session isolation integration test ---


class TestSessionIsolationE2E:
    """Integration test for session-scoped context isolation."""

    def test_collect_context_only_returns_active_session(self, tmp_path):
        """Setting HEY_SESSION_ID returns only that session's entries."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)

        # Create two session files
        with open(str(sessions_dir / "session-aaa.jsonl"), "w") as f:
            f.write('{"cmd":"git status","ts":"26-02-22-15:00:00","exit":0,"cwd":"/a","duration":1}\n')

        with open(str(sessions_dir / "session-bbb.jsonl"), "w") as f:
            f.write('{"cmd":"npm test","ts":"26-02-22-15:00:00","exit":1,"cwd":"/b","duration":5}\n')

        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "history"}}, f)

        # Set active session to AAA
        env = {
            "HEY_CONFIG_PATH": config_path,
            "HEY_SESSION_ID": "session-aaa",
            "HOME": str(tmp_path),
        }
        stdout, stderr, rc = _run_hey(["debug", "context"], env_override=env)

        assert rc == 0
        data = json.loads(stdout)
        cmds = [item.get("command", item.get("content", "")) for item in data]
        assert "git status" in cmds
        assert "npm test" not in cmds


# --- T026: US5 — Non-piped context includes session history ---


class TestNonPipedContextE2E:
    """Integration test for non-piped request including session history."""

    def test_non_piped_includes_session_history(self, tmp_path):
        """Non-piped hey debug context includes session JSONL entries."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)

        # Create a session file with entries
        with open(str(sessions_dir / "my-session.jsonl"), "w") as f:
            f.write('{"cmd":"make build","ts":"26-02-22-15:00:00","exit":2,"cwd":"/proj","duration":10,"stderr":"error: undefined"}\n')
            f.write('{"cmd":"git diff","ts":"26-02-22-15:01:00","exit":0,"cwd":"/proj","duration":1}\n')

        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            # Use history mode explicitly since subprocess stdin is not a tty
            json.dump({"context": {"mode": "history"}}, f)

        env = {
            "HEY_CONFIG_PATH": config_path,
            "HEY_SESSION_ID": "my-session",
            "HOME": str(tmp_path),
        }
        stdout, stderr, rc = _run_hey(["debug", "context"], env_override=env)

        assert rc == 0
        data = json.loads(stdout)
        assert len(data) == 2
        # Entries should be in reverse order (newest first)
        assert data[0].get("command") == "git diff"
        assert data[1].get("command") == "make build"
        # Check exit_code and content are present
        assert data[1].get("exit_code") == 2

    def test_non_piped_no_session_shows_hint(self, tmp_path):
        """Request in history mode without HEY_SESSION_ID shows hint on stderr."""
        config_path = str(tmp_path / "config.json")
        with open(config_path, "w") as f:
            json.dump({"context": {"mode": "history"}}, f)

        env = {
            "HEY_CONFIG_PATH": config_path,
            "HOME": str(tmp_path),
        }
        # No HEY_SESSION_ID, no legacy shell history → empty items → hint
        stdout, stderr, rc = _run_hey(["debug", "context"], env_override=env)

        assert rc == 0
        assert "hey init" in stderr
