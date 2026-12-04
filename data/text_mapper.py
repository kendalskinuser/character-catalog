"""Conversion between the text tree and plain data."""

from dataclasses import asdict
from itertools import count

from core.text import Container, Header, Image, IText, Link, Paragraph, Root

TYPES = {"header": Header, "paragraph": Paragraph, "link": Link, "image": Image}


def to_state(node: IText) -> dict:
    kind = node.kind
    state = {"type": kind, "id": node.id}
    if kind != "root":
        state["data"] = asdict(node.model)
    if isinstance(node, Container):
        state["children"] = [to_state(child) for child in node.children]
    return state


def from_state(state: dict) -> Root:
    """Rebuild the tree, keeping the saved identifiers."""
    used = []

    def build(raw: dict) -> IText:
        node = Root() if raw["type"] == "root" else TYPES[raw["type"]](**raw["data"])
        node.id = raw["id"]
        used.append(node.id)
        for child in raw.get("children", []):
            node.add(build(child))
        return node

    try:
        root = build(state)
        IText._ids = count(max(used) + 1)
    except (KeyError, TypeError, AttributeError):
        raise ValueError("Saved document data is invalid") from None
    return root
