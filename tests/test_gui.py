"""Window logic without a window."""

import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

from core.catalog import CharacterCatalog
from core.portraits import IImageSource, PortraitService
from data.image_store import FileImageStore
from data.repository import JsonRepository
from gui.presenter import GalleryPresenter, shorten
from gui.tasks import BackgroundRunner
from infra.stub_source import StubCharacterSource, StubImageSource, placeholder_png


class PresenterTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.catalog = CharacterCatalog(StubCharacterSource(),
                                        JsonRepository(self.folder / "c.json"))
        self.portraits = PortraitService(StubImageSource(),
                                         FileImageStore(self.folder / "p"))
        self.presenter = GalleryPresenter(self.catalog, self.portraits)

    def test_empty_before_refresh(self):
        self.assertEqual(self.presenter.cards(), [])

    def test_refresh_creates_cards_and_reports_progress(self):
        messages = []
        self.assertIn("3", self.presenter.refresh(messages.append))
        cards = self.presenter.cards()
        self.assertEqual([c.identifier for c in cards],
                         ["test-archer", "test-knight", "test-mage"])
        self.assertIn("Geo", cards[1].facts)
        self.assertTrue(any("3 з 3" in m for m in messages))

    def test_filter_and_sort(self):
        self.presenter.refresh(lambda message: None)
        self.assertEqual([c.identifier for c in self.presenter.cards(element="Pyro")],
                         ["test-mage"])
        self.assertEqual(self.presenter.cards(sort="rarity")[0].identifier, "test-mage")

    def test_portraits_are_downloaded_once(self):
        self.presenter.refresh(lambda message: None)
        ready = []
        result = self.presenter.download_portraits(
            self.presenter.cards(), lambda i, path: ready.append(path),
            lambda message: None)
        self.assertEqual(result, (3, 0))
        self.assertTrue(all(path.is_file() for path in ready))
        again = self.presenter.cards()
        self.assertTrue(all(c.portrait for c in again))
        self.assertEqual(self.presenter.download_portraits(
            again, Mock(), Mock()), (0, 0))

    def test_stops_when_server_is_down(self):
        for number in range(8):
            self.catalog.create(f"Hero {number}", 5, "Bow", "", "http://x/a.png")
        source = Mock(spec=IImageSource)
        source.fetch.side_effect = ValueError("down")
        presenter = GalleryPresenter(
            self.catalog, PortraitService(source, FileImageStore(self.folder / "q")))
        result = presenter.download_portraits(presenter.cards(), Mock(), Mock())
        self.assertEqual(result, (0, 5))

    def test_details(self):
        self.presenter.refresh(lambda message: None)
        self.presenter.cards()
        self.assertEqual(self.presenter.details("test-knight").sections[0].title, "Skills")

    def test_shorten(self):
        self.assertEqual(shorten("a  b"), "a b")
        self.assertEqual(len(shorten("x" * 500, 20)), 20)

    def test_placeholder_is_a_readable_image(self):
        data = placeholder_png("a")
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertNotEqual(data, placeholder_png("b"))


class RunnerTest(unittest.TestCase):
    def run_work(self, work):
        runner, finished = BackgroundRunner(), Mock()
        self.assertTrue(runner.start(work, finished))
        self.assertFalse(runner.start(work, finished))  # one action at a time
        deadline = time.monotonic() + 5
        while runner.busy and time.monotonic() < deadline:
            runner.process()
            time.sleep(0.01)
        return finished.call_args.args

    def test_result(self):
        self.assertEqual(self.run_work(lambda: 7), (7, None))

    def test_error_is_delivered(self):
        result, error = self.run_work(Mock(side_effect=ValueError("no")))
        self.assertIsNone(result)
        self.assertEqual(str(error), "no")


if __name__ == "__main__":
    unittest.main()
