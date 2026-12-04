"""Caretaker of mementos, the undo command and the terminal observer."""

from core.characters import Game, GameEvent, IGameObserver

from .interpreter import Command, Terminal
from .parser import Request


class UndoHistory:
    """Keeps snapshots but never looks inside them."""

    def __init__(self) -> None:
        self._steps: list[list] = []

    def snapshot(self, characters) -> list:
        return [(c, c.create_memento()) for c in characters]

    def push(self, step: list) -> None:
        self._steps.append(step)

    def undo(self) -> None:
        if not self._steps:
            raise ValueError("Nothing to undo")
        for character, memento in self._steps.pop():
            character.restore(memento)

    def clear(self) -> None:
        self._steps.clear()


class Undoable(Command):
    """Wraps a command and remembers the state if it succeeds."""

    def __init__(self, inner: Command, history: UndoHistory, catalog) -> None:
        self.name, self.usage = inner.name, inner.usage
        self._inner = inner
        self._history = history
        self._catalog = catalog

    def execute(self, request: Request) -> None:
        step = self._history.snapshot(self._catalog.objects["char"].values())
        self._inner.execute(request)
        self._history.push(step)


class Undo(Command):
    name, usage = "undo", "undo  (reverts the last act or add)"

    def __init__(self, history: UndoHistory, game: Game) -> None:
        self._history = history
        self._game = game

    def execute(self, request: Request) -> None:
        self._history.undo()
        self._game.record("undo", "The last step was undone")


class TerminalObserver(IGameObserver):
    """Shows actions and undo messages as soon as they happen."""

    def __init__(self, terminal: Terminal) -> None:
        self._terminal = terminal

    def on_event(self, event: GameEvent) -> None:
        if event.kind in ("action", "undo"):
            self._terminal.write(event.message)
