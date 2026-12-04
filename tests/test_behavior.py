import unittest

from core.characters import Character, Game, IGameObserver, Item
from core.text import DocumentBuilder
from tests.test_ui import run
from ui import chars_commands


class StateAndMementoTests(unittest.TestCase):
    def test_defeated_is_final(self):
        hero = Character("A", 10, 0, 5)
        hero.take_damage(100)
        hero.defend()
        hero.stop_defending()
        self.assertFalse(hero.is_alive)

    def test_restore_brings_back_everything(self):
        hero = Character("A", 50, 0, 5)
        memento = hero.create_memento()
        hero.equip(Item("S", "weapon", 5))
        hero.take_damage(100)
        hero.restore(memento)
        self.assertEqual((hero.health, hero.attack_power, hero.is_alive), (50, 5, True))


class ObserverTests(unittest.TestCase):
    def test_subscriber_receives_events(self):
        class Spy(IGameObserver):
            events = []

            def on_event(self, event):
                self.events.append(event.kind)

        game, spy = Game(), Spy()
        game.subscribe(spy)
        game.next_round()
        self.assertEqual(spy.events, ["round"])
        self.assertEqual(game.log, ("--- Round 1 ---",))


class IteratorTests(unittest.TestCase):
    def test_reading_order_and_depth(self):
        root = DocumentBuilder().header("A").paragraph("x").end().paragraph("y").build()
        self.assertEqual([(n.kind, d) for n, d in root],
                         [("root", 0), ("header", 1), ("paragraph", 2), ("paragraph", 1)])


class UndoCommandTests(unittest.TestCase):
    create = ("create char", "Anna", "100", "0", "20", "create char", "Bob", "80", "0", "10")

    def test_undo_restores_health(self):
        output = run(chars_commands, *self.create, "act attack Anna Bob", "undo", "ls char")
        self.assertIn("Bob: HP 80/80", output)

    def test_failed_command_is_not_remembered(self):
        output = run(chars_commands, *self.create, "act attack Anna Nobody", "undo")
        self.assertIn("Nothing to undo", output)
