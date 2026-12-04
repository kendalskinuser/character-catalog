"""Commands of the text mode."""

from pathlib import Path

from core.text import FACTORIES, Container, IText, PlainTextFactory
from data import text_mapper
from data.repository import IRepository
from infra import FileDisplayer, Message

from .interpreter import Command, Terminal
from .parser import Request
from .storage import Load, Save


def ask_title(terminal: Terminal) -> str:
    title = terminal.ask("Title")
    if "/" in title or title in (".", ".."):
        raise ValueError("Title cannot contain / or be . or ..")
    return title


FACTORY = PlainTextFactory()

# A new element type is a new entry here; commands stay unchanged.
ELEMENTS = {
    "container": {"header": lambda t, depth: FACTORY.header(ask_title(t), depth)},
    "leaf": {
        "paragraph": lambda t, _: FACTORY.paragraph(t.ask("Text")),
        "link": lambda t, _: FACTORY.link(t.ask("Label"), t.ask("URL")),
        "image": lambda t, _: FACTORY.image(t.ask("Description"), t.ask("Path")),
    },
}


class Document:
    """The text tree and the current position in it."""

    def __init__(self) -> None:
        self.stack: list[Container] = [FACTORY.root()]

    @property
    def current(self) -> Container:
        return self.stack[-1]

    @property
    def path(self) -> str:
        return "/" + "/".join(node.name for node in self.stack[1:])

    def find_stack(self, identifier: str) -> list[Container]:
        """Return the way from the root to the container with this id."""
        pending = [[self.stack[0]]]
        while pending:
            way = pending.pop()
            if str(way[-1].id) == identifier:
                return way
            pending += [[*way, c] for c in way[-1].children if isinstance(c, Container)]
        raise ValueError(f"No container with id {identifier}")


def select(parent: Container, key: str) -> IText:
    """Find a direct child by id or by a unique name."""
    found = [c for c in parent.children if str(c.id) == key]
    found = found or [c for c in parent.children if c.name == key]
    if len(found) != 1:
        reason = "Several elements match, use the id" if found else "No such element"
        raise ValueError(f"{reason}: {key}")
    return found[0]


class DocumentCommand(Command):
    """Base for commands that work with a document."""

    def __init__(self, terminal: Terminal, document: Document) -> None:
        self._terminal = terminal
        self._document = document


class Pwd(DocumentCommand):
    name, usage = "pwd", "pwd"

    def execute(self, request: Request) -> None:
        self._terminal.write(self._document.path)


class Print(DocumentCommand):
    name, usage = "print", "print [--whole] [--id]"

    def execute(self, request: Request) -> None:
        stack = self._document.stack
        node = stack[0] if "whole" in request.options else self._document.current
        if "id" in request.options:
            for element, depth in node:
                label = element.name if isinstance(element, Container) else element.render()
                self._terminal.write(f"{'  ' * depth}[{element.id}] {label}")
        else:
            self._terminal.write(node.render() or "(empty)")


class AddElement(DocumentCommand):
    name, usage = "add", "add <container|leaf> <type>  (header, paragraph, link, image)"

    def execute(self, request: Request) -> None:
        if len(request.args) != 2:
            raise ValueError(self.usage)
        category, kind = request.args
        if kind not in ELEMENTS.get(category, {}):
            raise ValueError(self.usage)
        element = ELEMENTS[category][kind](self._terminal, len(self._document.stack) - 1)
        self._document.current.add(element)
        self._terminal.write(f"Added [{element.id}]")


class Remove(DocumentCommand):
    name, usage = "rm", "rm [<name or id>]"

    def execute(self, request: Request) -> None:
        document = self._document
        if request.args:
            parent, target = document.current, select(document.current, request.args[0])
        elif len(document.stack) > 1:
            parent, target = document.stack[-2], document.current
        else:
            raise ValueError("The root cannot be removed")
        if self._terminal.read(f"  Remove [{target.id}] {target.name}? (y/n): ").lower() != "y":
            self._terminal.write("Cancelled")
            return
        parent.remove(parent.children.index(target))
        if not request.args:
            document.stack.pop()
        self._terminal.write("Removed")


class Up(DocumentCommand):
    name, usage = "up", "up"

    def execute(self, request: Request) -> None:
        if len(self._document.stack) == 1:
            raise ValueError("Already at the root")
        self._document.stack.pop()


class ChangeDirectory(DocumentCommand):
    name, usage = "cd", "cd <path> | cd --id <container id>"

    def execute(self, request: Request) -> None:
        identifier = request.options.get("id")
        if isinstance(identifier, str):
            self._document.stack = self._document.find_stack(identifier)
            return
        if len(request.args) != 1:
            raise ValueError(self.usage)
        path = request.args[0]
        stack = self._document.stack[:1] if path.startswith("/") else self._document.stack[:]
        for part in filter(None, path.split("/")):
            if part == "..":
                if len(stack) == 1:
                    raise ValueError("Already at the root")
                stack.pop()
            elif part != ".":
                child = select(stack[-1], part)
                if not isinstance(child, Container):
                    raise ValueError(f"Not a container: {part}")
                stack.append(child)
        self._document.stack = stack


class Copy(DocumentCommand):
    name, usage = "copy", "copy <name or id>"

    def execute(self, request: Request) -> None:
        if len(request.args) != 1:
            raise ValueError(self.usage)
        duplicate = select(self._document.current, request.args[0]).clone()
        self._document.current.add(duplicate)
        self._terminal.write(f"Added [{duplicate.id}]")


class Export(DocumentCommand):
    name, usage = "export", "export <file> [--format plain|html]"

    def execute(self, request: Request) -> None:
        if len(request.args) != 1:
            raise ValueError(self.usage)
        kind = request.options.get("format", "plain")
        if kind not in FACTORIES:
            raise ValueError(self.usage)
        content = Message(FACTORIES[kind]().convert(self._document.stack[0]).render())
        FileDisplayer(Path(request.args[0])).show(content)
        self._terminal.write("Exported")


def commands(terminal: Terminal, repository: IRepository) -> list[Command]:
    """Compose the commands of this mode."""
    document = Document()

    def restore(state: dict) -> None:
        document.stack = [text_mapper.from_state(state)]

    classes = (Pwd, Print, AddElement, Remove, Up, ChangeDirectory, Copy, Export)
    return [*(cls(terminal, document) for cls in classes),
            Save(terminal, repository, lambda: text_mapper.to_state(document.stack[0])),
            Load(terminal, repository, restore)]
