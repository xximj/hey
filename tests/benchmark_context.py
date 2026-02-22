"""Performance benchmark for context pipeline (NFR-001, constitution IV)."""

import time
from unittest.mock import patch

from hey_cli.context import collect_context
from hey_cli.redact import redact_context


def _make_history(n):
    """Generate n mock history tuples with realistic commands."""
    commands = [
        ("git status", "2026-02-22T10:00:00+00:00"),
        ("export API_KEY=sk-proj-abc123def456ghi789jkl012mno345", "2026-02-22T10:01:00+00:00"),
        ("docker compose up -d", "2026-02-22T10:02:00+00:00"),
        ("password=hunter2", "2026-02-22T10:03:00+00:00"),
        ("ls -la", "2026-02-22T10:04:00+00:00"),
        ("AKIAIOSFODNN7EXAMPLE", "2026-02-22T10:05:00+00:00"),
        ("python3 main.py", "2026-02-22T10:06:00+00:00"),
        ("curl https://api.example.com", "2026-02-22T10:07:00+00:00"),
        ("export DB_SECRET=mysecretpassword", "2026-02-22T10:08:00+00:00"),
        ("npm install", "2026-02-22T10:09:00+00:00"),
    ]
    result = []
    for i in range(n):
        result.append(commands[i % len(commands)])
    return result


def benchmark_basic(iterations=100):
    """Benchmark collect_context + redact_context with basic level."""
    history = _make_history(20)
    config = {"context": {"mode": "history", "history_limit": 20}}

    times = []
    for _ in range(iterations):
        with patch("hey_cli.context.get_history_path") as mock_path, \
             patch("hey_cli.context.read_last_n_lines") as mock_read:
            mock_path.return_value = "/home/user/.zsh_history"
            mock_read.return_value = history

            start = time.perf_counter()
            items = collect_context(config)
            redact_context(items, level="basic")
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)  # Convert to ms

    times.sort()
    p50 = times[len(times) // 2]
    p95 = times[int(len(times) * 0.95)]
    p99 = times[int(len(times) * 0.99)]

    return p50, p95, p99


def benchmark_aggressive(iterations=100):
    """Benchmark with aggressive redaction level."""
    history = _make_history(20)
    config = {"context": {"mode": "history", "history_limit": 20}}

    times = []
    for _ in range(iterations):
        with patch("hey_cli.context.get_history_path") as mock_path, \
             patch("hey_cli.context.read_last_n_lines") as mock_read:
            mock_path.return_value = "/home/user/.zsh_history"
            mock_read.return_value = history

            start = time.perf_counter()
            items = collect_context(config)
            redact_context(items, level="aggressive")
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)

    times.sort()
    p50 = times[len(times) // 2]
    p95 = times[int(len(times) * 0.95)]
    p99 = times[int(len(times) * 0.99)]

    return p50, p95, p99


def test_basic_pipeline_under_100ms():
    """NFR-001: collect + redact pipeline < 100ms p95 with 20 history items."""
    _, p95, _ = benchmark_basic(iterations=100)
    assert p95 < 100.0, f"Basic pipeline p95={p95:.2f}ms exceeds 100ms"


def test_aggressive_pipeline_under_100ms():
    """Aggressive redaction should also be < 100ms p95."""
    _, p95, _ = benchmark_aggressive(iterations=100)
    assert p95 < 100.0, f"Aggressive pipeline p95={p95:.2f}ms exceeds 100ms"


if __name__ == "__main__":
    print("Basic redaction benchmark (100 iterations, 20 items):")
    p50, p95, p99 = benchmark_basic()
    print(f"  p50={p50:.3f}ms  p95={p95:.3f}ms  p99={p99:.3f}ms")
    assert p95 < 100.0, f"FAIL: p95={p95:.2f}ms > 100ms"
    print("  PASS: p95 < 100ms")

    print("\nAggressive redaction benchmark (100 iterations, 20 items):")
    p50, p95, p99 = benchmark_aggressive()
    print(f"  p50={p50:.3f}ms  p95={p95:.3f}ms  p99={p99:.3f}ms")
    assert p95 < 100.0, f"FAIL: p95={p95:.2f}ms > 100ms"
    print("  PASS: p95 < 100ms")
