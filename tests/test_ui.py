import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from data.repository import IRepository
from infra import FileDisplayer, IDisplayer, IReader, Message
from ui import chars_commands, text_commands
from ui.interpreter import Interpreter, Terminal
from ui.parser import parse


class FakeDisplayer(IDisplayer):
    """Fake: remembers the output instead of printing it."""

    def __init__(self):
        self.lines = []

    def show(self, item):
        self.lines.append(item.to_text())


class StubReader(IReader):
    """Stub: returns prepared answers one by one."""

    def __init__(self, *answers):
        self._answers = iter(answers)

    def read(self, prompt):
        return next(self._answers, "exit")


def run(module, *lines, repository=None):
    displayer = FakeDisplayer()
    terminal = Terminal(StubReader(*lines), displayer)
    repository = repository or Mock(spec=IRepository)
    Interpreter(module.commands(terminal, repository), terminal).run()
    return "\n".join(displayer.lines)


class ParserTests(unittest.TestCase):
    def test_arguments_options_and_quotes(self):
        request = parse('add "two words" --id x --whole')
        self.assertEqual(request.args, ["two words"])
        self.assertEqual(request.options, {"id": "x", "whole": True})

    def test_empty_and_broken_line(self):
        self.assertEqual(parse("").name, "")
        with self.assertRaises(ValueError):
            parse('add "x')


class CharsCommandTests(unittest.TestCase):
    create = ("create char", "Anna", "100", "2", "20", "create char", "Bob", "80", "5", "15")

    def test_create_attack_and_list(self):
        output = run(chars_commands, *self.create, "act attack Anna Bob", "ls char")
        self.assertIn("Bob: HP 65/80", output)

    def test_wrong_number_creates_nothing(self):
        output = run(chars_commands, "create char", "Anna", "abc", "ls char")
        self.assertIn("Error", output)
        self.assertIn("Nothing yet", output)

    def test_save_calls_repository_once(self):
        repository = Mock(spec=IRepository)
        run(chars_commands, *self.create, "save one", repository=repository)
        repository.save.assert_called_once()
        name, state = repository.save.call_args.args
        self.assertEqual((name, len(state["char"])), ("one", 2))

    def test_save_without_name_does_not_call_repository(self):
        repository = Mock(spec=IRepository)
        run(chars_commands, "save", repository=repository)
        repository.save.assert_not_called()

    def test_bad_load_keeps_current_state(self):
        repository = Mock(spec=IRepository)
        repository.load.return_value = {}
        output = run(chars_commands, *self.create, "load x", "ls char", repository=repository)
        self.assertIn("invalid", output)
        self.assertIn("[c2] Bob", output)

    def test_disk_error_is_reported(self):
        repository = Mock(spec=IRepository)
        repository.save.side_effect = OSError("disk full")
        output = run(chars_commands, "save x", repository=repository)
        self.assertIn("disk full", output)


class TextCommandTests(unittest.TestCase):
    header = ("add container header", "Intro")

    def test_navigation(self):
        output = run(text_commands, *self.header, "cd Intro", "pwd", "up", "pwd")
        self.assertIn("\n/Intro\n/", output)

    def test_remove_needs_confirmation(self):
        kept = run(text_commands, *self.header, "rm Intro", "n", "print")
        removed = run(text_commands, *self.header, "rm Intro", "y", "print")
        self.assertIn("INTRO", kept)
        self.assertIn("(empty)", removed)

    def test_root_cannot_be_removed(self):
        self.assertIn("root cannot be removed", run(text_commands, "rm"))

    def test_export_and_unknown_command(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            output = run(text_commands, *self.header, f"export '{path.as_posix()}'", "foo")
            self.assertEqual(path.read_text(encoding="utf-8"), "INTRO\n")
        self.assertIn("Unknown command: foo", output)


class DisplayerTests(unittest.TestCase):
    def test_file_displayer(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "m.txt"
            FileDisplayer(path).show(Message("привіт"))
            self.assertEqual(path.read_text(encoding="utf-8"), "привіт\n")
