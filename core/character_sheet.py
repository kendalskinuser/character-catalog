"""Representation of a character as structured text."""

from .characters import Character
from .text import Container, DocumentBuilder, TextFactory


def build_sheet(character: Character, factory: TextFactory | None = None) -> Container:
    stats = character.stats
    sections = {
        "State": [f"HP {character.health}/{character.max_health}, armor {character.armor}, "
                  f"attack {character.attack_power}",
                  f"Rarity: {stats.rarity or '-'}, weapon type: {stats.weapon_type or '-'}"],
        "Description": [stats.description] if stats.description else [],
        "Abilities": [f"{a.name}: {getattr(a, 'description', '') or '-'}"
                      for a in character.abilities.values()],
        "Equipment": [f"{i.name} (attack +{i.attack_bonus}, armor +{i.armor_bonus})"
                      for i in character.equipped],
    }
    builder = DocumentBuilder(factory).header(character.name)
    for title, lines in sections.items():
        builder.header(title)
        for line in lines or ["-"]:
            builder.paragraph(line)
        builder.end()
    return builder.build()
