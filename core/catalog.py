"""Business logic of the catalog. It knows nothing about console or network."""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

from .parsing import CharacterParser
from .profiles import CharacterProfile, Talent

WEAPONS = ("Sword", "Claymore", "Polearm", "Bow", "Catalyst")


class ICharacterSource(ABC):
    """Port for the outside world; implemented in the infrastructure layer."""

    @abstractmethod
    def character_ids(self) -> list[str]: ...

    @abstractmethod
    def character_json(self, identifier: str) -> object: ...

    @abstractmethod
    def portrait_url(self, identifier: str) -> str: ...


@dataclass(frozen=True)
class Query:
    """Search conditions. Empty values mean "any"."""

    name: str = ""
    element: str = ""
    weapon: str = ""
    rarity: int = 0
    sort: str = "name"

    def matches(self, p: CharacterProfile) -> bool:
        return (self.name.lower() in p.name.lower()
                and self.element.lower() in ("", p.element.lower())
                and self.weapon.lower() in ("", p.weapon_type.lower())
                and self.rarity in (0, p.rarity))


SORT_KEYS = {"name": lambda p: p.name.lower(),
             "rarity": lambda p: (-p.rarity, p.name.lower())}


class CharacterCatalog:
    def __init__(self, source: ICharacterSource, repository, key: str = "catalog") -> None:
        self._source = source
        self._repository = repository
        self._key = key
        self._parser = CharacterParser()
        self.remote_ids: list[str] = []
        self.user: dict[str, CharacterProfile] = {}
        self._cache: dict[str, object] = {}  # raw JSON of loaded characters
        self._load()

    def update(self) -> int:
        """Refresh the list of remote characters and drop outdated details."""
        ids = self._source.character_ids()
        previous = self.remote_ids, self._cache
        self.remote_ids, self._cache = ids, {}
        try:
            self._save()
        except (OSError, ValueError):
            self.remote_ids, self._cache = previous
            raise
        return len(ids)

    def load_details(self, progress=None) -> tuple[int, list[str]]:
        """Load all remote characters. Return the count and ids that failed."""
        failed = []
        for number, identifier in enumerate(self.remote_ids, start=1):
            if progress:
                progress(number, len(self.remote_ids))
            try:
                self._remote(identifier)
            except (OSError, ValueError):
                failed.append(identifier)
        self._save()
        return len(self.remote_ids) - len(failed), failed

    def listing(self) -> list[tuple[str, str]]:
        """Return (identifier, source) pairs of everything available."""
        return ([(i, "api") for i in self.remote_ids]
                + [(i, "user") for i in self.user])

    def get(self, identifier: str) -> CharacterProfile:
        if identifier in self.user:
            return self.user[identifier]
        if identifier not in self.remote_ids:
            raise ValueError(f"Unknown character: {identifier}. Try list or update")
        is_new = identifier not in self._cache
        profile = self._remote(identifier)
        if is_new:
            self._save()
        return profile

    def image_url(self, identifier: str) -> str:
        """Link to the portrait without loading the character details."""
        if identifier in self.user:
            return self.user[identifier].image_url
        if identifier not in self.remote_ids:
            raise ValueError(f"Unknown character: {identifier}. Try list or update")
        return self._source.portrait_url(identifier)

    def search(self, query: Query) -> list[CharacterProfile]:
        """Filter and sort the characters whose details are already known."""
        if query.sort not in SORT_KEYS:
            raise ValueError(f"Sort must be one of: {', '.join(SORT_KEYS)}")
        known = [self._remote(i) for i in self.remote_ids if i in self._cache]
        found = [p for p in [*known, *self.user.values()] if query.matches(p)]
        return sorted(found, key=SORT_KEYS[query.sort])

    def create(self, name: str, rarity: int, weapon_type: str, description: str,
               image_url: str) -> CharacterProfile:
        identifier = "-".join(name.lower().split())
        if not identifier:
            raise ValueError("Name cannot be empty")
        if identifier in self.user or identifier in self.remote_ids:
            raise ValueError(f"Character already exists: {identifier}")
        if rarity not in (4, 5):
            raise ValueError("Rarity must be 4 or 5")
        if weapon_type not in WEAPONS:
            raise ValueError(f"Weapon type must be one of: {', '.join(WEAPONS)}")
        if image_url and not image_url.startswith(("http://", "https://")):
            raise ValueError("Image link must start with http:// or https://")
        profile = CharacterProfile(identifier, name.strip(), rarity, weapon_type,
                                   description, image_url, "user")
        self.user[identifier] = profile
        try:
            self._save()
        except (OSError, ValueError):
            del self.user[identifier]
            raise
        return profile

    def delete(self, identifier: str) -> None:
        if identifier not in self.user:
            raise ValueError("Only characters created by you can be deleted")
        profile = self.user.pop(identifier)
        try:
            self._save()
        except (OSError, ValueError):
            self.user[identifier] = profile
            raise

    def _remote(self, identifier: str) -> CharacterProfile:
        """Parse a character; only valid data gets into the cache."""
        data = (self._cache[identifier] if identifier in self._cache
                else self._source.character_json(identifier))
        profile = self._parser.parse(identifier, data, self._source.portrait_url(identifier))
        self._cache[identifier] = data
        return profile

    def _save(self) -> None:
        self._repository.save(self._key, {
            "remote_ids": self.remote_ids,
            "user": [asdict(profile) for profile in self.user.values()],
            "cache": self._cache})

    def _load(self) -> None:
        if self._key not in self._repository.names():
            return
        state = self._repository.load(self._key)
        try:
            self.remote_ids = [str(i) for i in state["remote_ids"]]
            self._cache = dict(state.get("cache", {}))
            profiles = [CharacterProfile(**{**raw, "talents": tuple(
                Talent(**t) for t in raw.get("talents", []))}) for raw in state["user"]]
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError("Saved catalog data is invalid") from None
        self.user = {profile.identifier: profile for profile in profiles}
