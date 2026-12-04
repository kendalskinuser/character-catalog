"""Entry point: python main.py [--gui | --catalog [--offline] | --chars | --text]."""

import sys
from pathlib import Path

from cli.app import run_catalog
from data.locations import app_folder, migrate
from data.repository import JsonRepository
from infra import ConsoleDisplayer, ConsoleReader
from infra.api import GenshinApi, UrllibHttpClient
from ui import chars_commands, text_commands
from ui.interpreter import Interpreter, Terminal

SAVES = Path(__file__).parent / "saves"


def chars_mode(terminal, repository):
    return chars_commands.commands(terminal, repository, GenshinApi(UrllibHttpClient()))


MODES = {"text": text_commands.commands, "chars": chars_mode}
ALL_MODES = ("gui", "catalog", *MODES)


def choose_mode(arguments: list[str]) -> str:
    """Take the mode from the launch option or ask the user."""
    if arguments:
        mode = arguments[0].removeprefix("--")
        if len(arguments) == 1 and arguments[0].startswith("--") and mode in ALL_MODES:
            return mode
        raise SystemExit("Usage: python main.py [--gui | --catalog | --chars | --text]")
    answer = input(f"Mode ({'/'.join(ALL_MODES)}, Enter - gui): ").strip() or "gui"
    if answer not in ALL_MODES:
        raise SystemExit("Unknown mode")
    return answer


def main() -> None:
    arguments = sys.argv[1:]
    offline = "--offline" in arguments
    arguments = [a for a in arguments if a != "--offline"]
    mode = "gui" if offline and not arguments else choose_mode(arguments)
    if mode in ("gui", "catalog"):
        folder = app_folder()
        try:
            migrate(SAVES / "catalog.json", folder / "catalog.json")
        except OSError as error:
            print(f"The old save was not copied: {error}")
        if mode == "catalog":
            run_catalog(folder, offline)
            return
        try:
            from gui.app import run_window  # imported only when a window is needed
        except ImportError as error:
            raise SystemExit(f"The window needs tkinter: {error}")
        run_window(folder, offline)
        return
    terminal = Terminal(ConsoleReader(), ConsoleDisplayer())
    repository = JsonRepository(SAVES / f"{mode}.json")
    Interpreter(MODES[mode](terminal, repository), terminal).run()


if __name__ == "__main__":
    main()
