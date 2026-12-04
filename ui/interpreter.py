"""The interactive loop."""

from abc import ABC, abstractmethod

from infra import IDisplayer, IReader, Message

from .parser import Request, parse


class Terminal:
    """What commands use to talk to the user."""

    def __init__(self, reader: IReader, displayer: IDisplayer) -> None:
        self._reader = reader
        self.displayer = displayer

    def write(self, text: str) -> None:
        self.displayer.show(Message(text))

    def read(self, prompt: str) -> str:
        return self._reader.read(prompt).strip()

    def ask(self, prompt: str) -> str:
        value = self.read(f"  {prompt}: ")
        if not value:
            raise ValueError("Value cannot be empty")
        return value

    def ask_int(self, prompt: str, minimum: int = 0) -> int:
        value = self.ask(prompt)
        if not value.isdecimal() or int(value) < minimum:
            raise ValueError(f"Expected an integer not less than {minimum}")
        return int(value)


class Command(ABC):
    name: str
    usage: str

    @abstractmethod
    def execute(self, request: Request) -> None:
        """Run the command. Raise ValueError to report a user mistake."""


class Interpreter:
    def __init__(self, commands: list[Command], terminal: Terminal) -> None:
        self._commands = {command.name: command for command in commands}
        self._terminal = terminal

    def run(self) -> None:
        self._terminal.write("Type help for commands, exit to quit.")
        while True:
            try:
                request = parse(self._terminal.read("> "))
                if request.name == "exit":
                    return
                self._dispatch(request)
            except (EOFError, KeyboardInterrupt):
                return
            except (ValueError, IndexError, OSError) as error:
                self._terminal.write(f"Error: {error}")

    def _dispatch(self, request: Request) -> None:
        if request.name == "help":
            usages = [c.usage for c in self._commands.values()]
            self._terminal.write("\n".join([*usages, "help", "exit"]))
        elif request.name in self._commands:
            self._commands[request.name].execute(request)
        elif request.name:
            self._terminal.write(f"Unknown command: {request.name}")
