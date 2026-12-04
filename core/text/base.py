"""Abstractions of the structured text."""

from abc import ABC, abstractmethod
from copy import deepcopy
from itertools import count

from .iterator import DepthFirstIterator


class IText(ABC):
    """Interface of everything that can be shown as text."""

    _ids = count(1)
    kind = ""

    def __init__(self) -> None:
        self.id = next(IText._ids)

    @property
    def name(self) -> str:
        """Name used to address the element in commands."""
        return self.kind

    @abstractmethod
    def render(self) -> str:
        """Return the element as a string."""

    def clone(self) -> "IText":
        """Prototype: a deep copy with new identifiers."""
        copy = deepcopy(self)
        for node, _ in copy:
            node.id = next(IText._ids)
        return copy

    def __iter__(self) -> DepthFirstIterator:
        return DepthFirstIterator(self)

    def contents(self, depth: int = 0) -> list[str]:
        """Return table of contents lines; most elements have none."""
        return []

    def __str__(self) -> str:
        return self.render()


class Leaf(IText, ABC):
    """An element without children that holds its own content."""

    def __init__(self, model) -> None:
        super().__init__()
        self._model = model

    @property
    def model(self):
        return self._model


class Container(IText, ABC):
    """An element that consists of other elements."""

    def __init__(self) -> None:
        super().__init__()
        self._children: list[IText] = []

    @property
    def children(self) -> tuple[IText, ...]:
        return tuple(self._children)

    def add(self, child: IText) -> None:
        self._children.append(child)

    def remove(self, index: int) -> IText:
        self._check(index)
        return self._children.pop(index)

    def move(self, source: int, target: int) -> None:
        self._check(source)
        self._check(target)
        self._children.insert(target, self._children.pop(source))

    def render(self) -> str:
        return "\n".join(child.render() for child in self._children)

    def contents(self, depth: int = 0) -> list[str]:
        return [line for child in self._children for line in child.contents(depth)]

    def _check(self, index: int) -> None:
        if not 0 <= index < len(self._children):
            raise IndexError(f"No element at index {index}")
