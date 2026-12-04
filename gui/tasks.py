"""Runs a slow action in a thread so the window does not freeze.

The thread never touches the window: it puts calls into a queue,
and the main thread executes them.
"""

import queue
import threading


class BackgroundRunner:
    def __init__(self) -> None:
        self._calls: queue.Queue = queue.Queue()
        self.busy = False

    def post(self, function, *arguments) -> None:
        """Ask the main thread to call the function."""
        self._calls.put((function, arguments))

    def start(self, work, finished) -> bool:
        """Run work(); then finished(result, error) is called by process()."""
        if self.busy:
            return False
        self.busy = True

        def run() -> None:
            try:
                result, error = work(), None
            except Exception as problem:  # shown to the user, not lost in a thread
                result, error = None, problem
            self.post(self._complete, finished, result, error)

        threading.Thread(target=run, daemon=True).start()
        return True

    def process(self) -> None:
        """Execute the waiting calls. Only the main thread may do it."""
        while True:
            try:
                function, arguments = self._calls.get_nowait()
            except queue.Empty:
                return
            function(*arguments)

    def _complete(self, finished, result, error) -> None:
        self.busy = False
        finished(result, error)
