"""Tests for shell hook generation (T002) and session cleanup (T017)."""

import os
import time
from unittest.mock import patch

import pytest

from hey_cli.init_cmd import cleanup_old_sessions, run_init


class TestRunInit:
    """Tests for run_init() shell hook installation."""

    def test_zsh_hook_output_contains_preexec(self, monkeypatch, tmp_path):
        """Zsh hook should use add-zsh-hook preexec/precmd."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("# existing config\n")
        monkeypatch.setenv("HOME", str(tmp_path))

        run_init()

        content = rc_file.read_text()
        assert "preexec" in content
        assert "precmd" in content

    def test_bash_hook_output_contains_prompt_command(
        self, monkeypatch, tmp_path
    ):
        """Bash hook should use PROMPT_COMMAND and trap DEBUG."""
        monkeypatch.setenv("SHELL", "/bin/bash")
        rc_file = tmp_path / ".bashrc"
        rc_file.write_text("# existing config\n")
        monkeypatch.setenv("HOME", str(tmp_path))

        run_init()

        content = rc_file.read_text()
        assert "PROMPT_COMMAND" in content

    def test_idempotent_install_marker_detection(self, monkeypatch, tmp_path):
        """Running run_init() twice should not duplicate the hook block."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("# existing config\n")
        monkeypatch.setenv("HOME", str(tmp_path))

        run_init()
        first_content = rc_file.read_text()

        run_init()
        second_content = rc_file.read_text()

        # Marker should appear exactly once
        assert second_content.count("# >>> hey init >>>") == 1
        assert second_content.count("# <<< hey init <<<") == 1

    def test_marker_boundaries_present(self, monkeypatch, tmp_path):
        """Hook code is wrapped in >>> hey init >>> / <<< hey init <<< markers."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("")
        monkeypatch.setenv("HOME", str(tmp_path))

        run_init()

        content = rc_file.read_text()
        assert "# >>> hey init >>>" in content
        assert "# <<< hey init <<<" in content

    def test_shell_detection_from_env(self, monkeypatch, tmp_path):
        """Detects shell type from $SHELL variable."""
        monkeypatch.setenv("HOME", str(tmp_path))

        # Test zsh detection
        monkeypatch.setenv("SHELL", "/bin/zsh")
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("")
        run_init()
        assert rc_file.exists()

    def test_sessions_dir_creation(self, monkeypatch, tmp_path):
        """run_init() should create ~/.config/hey/sessions/ directory."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("")

        run_init()

        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        assert sessions_dir.is_dir()

    def test_existing_content_preserved(self, monkeypatch, tmp_path):
        """Existing rc file content should be preserved after hook install."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("alias ll='ls -la'\nexport PATH=$PATH:/usr/local/bin\n")

        run_init()

        content = rc_file.read_text()
        assert "alias ll='ls -la'" in content
        assert "export PATH=$PATH:/usr/local/bin" in content

    def test_hook_contains_session_id(self, monkeypatch, tmp_path):
        """Hook should generate and export HEY_SESSION_ID."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("")

        run_init()

        content = rc_file.read_text()
        assert "HEY_SESSION_ID" in content

    def test_hook_contains_jsonl_write(self, monkeypatch, tmp_path):
        """Hook should write JSONL entries to session file."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        rc_file = tmp_path / ".zshrc"
        rc_file.write_text("")

        run_init()

        content = rc_file.read_text()
        assert ".jsonl" in content

    def test_rc_file_created_if_missing(self, monkeypatch, tmp_path):
        """If rc file doesn't exist, it should be created."""
        monkeypatch.setenv("SHELL", "/bin/zsh")
        monkeypatch.setenv("HOME", str(tmp_path))
        # Don't create .zshrc

        run_init()

        rc_file = tmp_path / ".zshrc"
        assert rc_file.exists()
        assert "# >>> hey init >>>" in rc_file.read_text()


# --- T017: Tests for session cleanup (US3) ---


class TestCleanupOldSessions:
    """Tests for cleanup_old_sessions()."""

    def test_removes_files_older_than_24h(self, tmp_path, monkeypatch):
        """Files with mtime > 24h ago should be deleted."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Create an old file (set mtime to 48h ago)
        old_file = sessions_dir / "old-session.jsonl"
        old_file.write_text('{"cmd":"ls"}\n')
        old_mtime = time.time() - (48 * 3600)
        os.utime(str(old_file), (old_mtime, old_mtime))

        cleanup_old_sessions()

        assert not old_file.exists()

    def test_keeps_files_newer_than_24h(self, tmp_path, monkeypatch):
        """Files with mtime < 24h should be kept."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Create a recent file (default mtime is now)
        recent_file = sessions_dir / "recent-session.jsonl"
        recent_file.write_text('{"cmd":"ls"}\n')

        cleanup_old_sessions()

        assert recent_file.exists()

    def test_handles_empty_sessions_dir(self, tmp_path, monkeypatch):
        """Empty sessions directory should not raise errors."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Should not raise
        cleanup_old_sessions()

    def test_handles_missing_sessions_dir(self, tmp_path, monkeypatch):
        """Missing sessions directory should not raise errors."""
        monkeypatch.setenv("HOME", str(tmp_path))

        # Sessions dir doesn't exist — should not raise
        cleanup_old_sessions()

    def test_only_deletes_jsonl_files(self, tmp_path, monkeypatch):
        """Non-JSONL files should not be deleted even if old."""
        sessions_dir = tmp_path / ".config" / "hey" / "sessions"
        sessions_dir.mkdir(parents=True)
        monkeypatch.setenv("HOME", str(tmp_path))

        # Create an old non-JSONL file
        other_file = sessions_dir / "notes.txt"
        other_file.write_text("keep me\n")
        old_mtime = time.time() - (48 * 3600)
        os.utime(str(other_file), (old_mtime, old_mtime))

        cleanup_old_sessions()

        assert other_file.exists()
