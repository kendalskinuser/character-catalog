"""What can be displayed (IRenderable) and how (IRenderer)."""

from abc import ABC, abstractmethod


class IRenderer(ABC):
    """Output operations that the console, or later a window, implements."""

    @abstractmethod
    def message(self, text: str) -> None: ...

    @abstractmethod
    def table(self, headers: list[str], rows: list[list[str]]) -> None: ...


class IRenderable(ABC):
    @abstractmethod
    def render(self, renderer: IRenderer) -> None:
        """Describe itself using the renderer."""


class Message(IRenderable):
    def __init__(self, text: str) -> None:
        self.text = text

    def render(self, renderer: IRenderer) -> None:
        renderer.message(self.text)


class Table(IRenderable):
    def __init__(self, headers: list[str], rows: list[list[str]]) -> None:
        self.headers = headers
        self.rows = rows

    def render(self, renderer: IRenderer) -> None:
        renderer.table(self.headers, self.rows)
