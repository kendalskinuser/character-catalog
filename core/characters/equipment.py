"""Items worn by a character."""

from .abilities import Ability
from .item import Item


class Equipment:
    """Holds one item per slot and sums up their bonuses."""

    def __init__(self) -> None:
        self._items: dict[str, Item] = {}

    @property
    def items(self) -> list[Item]:
        return list(self._items.values())

    def put_on(self, item: Item) -> None:
        self._items[item.slot] = item

    @property
    def attack_bonus(self) -> int:
        return sum(item.attack_bonus for item in self._items.values())

    @property
    def armor_bonus(self) -> int:
        return sum(item.armor_bonus for item in self._items.values())

    @property
    def abilities(self) -> list[Ability]:
        return [item.ability for item in self._items.values() if item.ability]

    def has(self, item: Item) -> bool:
        return self._items.get(item.slot) is item
