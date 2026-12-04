"""Offline stub with invented test characters, for work without the server."""

from copy import deepcopy

from core.catalog import ICharacterSource

DATA = {
    "test-knight": {"name": "Test Knight", "title": "Sample hero", "vision": "Geo",
                    "weapon": "Claymore", "nation": "Testland", "rarity": 4,
                    "description": "Invented character for offline testing.",
                    "skillTalents": [{"name": "Stone Wall", "unlock": "Skill",
                                      "description": "Blocks an attack."}]},
    "test-mage": {"name": "Test Mage", "vision": "Pyro", "weapon": "Catalyst",
                  "rarity": 5, "description": "Invented character for offline testing."},
    "test-archer": {"name": "Test Archer", "vision": "Anemo", "weapon": "Bow",
                    "rarity": 4, "description": "Invented character for offline testing."},
}


class StubCharacterSource(ICharacterSource):
    def character_ids(self) -> list[str]:
        return list(DATA)

    def character_json(self, identifier: str) -> object:
        if identifier not in DATA:
            raise ValueError(f"Unknown test character: {identifier}")
        return deepcopy(DATA[identifier])

    def portrait_url(self, identifier: str) -> str:
        return ""
