"""Tests for short timestamp formatting (T001)."""

import time

import pytest

from hey_cli.timestamp import short_ts


class TestShortTs:
    """Tests for short_ts() — YY-MM-DD-HH:MM:SS format."""

    def test_known_epoch_returns_short_format(self):
        """short_ts(1740236208) returns local-time short format string."""
        result = short_ts(1740236208)
        # Verify format pattern: YY-MM-DD-HH:MM:SS
        assert len(result) == 17
        parts = result.split("-")
        assert len(parts) == 4  # YY, MM, DD, HH:MM:SS
        # Verify HH:MM:SS part
        time_part = parts[3]
        assert ":" in time_part
        hms = time_part.split(":")
        assert len(hms) == 3

    def test_known_epoch_matches_expected_local(self):
        """short_ts with known epoch matches strftime of localtime."""
        epoch = 1740236208
        expected = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime(epoch))
        assert short_ts(epoch) == expected

    def test_none_input_uses_current_time(self):
        """short_ts(None) returns current local time in short format."""
        before = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime())
        result = short_ts(None)
        after = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime())
        # Result should be between before and after (or equal to one)
        assert result == before or result == after

    def test_no_args_uses_current_time(self):
        """short_ts() with no args returns current local time."""
        before = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime())
        result = short_ts()
        after = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime())
        assert result == before or result == after

    def test_float_epoch_accepted(self):
        """short_ts accepts float epoch values."""
        result = short_ts(1740236208.5)
        expected = time.strftime(
            "%y-%m-%d-%H:%M:%S", time.localtime(1740236208.5)
        )
        assert result == expected

    def test_format_pattern_regex(self):
        """Output matches regex pattern \\d{2}-\\d{2}-\\d{2}-\\d{2}:\\d{2}:\\d{2}."""
        import re
        pattern = re.compile(r"^\d{2}-\d{2}-\d{2}-\d{2}:\d{2}:\d{2}$")
        result = short_ts(1740236208)
        assert pattern.match(result), f"'{result}' doesn't match YY-MM-DD-HH:MM:SS"

    def test_zero_epoch(self):
        """short_ts(0) returns epoch zero in local time."""
        result = short_ts(0)
        expected = time.strftime("%y-%m-%d-%H:%M:%S", time.localtime(0))
        assert result == expected
