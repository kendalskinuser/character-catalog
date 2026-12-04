"""Builder: step by step creation of a document."""

from .base import Container, IText
from .factories import PlainTextFactory, TextFactory


class DocumentBuilder:
    """Tracks open sections, so callers do not compute ranks or parents."""

    def __init__(self, factory: TextFactory | None = None) -> None:
        self._factory = factory or PlainTextFactory()
        self._reset()

    def header(self, title: str) -> "DocumentBuilder":
        section = self._factory.header(title, len(self._open) - 1)
        self._open[-1].add(section)
        self._open.append(section)
        return self

    def end(self) -> "DocumentBuilder":
        if len(self._open) == 1:
            raise ValueError("There is no open section")
        self._open.pop()
        return self

    def paragraph(self, content: str) -> "DocumentBuilder":
        return self._add(self._factory.paragraph(content))

    def link(self, content: str, url: str) -> "DocumentBuilder":
        return self._add(self._factory.link(content, url))

    def image(self, content: str, path: str) -> "DocumentBuilder":
        return self._add(self._factory.image(content, path))

    def build(self) -> Container:
        """Return the document and start a new one."""
        root = self._open[0]
        self._reset()
        return root

    def _reset(self) -> None:
        self._open: list[Container] = [self._factory.root()]

    def _add(self, element: IText) -> "DocumentBuilder":
        self._open[-1].add(element)
        return self
