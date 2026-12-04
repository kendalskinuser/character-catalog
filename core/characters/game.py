"""Game flow."""

from .character import Character
from .events import BattleLog, GameEvent, IGameObserver
from .item import Item


class Game:
    """Registers characters, validates actions and keeps the battle log."""

    def __init__(self) -> None:
        self._characters: dict[str, Character] = {}
        self._journal = BattleLog()
        self._observers: list[IGameObserver] = [self._journal]
        self._round = 0

    def subscribe(self, observer: IGameObserver) -> None:
        self._observers.append(observer)

    def record(self, kind: str, message: str) -> None:
        """Notify all observers."""
        event = GameEvent(kind, message)
        for observer in self._observers:
            observer.on_event(event)

    @property
    def log(self) -> tuple[str, ...]:
        """Read-only copy of the battle log."""
        return tuple(self._journal.messages)

    def add_character(self, character: Character) -> None:
        if character.name in self._characters:
            raise ValueError(f"{character.name} is already in the game")
        self._characters[character.name] = character

    def reset(self, characters: list[Character]) -> None:
        """Replace all characters, for example after loading."""
        self._characters = {c.name: c for c in characters}
        self._journal.messages.clear()
        self._round = 0

    def next_round(self) -> None:
        self._round += 1
        self.record("round", f"--- Round {self._round} ---")

    def equip(self, name: str, item: Item) -> None:
        self._get_alive(name).equip(item)
        self.record("equip", f"{name} equips {item.name}")

    def attack(self, attacker: str, target: str) -> None:
        user, victim = self._start_turn(attacker, target)
        dealt = victim.take_damage(user.attack_power)
        self.record("action", f"{attacker} attacks {target}: {dealt} damage")

    def heal(self, healer: str, target: str, amount: int = 15) -> None:
        _, patient = self._start_turn(healer, target)
        self.record("action", f"{healer} heals {target}: {patient.heal(amount)} HP")

    def defend(self, name: str) -> None:
        user, _ = self._start_turn(name, name)
        user.defend()
        self.record("action", f"{name} takes a defensive stance")

    def use_ability(self, user_name: str, ability: str, target_name: str) -> None:
        user = self._get_alive(user_name)
        if ability not in user.abilities:
            raise ValueError(f"{user_name} has no ability {ability}")
        user, target = self._start_turn(user_name, target_name)
        self.record("action", user.abilities[ability].use(user, target))

    def status(self) -> str:
        return "\n".join(str(c) for c in self._characters.values())

    def _start_turn(self, user_name: str, target_name: str) -> tuple[Character, Character]:
        """Check both participants and end the user's defensive stance."""
        user = self._get_alive(user_name)
        target = self._get_alive(target_name)
        user.stop_defending()
        return user, target

    def _get_alive(self, name: str) -> Character:
        if name not in self._characters:
            raise ValueError(f"Unknown character: {name}")
        character = self._characters[name]
        if not character.is_alive:
            raise ValueError(f"{name} is defeated")
        return character
