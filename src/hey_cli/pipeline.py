"""Pipeline command detection for hey CLI."""

import os
import stat
import subprocess
import sys


def get_pipeline_command() -> str | None:
    """Detect the command piping into this process via process group inspection.

    Returns the command string of the pipeline predecessor, or None if
    detection fails (short-lived process, not in a pipeline, etc.).
    """
    # Check if stdin is a pipe (FIFO)
    try:
        mode = os.fstat(0).st_mode
        if not stat.S_ISFIFO(mode):
            return None
    except OSError:
        return None

    pgid = os.getpgrp()
    my_pid = os.getpid()

    # Try platform-specific ps first
    result = _try_platform_ps(pgid, my_pid)
    if result is not None:
        return result

    # Fallback to universal ps
    return _try_universal_ps(pgid, my_pid)


def _try_platform_ps(pgid: int, my_pid: int) -> str | None:
    """Try platform-specific ps command to find pipeline siblings."""
    if sys.platform == "darwin":
        cmd = ["ps", "-o", "pid,args", "-g", str(pgid)]
    else:
        cmd = ["ps", "-o", "pid,args", "--pgrp", str(pgid)]

    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=2
        )
        if proc.returncode != 0:
            return None
        return _parse_pid_args(proc.stdout, my_pid)
    except (subprocess.TimeoutExpired, OSError):
        return None


def _try_universal_ps(pgid: int, my_pid: int) -> str | None:
    """Fallback: use ps -eo pid,pgid,args and filter by PGID in Python."""
    try:
        proc = subprocess.run(
            ["ps", "-eo", "pid,pgid,args"],
            capture_output=True, text=True, timeout=2,
        )
        if proc.returncode != 0:
            return None
        return _parse_pid_pgid_args(proc.stdout, pgid, my_pid)
    except (subprocess.TimeoutExpired, OSError):
        return None


def _parse_pid_args(output: str, my_pid: int) -> str | None:
    """Parse ps output with PID and ARGS columns. Return sibling with highest PID < my_pid."""
    best_pid = -1
    best_args = None

    for line in output.strip().splitlines()[1:]:  # skip header
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) < 2:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        args = parts[1]
        if pid < my_pid and pid > best_pid:
            best_pid = pid
            best_args = args

    return best_args


def _parse_pid_pgid_args(output: str, pgid: int, my_pid: int) -> str | None:
    """Parse ps output with PID, PGID, ARGS columns. Filter by PGID, return sibling."""
    best_pid = -1
    best_args = None

    for line in output.strip().splitlines()[1:]:  # skip header
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        try:
            pid = int(parts[0])
            line_pgid = int(parts[1])
        except ValueError:
            continue
        if line_pgid != pgid:
            continue
        args = parts[2]
        if pid < my_pid and pid > best_pid:
            best_pid = pid
            best_args = args

    return best_args
