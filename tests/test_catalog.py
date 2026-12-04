import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from cli.app import build_cli
from cli.graphics import ConsoleRenderer
from core.catalog import CharacterCatalog
from data.repository import JsonRepository
from tests.fixtures import NoPortraits
from infra.api import GenshinApi
from tests.fixtures import StubHttpClient


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "c.json"
        self.output = []
        self.answers = []

    def cli(self, source=None):
        catalog = CharacterCatalog(source or GenshinApi(StubHttpClient()),
                                   JsonRepository(self.path))
        return build_cli(catalog, ConsoleRenderer(self.output.append),
                         lambda prompt: self.answers.pop(0), NoPortraits())

    def text(self):
        return "\n".join(self.output)

    def test_update_list_and_show_with_image_link(self):
        cli = self.cli()
        for line in ("update", "list", "show albedo"):
            cli.exec_command(line)
        self.assertIn("amber", self.text())
        self.assertIn("https://genshin.jmp.blue/characters/albedo/portrait", self.text())

    def test_created_character_survives_restart(self):
        self.answers = ["My Hero", "5", "sword", "Brave", ""]
        self.cli().exec_command("create")
        self.cli().exec_command("show my-hero")
        self.assertIn("Brave", self.text())

    def test_invalid_input_saves_nothing(self):
        self.answers = ["X", "9", "sword", "", ""]
        self.cli().exec_command("create")
        self.assertIn("Rarity", self.text())
        self.assertFalse(self.path.exists())

    def test_delete(self):
        self.answers = ["Hero", "4", "bow", "", ""]
        cli = self.cli()
        for line in ("create", "delete hero", "list"):
            cli.exec_command(line)
        self.assertIn("empty", self.text())

    def test_server_error_keeps_old_list(self):
        self.cli().exec_command("update")
        source = Mock()
        source.character_ids.side_effect = ValueError("offline")
        cli = self.cli(source)
        cli.exec_command("update")
        cli.exec_command("list")
        self.assertIn("offline", self.text())
        self.assertIn("amber", self.text())

    def test_exit_unknown_and_broken_lines(self):
        cli = self.cli()
        self.assertTrue(cli.exec_command("nothing"))
        self.assertTrue(cli.exec_command('show "x'))
        self.assertFalse(cli.exec_command("exit"))
        self.assertIn("Unknown command", self.text())

    def test_duplicate_strategy_is_rejected(self):
        from cli.strategies import InfrastructureStrategy
        cli = self.cli()
        with self.assertRaises(ValueError):
            cli.use_strategy(InfrastructureStrategy(cli, Mock(), Mock()))

    def test_control_characters_are_removed(self):
        ConsoleRenderer(self.output.append).message("a\x1b[2J")
        self.assertEqual(self.output, ["a [2J"])
