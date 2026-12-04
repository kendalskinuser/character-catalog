"""Conversion between game objects and data models."""

from dataclasses import asdict, dataclass

from core.characters import Character, DamageAbility, HealAbility, Item

ABILITIES = {"damage": DamageAbility, "heal": HealAbility}


@dataclass
class AbilityEntity:
    name: str
    kind: str
    power: int
    description: str = ""


@dataclass
class ItemEntity:
    name: str
    slot: str
    attack_bonus: int
    armor_bonus: int
    ability_id: str | None
    weapon_type: str = ""


@dataclass
class CharacterEntity:
    name: str
    max_health: int
    armor: int
    attack: int
    health: int
    ability_ids: list[str]
    item_ids: list[str]
    description: str = ""
    weapon_type: str = ""
    rarity: int = 0


def to_state(objects: dict) -> dict:
    """Turn the catalog into plain data; relations are stored as ids."""
    ids = {id(v): k for kind in ("item", "ability") for k, v in objects[kind].items()}
    kinds = {cls: name for name, cls in ABILITIES.items()}
    return {
        "ability": {k: asdict(AbilityEntity(a.name, kinds[type(a)], a.power, a.description))
                    for k, a in objects["ability"].items()},
        "item": {k: asdict(ItemEntity(i.name, i.slot, i.attack_bonus, i.armor_bonus,
                                      ids[id(i.ability)] if i.ability else None,
                                      i.weapon_type))
                 for k, i in objects["item"].items()},
        "char": {k: asdict(CharacterEntity(**asdict(c.stats), health=c.health,
                                           ability_ids=[ids[id(a)] for a in c.learned],
                                           item_ids=[ids[id(i)] for i in c.equipped]))
                 for k, c in objects["char"].items()},
    }


def from_state(state: dict) -> dict:
    """Build new game objects from saved data."""
    try:
        abilities = {k: ABILITIES[d["kind"]](d["name"], d["power"], d.get("description", ""))
                     for k, d in state["ability"].items()}
        items = {}
        for key, raw in state["item"].items():
            e = ItemEntity(**raw)
            ability = abilities[e.ability_id] if e.ability_id else None
            items[key] = Item(e.name, e.slot, e.attack_bonus, e.armor_bonus, ability, e.weapon_type)
        characters = {}
        for key, raw in state["char"].items():
            e = CharacterEntity(**raw)
            character = Character(e.name, e.max_health, e.armor, e.attack,
                                  description=e.description, weapon_type=e.weapon_type,
                                  rarity=e.rarity)
            for ability_id in e.ability_ids:
                character.learn(abilities[ability_id])
            for item_id in e.item_ids:
                character.equip(items[item_id])
            character.take_damage(e.max_health - e.health, ignore_armor=True)
            characters[key] = character
    except (KeyError, TypeError, AttributeError):
        raise ValueError("Saved game data is invalid") from None
    return {"char": characters, "item": items, "ability": abilities}
