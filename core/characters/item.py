"""Equipment of characters."""

from dataclasses import dataclass

from .abilities import Ability


@dataclass(frozen=True)
class Item:
    """An item that changes stats and may grant an ability."""

    name: str
    slot: str
    attack_bonus: int = 0
    armor_bonus: int = 0
    ability: Ability | None = None
    weapon_type: str = ""
