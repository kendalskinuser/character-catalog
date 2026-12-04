"""Memento pattern: a snapshot of the changeable part of a character."""

from dataclasses import dataclass

from .abilities import Ability
from .item import Item
from .states import CharacterState


@dataclass(frozen=True)
class CharacterMemento:
    """Only Character creates and reads the content of this object."""

    _health: int
    _learned: tuple[Ability, ...]
    _items: tuple[Item, ...]
    _state: CharacterState
