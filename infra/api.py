"""Requests to the remote Genshin Impact API."""

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from urllib.parse import quote

from core.catalog import ICharacterSource
from core.portraits import IImageSource
from core.models import CharacterInfo, SkillInfo, WeaponInfo


class IHttpClient(ABC):
    @abstractmethod
    def get_json(self, url: str):
        """Return the decoded JSON answer. Raise ValueError on failure."""


class UrllibHttpClient(IHttpClient, IImageSource):
    def fetch(self, url: str) -> bytes:
        if not url.startswith(("http://", "https://")):
            raise ValueError("Only http and https links are supported")
        request = urllib.request.Request(url, headers={"User-Agent": "student-project"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read(5_000_001)
        except (urllib.error.URLError, OSError, ValueError) as error:
            raise ValueError(f"Download failed: {error}") from None

    def get_json(self, url: str):
        request = urllib.request.Request(url, headers={"User-Agent": "student-project"})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.load(response)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            raise ValueError(f"Request failed: {error}") from None


class GenshinApi(ICharacterSource):
    """Reads characters and weapons and converts them into models."""

    def __init__(self, client: IHttpClient,
                 base_url: str = "https://genshin.jmp.blue") -> None:
        self._client = client
        self._base = base_url

    def character_ids(self) -> list[str]:
        return self._ids("characters")

    def weapon_ids(self) -> list[str]:
        return self._ids("weapons")

    def character(self, identifier: str) -> CharacterInfo:
        data = self._get("characters", identifier)
        try:
            skills = tuple(SkillInfo(s["name"], s.get("description", ""))
                           for s in data.get("skillTalents", []))
            return CharacterInfo(data["name"], int(data["rarity"]), data["weapon"],
                                 data.get("description", ""), skills)
        except (KeyError, TypeError, AttributeError, ValueError):
            raise ValueError("Unexpected character data from the API") from None

    def weapon(self, identifier: str) -> WeaponInfo:
        data = self._get("weapons", identifier)
        try:
            return WeaponInfo(data["name"], data["type"], int(data["rarity"]),
                              int(float(data["baseAttack"])))
        except (KeyError, TypeError, ValueError):
            raise ValueError("Unexpected weapon data from the API") from None

    def character_json(self, identifier: str) -> object:
        return self._get("characters", identifier)

    def portrait_url(self, identifier: str) -> str:
        return f"{self._base}/characters/{quote(identifier, safe='')}/portrait"

    def _ids(self, kind: str) -> list[str]:
        data = self._client.get_json(f"{self._base}/{kind}")
        if not isinstance(data, list):
            raise ValueError("Unexpected list from the API")
        return [str(value) for value in data]

    def _get(self, kind: str, identifier: str):
        return self._client.get_json(f"{self._base}/{kind}/{quote(identifier, safe='')}")
