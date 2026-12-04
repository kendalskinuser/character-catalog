"""Abilities that the user creates at run time."""

from .abilities import Ability, HealingAbility


class DamageAbility(Ability):
    """Deals fixed damage that ignores armor."""

    def __init__(self, name: str, power: int, description: str = "") -> None:
        self.name = name
        self.power = power
        self.description = description

    def _apply(self, user, target) -> int:
        return target.take_damage(self.power, ignore_armor=True)


class HealAbility(HealingAbility):
    """Restores a fixed amount of health."""

    def __init__(self, name: str, power: int, description: str = "") -> None:
        self.name = name
        self.power = power
        self.description = description

    def _apply(self, user, target) -> int:
        return target.heal(self.power)
