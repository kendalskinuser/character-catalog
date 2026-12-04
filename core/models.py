"""Pure data models without behaviour."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CharacterStats:
    name: str
    max_health: int
    armor: int
    attack: int
    description: str = ""
    weapon_type: str = ""
    rarity: int = 0


@dataclass(frozen=True)
class HeaderModel:
    title: str
    rank: int


@dataclass(frozen=True)
class ParagraphModel:
    content: str


@dataclass(frozen=True)
class LinkModel:
    content: str
    url: str


@dataclass(frozen=True)
class ImageModel:
    content: str
    path: str


@dataclass(frozen=True)
class SkillInfo:
    name: str
    description: str


@dataclass(frozen=True)
class CharacterInfo:
    name: str
    rarity: int
    weapon_type: str
    description: str
    skills: tuple[SkillInfo, ...]


@dataclass(frozen=True)
class WeaponInfo:
    name: str
    weapon_type: str
    rarity: int
    base_attack: int
