"""Observer pattern: anyone can follow what happens in the game."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class GameEvent:
    kind: str  # "action", "equip", "round" or "undo"
    message: str


class IGameObserver(ABC):
    @abstractmethod
    def on_event(self, event: GameEvent) -> None:
        """React to an event of the game."""


class BattleLog(IGameObserver):
    """Observer that keeps the history of messages."""

    def __init__(self) -> None:
        self.messages: list[str] = []

    def on_event(self, event: GameEvent) -> None:
        self.messages.append(event.message)
