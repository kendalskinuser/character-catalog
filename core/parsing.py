"""Turns the JSON of the API into a CharacterProfile."""

from .profiles import CharacterProfile, Talent

# JSON field with a list of talents -> kind of talent
TALENT_FIELDS = {"skillTalents": "active", "passiveTalents": "passive",
                 "constellations": "constellation"}


class ParseError(ValueError):
    """The data does not have the expected structure."""


class CharacterParser:
    """Required fields: name and rarity. Missing optional fields become empty."""

    def parse(self, identifier: str, data: object, image_url: str) -> CharacterProfile:
        if not isinstance(data, dict):
            raise ParseError("Character data must be a JSON object")
        return CharacterProfile(
            identifier=identifier,
            name=self._required_text(data, "name"),
            rarity=self._rarity(data.get("rarity")),
            weapon_type=self._text(data, "weapon"),
            description=self._text(data, "description"),
            image_url=image_url,
            source="api",
            title=self._text(data, "title"),
            element=self._text(data, "vision"),
            nation=self._text(data, "nation"),
            talents=self._talents(data),
        )

    def _text(self, data: dict, field: str) -> str:
        value = data.get(field)
        return value.strip() if isinstance(value, str) else ""

    def _required_text(self, data: dict, field: str) -> str:
        value = self._text(data, field)
        if not value:
            raise ParseError(f"Missing field: {field}")
        return value

    def _rarity(self, value: object) -> int:
        try:
            rarity = int(value)
        except (TypeError, ValueError, OverflowError):
            raise ParseError("Rarity must be a number") from None
        if not 1 <= rarity <= 5:
            raise ParseError("Rarity must be from 1 to 5")
        return rarity

    def _talents(self, data: dict) -> tuple[Talent, ...]:
        talents = []
        for field, kind in TALENT_FIELDS.items():
            items = data.get(field)
            # the API sometimes has no list; broken entries are skipped
            for raw in items if isinstance(items, list) else []:
                if isinstance(raw, dict) and self._text(raw, "name"):
                    talents.append(Talent(self._text(raw, "name"), self._text(raw, "unlock"),
                                          self._text(raw, "description"), kind))
        return tuple(talents)
