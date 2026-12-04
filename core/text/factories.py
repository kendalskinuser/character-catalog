"""Abstract Factory: one family of elements per output format."""

from abc import ABC
from dataclasses import asdict

from .base import Container, IText
from .elements import Header, Image, Link, Paragraph, Root
from .html import HtmlHeader, HtmlImage, HtmlLink, HtmlParagraph, HtmlRoot


class TextFactory(ABC):
    """Creates elements of one family; subclasses choose the classes."""

    _types: dict[str, type[IText]]

    def root(self) -> Container:
        return self._types["root"]()

    def header(self, title: str, rank: int = 0) -> Container:
        return self._types["header"](title, rank)

    def paragraph(self, content: str) -> IText:
        return self._types["paragraph"](content)

    def link(self, content: str, url: str) -> IText:
        return self._types["link"](content, url)

    def image(self, content: str, path: str) -> IText:
        return self._types["image"](content, path)

    def convert(self, node: IText) -> IText:
        """Rebuild an existing tree with the elements of this family."""
        data = {} if node.kind == "root" else asdict(node.model)
        copy = getattr(self, node.kind)(**data)
        if isinstance(node, Container):
            for child in node.children:
                copy.add(self.convert(child))
        return copy


class PlainTextFactory(TextFactory):
    _types = {"root": Root, "header": Header, "paragraph": Paragraph,
              "link": Link, "image": Image}


class HtmlTextFactory(TextFactory):
    _types = {"root": HtmlRoot, "header": HtmlHeader, "paragraph": HtmlParagraph,
              "link": HtmlLink, "image": HtmlImage}


FACTORIES = {"plain": PlainTextFactory, "html": HtmlTextFactory}
