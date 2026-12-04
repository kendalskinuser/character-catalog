"""Input and output behind replaceable interfaces."""

from abc import ABC, abstractmethod
from pathlib import Path


class IDisplayable(ABC):
    @abstractmethod
    def to_text(self) -> str:
        """Return what has to be shown."""


class IDisplayer(ABC):
    @abstractmethod
    def show(self, item: IDisplayable) -> None:
        """Present the item."""


class IReader(ABC):
    @abstractmethod
    def read(self, prompt: str) -> str:
        """Get a line from the user."""


class ConsoleDisplayer(IDisplayer):
    def show(self, item: IDisplayable) -> None:
        print(item.to_text())


class FileDisplayer(IDisplayer):
    def __init__(self, path: Path) -> None:
        self._path = path

    def show(self, item: IDisplayable) -> None:
        self._path.write_text(item.to_text() + "\n", encoding="utf-8")


class ConsoleReader(IReader):
    def read(self, prompt: str) -> str:
        return input(prompt)
