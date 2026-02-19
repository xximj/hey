import sys
import threading


class Spinner:
    _CHARS = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()

    def _spin(self):
        i = 0
        while not self._stop_event.is_set():
            char = self._CHARS[i % len(self._CHARS)]
            sys.stderr.write(f"\r{char} Thinking...")
            sys.stderr.flush()
            i += 1
            self._stop_event.wait(0.08)
        sys.stderr.write("\r\033[K")
        sys.stderr.flush()

    def stop(self):
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join()
