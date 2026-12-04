"""Shared test data (fixtures) shaped like the API responses."""

from infra.api import IHttpClient

BASE = "https://genshin.jmp.blue"

RESPONSES = {
    f"{BASE}/characters": ["albedo", "amber"],
    f"{BASE}/weapons": ["dull-blade", "hunters-bow"],
    f"{BASE}/characters/albedo": {
        "name": "Albedo", "rarity": 5, "vision": "Geo", "weapon": "Sword",
        "description": "An alchemist.",
        "skillTalents": [{"name": "Solar Isotoma", "description": "Creates a flower."}],
    },
    f"{BASE}/weapons/dull-blade": {
        "name": "Dull Blade", "type": "Sword", "rarity": 1, "baseAttack": 23,
        "passiveName": "-", "passiveDesc": "-",
    },
    f"{BASE}/weapons/hunters-bow": {
        "name": "Hunter's Bow", "type": "Bow", "rarity": 1, "baseAttack": "23",
    },
}


class StubHttpClient(IHttpClient):
    """Stub: answers by URL without any network."""

    def __init__(self, responses=None):
        self._responses = RESPONSES if responses is None else responses

    def get_json(self, url):
        if url not in self._responses:
            raise ValueError(f"Not found: {url}")
        return self._responses[url]


class NoPortraits:
    """Stub of PortraitService for tests that do not deal with images."""

    def cached(self, identifier, url):
        return None
