"""Composition and the main loop of the catalog."""

from pathlib import Path

from bootstrap import build_services
from core.catalog import CharacterCatalog
from core.portraits import PortraitService

from .facade import CLI
from .graphics import ConsoleRenderer
from .renderables import Message
from .strategies import InfrastructureStrategy, OutputStrategy, TransformStrategy


def build_cli(catalog: CharacterCatalog, renderer, ask,
              portraits: PortraitService) -> CLI:
    cli = CLI(renderer)
    cli.use_strategy(OutputStrategy(cli, catalog, portraits))
    cli.use_strategy(TransformStrategy(cli, catalog, ask))
    cli.use_strategy(InfrastructureStrategy(cli, catalog, portraits))
    return cli


def run_catalog(folder: Path, offline: bool = False) -> None:
    catalog, portraits = build_services(folder, offline)
    cli = build_cli(catalog, ConsoleRenderer(), lambda prompt: input(prompt).strip(),
                    portraits)
    cli.display(Message(f"Character catalog. Type help for commands.\nData folder: {folder}"))
    if offline:
        cli.display(Message("OFFLINE MODE: invented test data. Run update first."))
    try:
        while cli.exec_command(input("> ")):
            pass
    except (EOFError, KeyboardInterrupt):
        print()
