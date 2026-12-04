import unittest

from core.text import Header, Image, Link, Paragraph, Root


class TextTests(unittest.TestCase):
    def test_leaves_render(self):
        self.assertEqual(Paragraph("a").render(), "a")
        self.assertEqual(Link("a", "u").render(), "a <u>")
        self.assertEqual(Image("a", "p").render(), "[Image: a (p)]")

    def test_nested_render_and_contents(self):
        root, top, sub = Root(), Header("Top", 0), Header("Sub", 1)
        sub.add(Paragraph("body"))
        top.add(sub)
        root.add(top)
        self.assertEqual(root.render(), "TOP\n  SUB\nbody")
        self.assertEqual(root.contents(), ["Top", "  Sub"])

    def test_move_and_remove(self):
        root = Root()
        for letter in "abc":
            root.add(Paragraph(letter))
        root.move(2, 0)
        root.remove(1)
        self.assertEqual(root.render(), "c\nb")

    def test_wrong_index(self):
        for index in (-1, 0, 5):
            with self.subTest(index=index), self.assertRaises(IndexError):
                Root().remove(index)

    def test_negative_rank(self):
        with self.assertRaises(ValueError):
            Header("x", -1)
