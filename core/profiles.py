"""Domain models of the catalog."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Talent:
    name: str
    unlock: str
    description: str
    kind: str  # "active", "passive" or "constellation"


@dataclass(frozen=True)
class CharacterProfile:
    """Everything the catalog knows about one character."""

    identifier: str
    name: str
    rarity: int
    weapon_type: str
    description: str
    image_url: str
    source: str  # "api" or "user"
    title: str = ""
    element: str = ""
    nation: str = ""
    talents: tuple[Talent, ...] = ()
