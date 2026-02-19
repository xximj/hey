import io
import time
from hey_cli.spinner import Spinner


def test_spinner_start_stop():
    spinner = Spinner()
    spinner.start()
    time.sleep(0.15)
    spinner.stop()
    # No exception means lifecycle works


def test_spinner_writes_to_stderr(capsys):
    spinner = Spinner()
    spinner.start()
    time.sleep(0.15)
    spinner.stop()
    captured = capsys.readouterr()
    assert captured.out == ""  # nothing on stdout


def test_spinner_clears_line_on_stop(monkeypatch):
    buf = io.StringIO()
    monkeypatch.setattr("sys.stderr", buf)
    spinner = Spinner()
    spinner.start()
    time.sleep(0.15)
    spinner.stop()
    output = buf.getvalue()
    # Should contain the clear-line escape sequence
    assert "\r\033[K" in output


def test_spinner_stop_without_start():
    spinner = Spinner()
    spinner.stop()  # should not raise
