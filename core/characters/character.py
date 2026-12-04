"""A game character."""

from ..models import CharacterStats
from .abilities import Ability
from .equipment import Equipment
from .health import Health
from .item import Item
from .memento import CharacterMemento
from .states import CharacterState, DefeatedState, NormalState


class Character:
    """Combines health, equipment and combat stats of one fighter."""

    def __init__(self, name: str, health: int, armor: int, attack_power: int,
                 ability: Ability | None = None, *, description: str = "",
                 weapon_type: str = "", rarity: int = 0) -> None:
        self._stats = CharacterStats(name, health, armor, attack_power,
                                     description, weapon_type, rarity)
        self._health = Health(health)
        self._equipment = Equipment()
        self._learned: list[Ability] = [ability] if ability else []
        self._state: CharacterState = NormalState()

    @property
    def name(self) -> str:
        return self._stats.name

    @property
    def stats(self) -> CharacterStats:
        return self._stats

    @property
    def max_health(self) -> int:
        return self._health.maximum

    @property
    def learned(self) -> list[Ability]:
        return list(self._learned)

    @property
    def equipped(self) -> list[Item]:
        return self._equipment.items

    @property
    def health(self) -> int:
        return self._health.current

    @property
    def is_alive(self) -> bool:
        return self._state.can_act

    @property
    def armor(self) -> int:
        return self._stats.armor + self._equipment.armor_bonus

    @property
    def attack_power(self) -> int:
        return self._stats.attack + self._equipment.attack_bonus

    @property
    def abilities(self) -> dict[str, Ability]:
        """Own ability and abilities granted by items, by name."""
        return {a.name: a for a in [*self._learned, *self._equipment.abilities]}

    def learn(self, ability: Ability) -> None:
        self._learned.append(ability)

    def equip(self, item: Item) -> None:
        wanted = self._stats.weapon_type
        if item.weapon_type and wanted and item.weapon_type != wanted:
            raise ValueError(f"{self.name} uses {wanted}, not {item.weapon_type}")
        self._equipment.put_on(item)

    def has_item(self, item: Item) -> bool:
        return self._equipment.has(item)

    def defend(self) -> None:
        self._state = self._state.defend()

    def stop_defending(self) -> None:
        self._state = self._state.relax()

    def take_damage(self, amount: int, ignore_armor: bool = False) -> int:
        """Apply armor and defence, then return the damage dealt."""
        if not ignore_armor:
            amount = max(1, amount - self.armor)
        dealt = self._health.reduce(self._state.modify_damage(amount))
        if self._health.current == 0:
            self._state = DefeatedState()
        return dealt

    def heal(self, amount: int) -> int:
        if not self.is_alive:
            raise ValueError(f"{self.name} is defeated")
        return self._health.restore(amount)

    def create_memento(self) -> CharacterMemento:
        return CharacterMemento(self.health, tuple(self._learned),
                                tuple(self._equipment.items), self._state)

    def restore(self, memento: CharacterMemento) -> None:
        self._health = Health(self.max_health)
        self._health.reduce(self.max_health - memento._health)
        self._learned = list(memento._learned)
        self._equipment = Equipment()
        for item in memento._items:
            self._equipment.put_on(item)
        self._state = memento._state

    def __str__(self) -> str:
        return (f"{self.name}: HP {self.health}/{self._health.maximum}, "
                f"armor {self.armor}, attack {self.attack_power}")
