"""Concrete text elements."""

from ..models import HeaderModel, ImageModel, LinkModel, ParagraphModel
from .base import Container, Leaf


class Root(Container):
    """The top of the document tree."""

    kind = "root"


class Header(Container):
    """A titled section; rank 0 is the highest."""

    kind = "header"

    def __init__(self, title: str, rank: int = 0) -> None:
        super().__init__()
        if rank < 0:
            raise ValueError("Rank cannot be negative")
        self._model = HeaderModel(title, rank)

    @property
    def name(self) -> str:
        return self._model.title

    @property
    def model(self) -> HeaderModel:
        return self._model

    @property
    def rank(self) -> int:
        return self._model.rank

    def render(self) -> str:
        title = f"{'  ' * self._model.rank}{self._model.title.upper()}"
        body = super().render()
        return f"{title}\n{body}" if body else title

    def contents(self, depth: int = 0) -> list[str]:
        return [f"{'  ' * depth}{self._model.title}", *super().contents(depth + 1)]


class Paragraph(Leaf):
    """A block of ordinary text."""

    kind = "paragraph"

    def __init__(self, content: str) -> None:
        super().__init__(ParagraphModel(content))

    def render(self) -> str:
        return self._model.content


class Link(Leaf):
    """A hyperlink; the content is its label."""

    kind = "link"

    def __init__(self, content: str, url: str) -> None:
        super().__init__(LinkModel(content, url))

    def render(self) -> str:
        return f"{self._model.content} <{self._model.url}>"


class Image(Leaf):
    """An image; the content is its description."""

    kind = "image"

    def __init__(self, content: str, path: str) -> None:
        super().__init__(ImageModel(content, path))

    def render(self) -> str:
        return f"[Image: {self._model.content} ({self._model.path})]"
