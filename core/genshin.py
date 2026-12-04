"""Translation of external data into game objects."""

import random

from .characters import Character, DamageAbility, Item
from .models import CharacterInfo, WeaponInfo

# rarity: (health, armor, attack, skill power) ranges; the API has no base stats
RANGES = {4: ((80, 110), (3, 8), (15, 22), (20, 30)),
          5: ((100, 130), (5, 10), (20, 30), (28, 40))}


def create_character(info: CharacterInfo) -> Character:
    """Generate stats by rarity; the same name always gets the same values."""
    generator = random.Random(info.name)
    ranges = RANGES.get(info.rarity, RANGES[4])
    health, armor, attack = (generator.randint(*r) for r in ranges[:3])
    character = Character(info.name, health, armor, attack, description=info.description,
                          weapon_type=info.weapon_type, rarity=info.rarity)
    for skill in info.skills:
        power = generator.randint(*ranges[3])
        character.learn(DamageAbility(skill.name, power, skill.description))
    return character


def create_weapon(info: WeaponInfo) -> Item:
    return Item(info.name, "weapon", attack_bonus=info.base_attack,
                weapon_type=info.weapon_type)
