import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from cli.app import build_cli
from cli.graphics import ConsoleRenderer
from core.catalog import CharacterCatalog
from core.portraits import PortraitService
from data.image_store import FileImageStore
from data.locations import app_folder, migrate
from data.repository import JsonRepository
from infra.api import UrllibHttpClient
from infra.stub_source import PIXEL, StubCharacterSource, StubImageSource


class TemporaryFolder(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.source = Mock()
        self.source.fetch.return_value = PIXEL
        self.service = PortraitService(self.source, FileImageStore(self.folder / "p"))


class PortraitTests(TemporaryFolder):
    def test_second_request_uses_the_file(self):
        first, downloaded = self.service.get("a", "https://x/a")
        second, again = self.service.get("a", "https://x/a")
        self.assertEqual((first, downloaded, again), (second, True, False))
        self.assertEqual(first.read_bytes(), PIXEL)
        self.source.fetch.assert_called_once()

    def test_refresh_and_new_link_download_again(self):
        self.service.get("a", "https://x/a")
        self.service.get("a", "https://x/a", refresh=True)
        self.service.get("a", "https://x/b")
        self.assertEqual(self.source.fetch.call_count, 3)

    def test_not_an_image_is_not_saved(self):
        self.source.fetch.return_value = b"<html>error</html>"
        with self.assertRaises(ValueError):
            self.service.get("a", "https://x/a")
        self.assertIsNone(self.service.cached("a", "https://x/a"))

    def test_unsafe_identifier_stays_in_folder(self):
        path, _ = self.service.get("../../evil", "https://x/a")
        self.assertEqual(path.parent, self.folder / "p")

    def test_clear(self):
        self.service.get("a", "https://x/a")
        self.assertEqual((self.service.clear(), self.service.clear()), (1, 0))

    def test_local_files_cannot_be_fetched(self):
        with self.assertRaises(ValueError):
            UrllibHttpClient().fetch("file:///etc/passwd")


class CommandTests(TemporaryFolder):
    def test_download_all_then_show(self):
        catalog = CharacterCatalog(StubCharacterSource(),
                                   JsonRepository(self.folder / "c.json"))
        service = PortraitService(StubImageSource(), FileImageStore(self.folder / "p"))
        output = []
        cli = build_cli(catalog, ConsoleRenderer(output.append), Mock(), service)
        for line in ("update", "portraits", "portraits", "show test-mage"):
            cli.exec_command(line)
        text = "\n".join(output)
        self.assertIn("Downloaded: 3, already cached: 0", text)
        self.assertIn("Downloaded: 0, already cached: 3", text)
        self.assertIn("Local portrait:", text)
        self.assertEqual(len(list((self.folder / "p").glob("*.png"))), 3)


class LocationTests(TemporaryFolder):
    def test_folders(self):
        self.assertEqual(app_folder({"CATALOG_HOME": "x"}), Path("x"))
        self.assertEqual(app_folder({"LOCALAPPDATA": "L"}, "nt"), Path("L/CharacterCatalog"))
        self.assertEqual(app_folder({}, "posix"), Path.home() / ".character-catalog")

    def test_old_save_is_copied_only_once(self):
        old, new = self.folder / "old.json", self.folder / "new" / "c.json"
        old.write_text("1")
        migrate(old, new)
        old.write_text("2")
        migrate(old, new)
        self.assertEqual(new.read_text(), "1")
