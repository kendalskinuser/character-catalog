"""Objects that carry data to the output."""

from dataclasses import dataclass

from .console import IDisplayable


@dataclass(frozen=True)
class Message(IDisplayable):
    text: str

    def to_text(self) -> str:
        return self.text


@dataclass(frozen=True)
class CharacterDto(IDisplayable):
    identifier: str
    name: str
    health: int
    max_health: int
    armor: int
    attack: int

    def to_text(self) -> str:
        return (f"[{self.identifier}] {self.name}: HP {self.health}/{self.max_health}, "
                f"armor {self.armor}, attack {self.attack}")
