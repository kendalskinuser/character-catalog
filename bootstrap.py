"""Creates the objects shared by the console and the window interfaces."""

from pathlib import Path

from core.catalog import CharacterCatalog
from core.portraits import PortraitService
from data.image_store import FileImageStore
from data.repository import JsonRepository
from infra.api import GenshinApi, UrllibHttpClient
from infra.stub_source import StubCharacterSource, StubImageSource


def build_services(folder: Path, offline: bool) -> tuple[CharacterCatalog, PortraitService]:
    http = UrllibHttpClient()
    source = StubCharacterSource() if offline else GenshinApi(http)
    images = StubImageSource() if offline else http
    suffix = "_offline" if offline else ""
    portraits = PortraitService(images, FileImageStore(folder / f"portraits{suffix}"))
    repository = JsonRepository(folder / f"catalog{suffix}.json")
    try:
        return CharacterCatalog(source, repository), portraits
    except (ValueError, OSError) as error:
        raise SystemExit(f"Cannot open the catalog: {error}")
