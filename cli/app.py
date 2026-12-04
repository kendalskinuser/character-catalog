"""Composition and the main loop of the catalog."""

from pathlib import Path

from core.catalog import CharacterCatalog
from core.portraits import PortraitService
from data.image_store import FileImageStore
from data.repository import JsonRepository
from infra.api import GenshinApi, UrllibHttpClient
from infra.stub_source import StubCharacterSource, StubImageSource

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
    http = UrllibHttpClient()
    source = StubCharacterSource() if offline else GenshinApi(http)
    images = StubImageSource() if offline else http
    suffix = "_offline" if offline else ""
    save_file = folder / f"catalog{suffix}.json"
    portraits = PortraitService(images, FileImageStore(folder / f"portraits{suffix}"))
    try:
        catalog = CharacterCatalog(source, JsonRepository(save_file))
    except (ValueError, OSError) as error:
        raise SystemExit(f"Cannot open the catalog: {error}")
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
