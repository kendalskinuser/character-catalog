import io
import unittest
import urllib.error
from unittest.mock import Mock, patch

from core.character_sheet import build_sheet
from core.genshin import create_character, create_weapon
from data import chars_mapper
from data.repository import IRepository
from infra.api import GenshinApi, UrllibHttpClient
from tests.fixtures import BASE, StubHttpClient
from tests.test_ui import FakeDisplayer, StubReader
from ui import chars_commands
from ui.interpreter import Interpreter, Terminal


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.api = GenshinApi(StubHttpClient())

    def test_lists(self):
        self.assertEqual(self.api.character_ids(), ["albedo", "amber"])
        self.assertEqual(self.api.weapon_ids()[0], "dull-blade")

    def test_parses_character(self):
        info = self.api.character("albedo")
        self.assertEqual((info.name, info.rarity, info.weapon_type), ("Albedo", 5, "Sword"))
        self.assertEqual(info.skills[0].name, "Solar Isotoma")

    def test_attack_given_as_text_is_parsed(self):
        self.assertEqual(self.api.weapon("hunters-bow").base_attack, 23)

    def test_invalid_response(self):
        api = GenshinApi(StubHttpClient({f"{BASE}/characters/x": {"title": "?"}}))
        with self.assertRaises(ValueError):
            api.character("x")

    def test_network_error_becomes_value_error(self):
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            with self.assertRaises(ValueError):
                UrllibHttpClient().get_json(BASE)

    def test_http_client_reads_json(self):
        with patch("urllib.request.urlopen", return_value=io.BytesIO(b'["a"]')):
            self.assertEqual(UrllibHttpClient().get_json(BASE), ["a"])


class TranslationTests(unittest.TestCase):
    def setUp(self):
        self.api = GenshinApi(StubHttpClient())
        self.hero = create_character(self.api.character("albedo"))

    def test_stats_are_in_range_and_repeatable(self):
        again = create_character(self.api.character("albedo"))
        self.assertEqual(self.hero.stats, again.stats)
        self.assertTrue(100 <= self.hero.max_health <= 130)
        self.assertIn("Solar Isotoma", self.hero.abilities)

    def test_matching_weapon_adds_attack(self):
        before = self.hero.attack_power
        self.hero.equip(create_weapon(self.api.weapon("dull-blade")))
        self.assertEqual(self.hero.attack_power, before + 23)

    def test_wrong_weapon_type_is_rejected(self):
        with self.assertRaises(ValueError):
            self.hero.equip(create_weapon(self.api.weapon("hunters-bow")))

    def test_sheet_contains_state(self):
        self.hero.equip(create_weapon(self.api.weapon("dull-blade")))
        sheet = build_sheet(self.hero)
        for part in ("ALBEDO", "An alchemist.", "Solar Isotoma", "Dull Blade"):
            self.assertIn(part, sheet.render())
        self.assertIn("  Equipment", sheet.contents())

    def test_profile_survives_saving(self):
        ability = self.hero.learned[0]
        objects = {"char": {"c1": self.hero}, "item": {}, "ability": {"a1": ability}}
        copy = chars_mapper.from_state(chars_mapper.to_state(objects))["char"]["c1"]
        self.assertEqual(copy.stats, self.hero.stats)


class RemoteCommandTests(unittest.TestCase):
    def run_lines(self, *lines):
        displayer = FakeDisplayer()
        terminal = Terminal(StubReader(*lines), displayer)
        commands = chars_commands.commands(terminal, Mock(spec=IRepository),
                                           GenshinApi(StubHttpClient()))
        Interpreter(commands, terminal).run()
        return "\n".join(displayer.lines)

    def test_list_import_equip_and_show(self):
        output = self.run_lines("remote characters", "remote weapons", "import char albedo",
                                "import weapon dull-blade", "add --char_id c1 --id i1",
                                "show c1")
        self.assertIn("amber", output)
        self.assertIn("ALBEDO", output)
        self.assertIn("Dull Blade", output)

    def test_second_import_is_rejected(self):
        output = self.run_lines("import char albedo", "import char albedo", "ls ability")
        self.assertIn("already taken", output)
        self.assertNotIn("[a2]", output)

    def test_unknown_id(self):
        self.assertIn("Error", self.run_lines("import char nobody"))
