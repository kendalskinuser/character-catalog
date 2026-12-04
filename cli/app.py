"""Composition and the main loop of the catalog."""

from pathlib import Path

from core.catalog import CharacterCatalog
from data.repository import JsonRepository
from infra.api import GenshinApi, UrllibHttpClient

from .facade import CLI
from .graphics import ConsoleRenderer
from .renderables import Message
from .strategies import InfrastructureStrategy, OutputStrategy, TransformStrategy


def build_cli(catalog: CharacterCatalog, renderer, ask) -> CLI:
    cli = CLI(renderer)
    cli.use_strategy(OutputStrategy(cli, catalog))
    cli.use_strategy(TransformStrategy(cli, catalog, ask))
    cli.use_strategy(InfrastructureStrategy(cli, catalog))
    return cli


def run_catalog(save_file: Path) -> None:
    try:
        catalog = CharacterCatalog(GenshinApi(UrllibHttpClient()), JsonRepository(save_file))
    except (ValueError, OSError) as error:
        raise SystemExit(f"Cannot open the catalog: {error}")
    cli = build_cli(catalog, ConsoleRenderer(), lambda prompt: input(prompt).strip())
    cli.display(Message("Character catalog. Type help for commands."))
    try:
        while cli.exec_command(input("> ")):
            pass
    except (EOFError, KeyboardInterrupt):
        print()
