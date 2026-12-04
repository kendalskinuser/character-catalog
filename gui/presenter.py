"""State and actions of the window. It does not import tkinter, so it is testable."""

from dataclasses import dataclass
from pathlib import Path

from core.catalog import CharacterCatalog, Query
from core.portraits import PortraitService
from core.profiles import CharacterProfile
from core.view_models import CharacterViewModel, to_view_model

SUMMARY_LENGTH = 140
MAX_FAILURES_IN_ROW = 5


@dataclass(frozen=True)
class CardViewModel:
    """Everything one card of the list shows."""

    identifier: str
    name: str
    stars: str
    color: str
    facts: str
    summary: str
    image_url: str
    portrait: Path | None


def shorten(text: str, limit: int = SUMMARY_LENGTH) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


class GalleryPresenter:
    def __init__(self, catalog: CharacterCatalog, portraits: PortraitService) -> None:
        self._catalog = catalog
        self._portraits = portraits
        self._profiles: dict[str, CharacterProfile] = {}

    def cards(self, name: str = "", element: str = "",
              sort: str = "name") -> list[CardViewModel]:
        """Cards of locally known characters. No requests to the server."""
        found = self._catalog.search(Query(name=name.strip(), element=element, sort=sort))
        self._profiles.update({p.identifier: p for p in found})
        return [self._card(p) for p in found]

    def details(self, identifier: str) -> CharacterViewModel:
        return to_view_model(self._profiles[identifier])

    def refresh(self, report) -> str:
        """Load the list and descriptions from the server. Return a summary."""
        report("Отримую список персонажів...")
        self._catalog.update()
        loaded, failed = self._catalog.load_details(
            lambda number, total: report(f"Завантажую описи: {number} з {total}"))
        message = f"Оновлено персонажів: {loaded}"
        return f"{message}, з помилкою: {len(failed)}" if failed else message

    def download_portraits(self, cards: list[CardViewModel], ready,
                           report) -> tuple[int, int]:
        """Download missing portraits. Return numbers of downloaded and failed."""
        missing = [c for c in cards if c.image_url and c.portrait is None]
        done = failed = in_row = 0
        for number, card in enumerate(missing, start=1):
            report(f"Завантажую портрети: {number} з {len(missing)}")
            try:
                path, _ = self._portraits.get(card.identifier, card.image_url)
            except (OSError, ValueError):
                failed += 1
                in_row += 1
                if in_row == MAX_FAILURES_IN_ROW:  # the server is probably down
                    break
                continue
            done += 1
            in_row = 0
            ready(card.identifier, path)
        return done, failed

    def _card(self, profile: CharacterProfile) -> CardViewModel:
        view = to_view_model(profile)
        facts = "   ".join(value for value in (profile.element, profile.weapon_type,
                                              profile.nation) if value)
        return CardViewModel(
            profile.identifier, view.heading, "\u2605" * profile.rarity, view.color,
            facts, shorten(view.description), profile.image_url,
            self._portraits.cached(profile.identifier, profile.image_url))
