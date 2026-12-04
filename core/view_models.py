"""Data prepared for display. A graphical interface binds to these objects."""

from dataclasses import dataclass

from .profiles import CharacterProfile

ELEMENT_COLORS = {"Pyro": "#e2543d", "Hydro": "#3d8be2", "Anemo": "#4fc3a1",
                  "Electro": "#9b6bd6", "Dendro": "#7cb342", "Cryo": "#7fd0e8",
                  "Geo": "#d4a017"}
DEFAULT_COLOR = "#888888"
SECTION_TITLES = {"active": "Skills", "passive": "Passive talents",
                  "constellation": "Constellations"}


@dataclass(frozen=True)
class SectionViewModel:
    title: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class CharacterViewModel:
    """A ready to show character card: only strings, no rules left to apply."""

    identifier: str
    heading: str
    stars: str
    color: str
    image_url: str
    facts: tuple[tuple[str, str], ...]
    description: str
    sections: tuple[SectionViewModel, ...]


def to_view_model(profile: CharacterProfile) -> CharacterViewModel:
    heading = f"{profile.name} - {profile.title}" if profile.title else profile.name
    sections = []
    for kind, title in SECTION_TITLES.items():
        lines = tuple(f"{t.name}: {t.description}" if t.description else t.name
                      for t in profile.talents if t.kind == kind)
        if lines:
            sections.append(SectionViewModel(title, lines))
    facts = (("Element", profile.element or "-"), ("Weapon", profile.weapon_type or "-"),
             ("Nation", profile.nation or "-"), ("Source", profile.source))
    return CharacterViewModel(
        profile.identifier, heading, "*" * profile.rarity,
        ELEMENT_COLORS.get(profile.element, DEFAULT_COLOR), profile.image_url, facts,
        profile.description or "No description", tuple(sections))
