"""Offline stub with invented test characters, for work without the server."""

from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
from struct import pack
from zlib import compress, crc32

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
        return f"stub://portrait/{identifier}"


# a 1x1 pixel PNG
PIXEL = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


class StubImageSource(IImageSource):
    def fetch(self, url: str) -> bytes:
        if not url.startswith("stub://"):
            raise ValueError("Real links are not downloaded in offline mode")
        return placeholder_png(url)


def placeholder_png(seed: str, width: int = 96, height: int = 120) -> bytes:
    """Draw a simple silhouette on a color that depends on the text."""
    background = bytes(60 + value % 140 for value in sha256(seed.encode()).digest()[:3])
    figure = bytes((240, 240, 240))
    rows = bytearray()
    for y in range(height):
        rows.append(0)  # PNG filter type of the row
        for x in range(width):
            head = (x - width / 2) ** 2 + (y - height * 0.35) ** 2 <= (width * 0.2) ** 2
            body = ((x - width / 2) / (width * 0.35)) ** 2 + (
                (y - height) / (height * 0.38)) ** 2 <= 1
            rows += figure if head or body else background

    def chunk(kind: bytes, data: bytes) -> bytes:
        return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))

    header = pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8 bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", compress(bytes(rows))) + chunk(b"IEND", b""))
