import tempfile
import unittest
from pathlib import Path

from core.text import DocumentBuilder, HtmlTextFactory, PlainTextFactory
from data import text_mapper
from tests.test_ui import run
from ui import text_commands


class BuilderTests(unittest.TestCase):
    def test_nesting_and_ranks(self):
        root = (DocumentBuilder().header("A").header("B").paragraph("x").end().end()
                .header("C").build())
        self.assertEqual(root.contents(), ["A", "  B", "C"])

    def test_builder_is_reusable(self):
        builder = DocumentBuilder().paragraph("one")
        builder.build()
        self.assertEqual(builder.build().render(), "")

    def test_end_without_section(self):
        with self.assertRaises(ValueError):
            DocumentBuilder().end()


class FactoryTests(unittest.TestCase):
    def setUp(self):
        self.root = (DocumentBuilder().header("T <1>").paragraph("a & b")
                     .link("l", "u").image("i", "p").build())

    def test_html_escapes_content(self):
        html = HtmlTextFactory().convert(self.root).render()
        for part in ("<h1>T &lt;1&gt;</h1>", "<p>a &amp; b</p>", '<a href="u">l</a>',
                     '<img src="p" alt="i">'):
            self.assertIn(part, html)

    def test_conversion_keeps_original(self):
        before = self.root.render()
        HtmlTextFactory().convert(self.root)
        self.assertEqual(self.root.render(), before)
        self.assertEqual(PlainTextFactory().convert(self.root).render(), before)

    def test_html_tree_can_be_saved(self):
        state = text_mapper.to_state(HtmlTextFactory().convert(self.root))
        self.assertEqual(state["children"][0]["type"], "header")


class PrototypeTests(unittest.TestCase):
    def test_clone_is_independent_with_new_ids(self):
        original = DocumentBuilder().header("A").paragraph("x").build().children[0]
        copy = original.clone()
        self.assertEqual(copy.render(), original.render())
        self.assertNotEqual(copy.id, original.id)
        self.assertNotEqual(copy.children[0].id, original.children[0].id)
        copy.remove(0)
        self.assertEqual(len(original.children), 1)


class CommandTests(unittest.TestCase):
    def test_copy_and_html_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.html"
            run(text_commands, "add leaf paragraph", "Hi", "copy paragraph",
                f"export '{path.as_posix()}' --format html")
            self.assertEqual(path.read_text(encoding="utf-8").count("<p>Hi</p>"), 2)

    def test_unknown_format(self):
        self.assertIn("Error", run(text_commands, "export a --format pdf"))
