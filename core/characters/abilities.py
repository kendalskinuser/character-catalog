"""Special abilities of characters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .character import Character


class Ability(ABC):
    """Template Method: use() fixes the order, subclasses fill in the steps."""

    name: str
    verb = "uses"

    def use(self, user: Character, target: Character) -> str:
        """Apply the effect, then describe it. Not meant to be overridden."""
        amount = self._apply(user, target)
        return self._report(user, target, amount)

    @abstractmethod
    def _apply(self, user: Character, target: Character) -> int:
        """Change the target and return the amount."""

    def _report(self, user: Character, target: Character, amount: int) -> str:
        return f"{user.name} {self.verb} {self.name} on {target.name}: {amount} damage"


class HealingAbility(Ability):
    """Shared report of all healing abilities."""

    def _report(self, user: Character, target: Character, amount: int) -> str:
        return f"{user.name} {self.verb} {self.name}: {target.name} restores {amount} HP"


class Fireball(Ability):
    """Magic damage that ignores armor."""

    name = "Fireball"
    verb = "casts"

    def _apply(self, user: Character, target: Character) -> int:
        return target.take_damage(user.attack_power + 10, ignore_armor=True)


class DoubleStrike(Ability):
    """Two ordinary hits in a row."""

    name = "Double Strike"

    def _apply(self, user: Character, target: Character) -> int:
        dealt = target.take_damage(user.attack_power)
        if target.is_alive:
            dealt += target.take_damage(user.attack_power)
        return dealt


class HolyLight(HealingAbility):
    """Strong healing of an ally."""

    name = "Holy Light"

    def _apply(self, user: Character, target: Character) -> int:
        return target.heal(35)
