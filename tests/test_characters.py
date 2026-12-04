import unittest
from unittest.mock import Mock

from core.characters import (Ability, Character, DamageAbility, DoubleStrike, Fireball, Game,
                             HealAbility, HolyLight, Item)


def make(name="Anna", health=100, armor=5, attack=20, ability=None):
    return Character(name, health, armor, attack, ability)


class CharacterTests(unittest.TestCase):
    def test_armor_reduces_damage(self):
        # Arrange
        hero = make()
        # Act
        dealt = hero.take_damage(20)
        # Assert
        self.assertEqual((dealt, hero.health), (15, 85))

    def test_minimum_damage_is_one(self):
        self.assertEqual(make(armor=50).take_damage(3), 1)

    def test_defence_halves_damage(self):
        hero = make()
        hero.defend()
        self.assertEqual(hero.take_damage(25), 10)

    def test_health_stays_in_bounds(self):
        hero = make()
        hero.take_damage(30, ignore_armor=True)
        self.assertEqual(hero.heal(500), 30)
        hero.take_damage(500)
        self.assertEqual(hero.health, 0)
        self.assertFalse(hero.is_alive)

    def test_defeated_cannot_be_healed(self):
        hero = make()
        hero.take_damage(500)
        with self.assertRaises(ValueError):
            hero.heal(10)

    def test_item_in_same_slot_is_replaced(self):
        hero = make()
        old, new = Item("Old", "weapon", 5), Item("New", "weapon", 8)
        hero.equip(old)
        hero.equip(new)
        self.assertEqual(hero.attack_power, 28)
        self.assertFalse(hero.has_item(old))

    def test_item_grants_ability_and_armor(self):
        hero = make()
        hero.equip(Item("Staff", "weapon", armor_bonus=2, ability=HolyLight()))
        self.assertIn("Holy Light", hero.abilities)
        self.assertEqual(hero.armor, 7)

    def test_abilities_change_health(self):
        cases = [(Fireball(), 70), (DoubleStrike(), 70), (DamageAbility("D", 40), 60)]
        for ability, expected in cases:
            with self.subTest(ability=ability.name):
                user, target = make("A"), make("B")
                ability.use(user, target)
                self.assertEqual(target.health, expected)

    def test_healing_ability(self):
        target = make()
        target.take_damage(50, ignore_armor=True)
        HealAbility("H", 20).use(make("B"), target)
        self.assertEqual(target.health, 70)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.anna, self.bob = make("Anna"), make("Bob")
        self.game.add_character(self.anna)
        self.game.add_character(self.bob)

    def test_attack_changes_target_and_log(self):
        self.game.attack("Anna", "Bob")
        self.assertEqual(self.bob.health, 85)
        self.assertIn("Anna attacks Bob", self.game.log[-1])

    def test_duplicate_and_unknown_names(self):
        with self.assertRaises(ValueError):
            self.game.add_character(make("Anna"))
        with self.assertRaises(ValueError):
            self.game.attack("Anna", "Nobody")

    def test_defeated_cannot_act(self):
        self.anna.take_damage(500)
        with self.assertRaises(ValueError):
            self.game.attack("Anna", "Bob")

    def test_ability_is_called_once(self):
        ability = Mock(spec=Ability)
        ability.name = "Mocked"
        ability.use.return_value = "done"
        self.anna.learn(ability)
        self.game.use_ability("Anna", "Mocked", "Bob")
        ability.use.assert_called_once_with(self.anna, self.bob)

    def test_unknown_ability(self):
        with self.assertRaises(ValueError):
            self.game.use_ability("Anna", "Nothing", "Bob")
