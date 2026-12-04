"""The character catalog: remote ids and characters created by the user."""

from dataclasses import asdict, dataclass

WEAPONS = ("Sword", "Claymore", "Polearm", "Bow", "Catalyst")


@dataclass(frozen=True)
class CatalogEntry:
    identifier: str
    name: str
    rarity: int
    weapon_type: str
    description: str
    image_url: str
    source: str  # "api" or "user"


class CharacterCatalog:
    """Business rules of the catalog. It knows nothing about console or network."""

    def __init__(self, source, repository, key: str = "catalog") -> None:
        self._source = source
        self._repository = repository
        self._key = key
        self.remote_ids: list[str] = []
        self.user: dict[str, CatalogEntry] = {}
        self._load()

    def update(self) -> int:
        """Refresh the list of remote characters and save it."""
        self.remote_ids = self._source.character_ids()
        self._save()
        return len(self.remote_ids)

    def listing(self) -> list[tuple[str, str]]:
        """Return (identifier, source) pairs of everything available."""
        return ([(i, "api") for i in self.remote_ids]
                + [(i, "user") for i in self.user])

    def get(self, identifier: str) -> CatalogEntry:
        if identifier in self.user:
            return self.user[identifier]
        if identifier not in self.remote_ids:
            raise ValueError(f"Unknown character: {identifier}. Try list or update")
        info = self._source.character(identifier)
        return CatalogEntry(identifier, info.name, info.rarity, info.weapon_type,
                            info.description,
                            self._source.portrait_url(identifier), "api")

    def create(self, name: str, rarity: int, weapon_type: str, description: str,
               image_url: str) -> CatalogEntry:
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
        entry = CatalogEntry(identifier, name.strip(), rarity, weapon_type, description,
                             image_url, "user")
        self.user[identifier] = entry
        try:
            self._save()
        except (OSError, ValueError):
            del self.user[identifier]
            raise
        return entry

    def delete(self, identifier: str) -> None:
        if identifier not in self.user:
            raise ValueError("Only characters created by you can be deleted")
        entry = self.user.pop(identifier)
        try:
            self._save()
        except (OSError, ValueError):
            self.user[identifier] = entry
            raise

    def _save(self) -> None:
        self._repository.save(self._key, {
            "remote_ids": self.remote_ids,
            "user": [asdict(entry) for entry in self.user.values()]})

    def _load(self) -> None:
        if self._key not in self._repository.names():
            return
        state = self._repository.load(self._key)
        try:
            self.remote_ids = [str(i) for i in state["remote_ids"]]
            entries = [CatalogEntry(**raw) for raw in state["user"]]
        except (KeyError, TypeError):
            raise ValueError("Saved catalog data is invalid") from None
        self.user = {entry.identifier: entry for entry in entries}
