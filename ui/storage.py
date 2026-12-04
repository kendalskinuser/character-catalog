"""Commands for saving and loading, shared by both modes."""

from collections.abc import Callable

from data.repository import IRepository

from .interpreter import Command, Terminal
from .parser import Request


class Save(Command):
    name, usage = "save", "save <name>"

    def __init__(self, terminal: Terminal, repository: IRepository,
                 snapshot: Callable[[], dict]) -> None:
        self._terminal = terminal
        self._repository = repository
        self._snapshot = snapshot

    def execute(self, request: Request) -> None:
        if len(request.args) != 1:
            raise ValueError(self.usage)
        self._repository.save(request.args[0], self._snapshot())
        self._terminal.write("Saved")


class Load(Command):
    name, usage = "load", "load [<name>]  (without a name lists saves)"

    def __init__(self, terminal: Terminal, repository: IRepository,
                 restore: Callable[[dict], None]) -> None:
        self._terminal = terminal
        self._repository = repository
        self._restore = restore

    def execute(self, request: Request) -> None:
        if not request.args:
            self._terminal.write(", ".join(self._repository.names()) or "No saves")
            return
        self._restore(self._repository.load(request.args[0]))
        self._terminal.write("Loaded")
