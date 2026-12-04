"""Offline stub with invented test characters, for work without the server."""

from base64 import b64decode
from copy import deepcopy

from core.catalog import ICharacterSource
from core.portraits import IImageSource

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
        return f"stub://{identifier}"


# a 1x1 pixel PNG
PIXEL = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


class StubImageSource(IImageSource):
    def fetch(self, url: str) -> bytes:
        if not url.startswith("stub://"):
            raise ValueError("Real links are not downloaded in offline mode")
        return PIXEL
