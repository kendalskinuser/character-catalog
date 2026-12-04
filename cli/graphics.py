"""Console specific drawing."""

from collections.abc import Callable

from .renderables import IRenderer


def safe(text: str) -> str:
    """External text must not send control sequences to the terminal."""
    return "".join(c if c.isprintable() or c == "\n" else " " for c in text)


class ConsoleRenderer(IRenderer):
    def __init__(self, write: Callable[[str], None] = print) -> None:
        self._write = write

    def message(self, text: str) -> None:
        self._write(safe(text))

    def table(self, headers: list[str], rows: list[list[str]]) -> None:
        cells = [[safe(c).replace("\n", " ") for c in row] for row in [headers, *rows]]
        widths = [max(len(row[i]) for row in cells) for i in range(len(headers))]
        lines = [" | ".join(c.ljust(w) for c, w in zip(row, widths)) for row in cells]
        lines.insert(1, "-+-".join("-" * w for w in widths))
        self._write("\n".join(lines))
