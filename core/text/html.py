"""HTML variants of the elements."""

from html import escape

from .elements import Header, Image, Link, Paragraph, Root


class HtmlRoot(Root):
    def render(self) -> str:
        return ('<!DOCTYPE html>\n<html>\n<head><meta charset="utf-8"></head>\n<body>\n'
                f"{super().render()}\n</body>\n</html>")


class HtmlHeader(Header):
    def render(self) -> str:
        level = min(self.rank + 1, 6)
        title = f"<h{level}>{escape(self.model.title)}</h{level}>"
        return "\n".join([title, *(child.render() for child in self.children)])


class HtmlParagraph(Paragraph):
    def render(self) -> str:
        return f"<p>{escape(self.model.content)}</p>"


class HtmlLink(Link):
    def render(self) -> str:
        return f'<p><a href="{escape(self.model.url)}">{escape(self.model.content)}</a></p>'


class HtmlImage(Image):
    def render(self) -> str:
        return f'<img src="{escape(self.model.path)}" alt="{escape(self.model.content)}">'
