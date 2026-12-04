"""Where the application keeps its files."""

import os
import shutil
from pathlib import Path


def app_folder(environment=None, system: str = os.name) -> Path:
    """CATALOG_HOME, else AppData/Local on Windows, else a dot folder at home."""
    environment = os.environ if environment is None else environment
    if environment.get("CATALOG_HOME"):
        return Path(environment["CATALOG_HOME"])
    if system == "nt" and environment.get("LOCALAPPDATA"):
        return Path(environment["LOCALAPPDATA"]) / "CharacterCatalog"
    return Path.home() / ".character-catalog"


def migrate(old: Path, new: Path) -> None:
    """Copy a save of the previous version once; the original stays."""
    if old.is_file() and not new.exists():
        new.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(old, new)
