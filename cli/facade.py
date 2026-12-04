"""Facade of the command line interface."""

from abc import ABC, abstractmethod

from .args import Args, ArgsParser
from .renderables import IRenderable, IRenderer, Message


class Command(ABC):
    """One command with its name and help line."""

    name: str
    usage: str

    @abstractmethod
    def execute(self, args: Args) -> None: ...


class ICommandStrategy(ABC):
    """A group of related commands."""

    @abstractmethod
    def commands(self) -> list[Command]: ...


class CLI:
    def __init__(self, renderer: IRenderer, parser: ArgsParser | None = None) -> None:
        self._renderer = renderer
        self._parser = parser or ArgsParser()
        self._commands: dict[str, Command] = {}

    def use_strategy(self, strategy: ICommandStrategy) -> None:
        """Register all commands of the strategy."""
        for command in strategy.commands():
            if command.name in self._commands or command.name in ("help", "exit"):
                raise ValueError(f"Command is already registered: {command.name}")
            self._commands[command.name] = command

    def exec_command(self, raw: str) -> bool:
        """Run one line. Return False when the user wants to leave."""
        try:
            args = self._parser.parse(raw)
            if args.name == "exit":
                return False
            if args.name == "help":
                usages = [c.usage for c in self._commands.values()]
                self.display(Message("\n".join([*usages, "help", "exit"])))
            elif args.name in self._commands:
                self._commands[args.name].execute(args)
            elif args.name:
                self.display(Message(f"Unknown command: {args.name}"))
        except (ValueError, OSError) as error:
            self.display(Message(f"Error: {error}"))
        return True

    def display(self, item: IRenderable) -> None:
        item.render(self._renderer)
