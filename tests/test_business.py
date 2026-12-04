import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from cli.app import build_cli
from cli.graphics import ConsoleRenderer
from core.catalog import CharacterCatalog, Query
from core.parsing import CharacterParser, ParseError
from core.view_models import DEFAULT_COLOR, to_view_model
from data.repository import JsonRepository
from tests.fixtures import NoPortraits
from infra.stub_source import StubCharacterSource


class ParserTests(unittest.TestCase):
    def parse(self, data):
        return CharacterParser().parse("x", data, "")

    def test_full_data(self):
        profile = self.parse({"name": "A", "rarity": "5", "vision": "Geo",
                              "skillTalents": [{"name": "S"}, {}, "bad"],
                              "passiveTalents": [{"name": "P"}]})
        self.assertEqual((profile.rarity, profile.element), (5, "Geo"))
        self.assertEqual([t.kind for t in profile.talents], ["active", "passive"])

    def test_missing_optional_fields(self):
        profile = self.parse({"name": "A", "rarity": 4, "title": None, "skillTalents": None})
        self.assertEqual((profile.title, profile.talents), ("", ()))

    def test_invalid_data(self):
        for data in (None, [], {}, {"name": "A"}, {"name": "A", "rarity": 9},
                     {"name": "A", "rarity": float("inf")}, {"name": 5, "rarity": 4}):
            with self.subTest(data=data), self.assertRaises(ParseError):
                self.parse(data)

    def test_view_model(self):
        model = to_view_model(self.parse({"name": "A", "title": "T", "rarity": 4,
                                          "skillTalents": [{"name": "S"}]}))
        self.assertEqual((model.heading, model.stars, model.color),
                         ("A - T", "****", DEFAULT_COLOR))
        self.assertEqual(model.sections[0].title, "Skills")


class SearchAndCacheTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repository = JsonRepository(Path(temporary.name) / "c.json")
        self.catalog = CharacterCatalog(StubCharacterSource(), self.repository)
        self.catalog.update()

    def test_search_filters_and_sorts(self):
        self.assertEqual(self.catalog.search(Query()), [])
        self.assertEqual(self.catalog.load_details(), (3, []))
        names = [p.name for p in self.catalog.search(Query(sort="rarity"))]
        self.assertEqual(names, ["Test Mage", "Test Archer", "Test Knight"])
        self.assertEqual([p.name for p in self.catalog.search(Query(element="geo"))],
                         ["Test Knight"])

    def test_cached_character_works_without_server(self):
        self.catalog.get("test-knight")
        offline = Mock()
        offline.character_json.side_effect = ValueError("offline")
        offline.portrait_url.return_value = ""
        again = CharacterCatalog(offline, self.repository)
        self.assertEqual(again.get("test-knight").name, "Test Knight")
        offline.character_json.assert_not_called()

    def test_failed_details_are_reported(self):
        source = StubCharacterSource()
        source.character_json = Mock(return_value={})
        catalog = CharacterCatalog(source, self.repository)
        loaded, failed = catalog.load_details()
        self.assertEqual((loaded, len(failed)), (0, 3))
        self.assertEqual(catalog.search(Query()), [])

    def test_search_command(self):
        output = []
        cli = build_cli(self.catalog, ConsoleRenderer(output.append), Mock(), NoPortraits())
        for line in ("update --details", "search --weapon bow", "search --rarity x"):
            cli.exec_command(line)
        text = "\n".join(output)
        self.assertIn("Test Archer", text)
        self.assertNotIn("Test Mage", text)
        self.assertIn("Rarity must be a number", text)
