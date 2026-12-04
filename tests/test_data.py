import tempfile
import unittest
from pathlib import Path

from core.characters import Character, DamageAbility, Item
from core.text import Header, Paragraph, Root
from data import chars_mapper, text_mapper
from data.repository import JsonRepository


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "s.json"
        self.repository = JsonRepository(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_characters_round_trip(self):
        fire = DamageAbility("Fire", 30)
        sword = Item("Sword", "weapon", 5, 0, fire)
        hero = Character("Anna", 100, 2, 20)
        hero.learn(fire)
        hero.equip(sword)
        hero.take_damage(40, ignore_armor=True)
        objects = {"char": {"c1": hero}, "item": {"i1": sword}, "ability": {"a1": fire}}
        self.repository.save("x", chars_mapper.to_state(objects))
        loaded = chars_mapper.from_state(self.repository.load("x"))
        copy = loaded["char"]["c1"]
        self.assertEqual((copy.health, copy.attack_power), (60, 25))
        self.assertTrue(copy.has_item(loaded["item"]["i1"]))
        self.assertIs(copy.abilities["Fire"], loaded["ability"]["a1"])

    def test_text_round_trip(self):
        root, header = Root(), Header("Intro")
        header.add(Paragraph("Hello"))
        root.add(header)
        self.repository.save("x", text_mapper.to_state(root))
        copy = text_mapper.from_state(self.repository.load("x"))
        self.assertEqual(copy.render(), root.render())
        self.assertEqual(copy.children[0].id, header.id)
        self.assertGreater(Paragraph("new").id, copy.children[0].children[0].id)

    def test_errors(self):
        with self.assertRaises(ValueError):
            self.repository.load("missing")
        self.path.write_text("{broken")
        with self.assertRaises(ValueError):
            self.repository.save("x", {})
        self.assertEqual(self.path.read_text(), "{broken")
        for mapper in (chars_mapper, text_mapper):
            with self.assertRaises(ValueError):
                mapper.from_state({})


if __name__ == "__main__":
    unittest.main()
