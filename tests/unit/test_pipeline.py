"""Tests for pipeline command detection (T006)."""

import os
import stat
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from hey_cli.pipeline import get_pipeline_command


class TestGetPipelineCommand:
    """Tests for get_pipeline_command() — detect piped command via process group."""

    def test_returns_none_when_not_piped(self):
        """When stdin is not a pipe (FIFO), returns None."""
        with patch("os.fstat") as mock_fstat:
            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFREG  # regular file, not FIFO
            mock_fstat.return_value = mock_stat
            result = get_pipeline_command()
            assert result is None

    def test_pgid_based_ps_call_macos(self):
        """On macOS (darwin), uses ps -o pid,args -g PGID."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "darwin"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12348), \
             patch("subprocess.run") as mock_run:

            # Mark stdin as FIFO
            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            # Simulate ps output: two processes in the group
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="  PID ARGS\n12346 cat /etc/hosts\n12348 hey explain\n",
            )

            result = get_pipeline_command()

            # Should call ps with -g for macOS
            call_args = mock_run.call_args
            assert "-g" in call_args[0][0] or "-g" in str(call_args)
            assert result == "cat /etc/hosts"

    def test_pgid_based_ps_call_linux(self):
        """On Linux, uses ps -o pid,args --pgrp PGID."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "linux"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12348), \
             patch("subprocess.run") as mock_run:

            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="  PID ARGS\n12346 ls -la\n12348 hey explain\n",
            )

            result = get_pipeline_command()

            call_args = mock_run.call_args
            assert "--pgrp" in call_args[0][0] or "--pgrp" in str(call_args)
            assert result == "ls -la"

    def test_fallback_to_universal_ps(self):
        """When platform-specific ps fails, falls back to ps -eo pid,pgid,args."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "darwin"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12348), \
             patch("subprocess.run") as mock_run:

            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            # First call (platform-specific) fails
            first_result = MagicMock(returncode=1, stdout="")
            # Second call (fallback) succeeds
            second_result = MagicMock(
                returncode=0,
                stdout=(
                    "  PID  PGID ARGS\n"
                    "12346 12345 cat /etc/hosts\n"
                    "12348 12345 hey explain\n"
                    "99999 99999 unrelated process\n"
                ),
            )
            mock_run.side_effect = [first_result, second_result]

            result = get_pipeline_command()
            assert result == "cat /etc/hosts"

    def test_short_lived_process_returns_none(self):
        """If sibling process already exited, returns None."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "darwin"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12348), \
             patch("subprocess.run") as mock_run:

            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            # Only our own process in the group (sibling exited)
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout="  PID ARGS\n12348 hey explain\n",
            )

            result = get_pipeline_command()
            assert result is None

    def test_subprocess_timeout_handling(self):
        """Timeout during ps call returns None gracefully."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "darwin"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12348), \
             patch("subprocess.run") as mock_run:

            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            mock_run.side_effect = subprocess.TimeoutExpired(
                cmd="ps", timeout=2
            )

            result = get_pipeline_command()
            assert result is None

    def test_selects_highest_pid_less_than_own(self):
        """With multiple siblings, selects the one with highest PID < own PID."""
        with patch("os.fstat") as mock_fstat, \
             patch("sys.platform", "darwin"), \
             patch("os.getpgrp", return_value=12345), \
             patch("os.getpid", return_value=12350), \
             patch("subprocess.run") as mock_run:

            mock_stat = MagicMock()
            mock_stat.st_mode = stat.S_IFIFO
            mock_fstat.return_value = mock_stat

            # Multiple siblings: should pick 12349 (highest < 12350)
            mock_run.return_value = MagicMock(
                returncode=0,
                stdout=(
                    "  PID ARGS\n"
                    "12346 head -5\n"
                    "12349 grep foo\n"
                    "12350 hey explain\n"
                ),
            )

            result = get_pipeline_command()
            assert result == "grep foo"
