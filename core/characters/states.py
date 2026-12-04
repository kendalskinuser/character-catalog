"""State pattern: behaviour that depends on the condition of a character."""

from abc import ABC, abstractmethod


class CharacterState(ABC):
    can_act = True

    @abstractmethod
    def modify_damage(self, amount: int) -> int:
        """Change incoming damage according to the state."""

    def defend(self) -> "CharacterState":
        """Return the state after taking a defensive stance."""
        return DefendingState()

    def relax(self) -> "CharacterState":
        """Return the state after the stance ends."""
        return NormalState()


class NormalState(CharacterState):
    def modify_damage(self, amount: int) -> int:
        return amount


class DefendingState(CharacterState):
    def modify_damage(self, amount: int) -> int:
        return amount // 2


class DefeatedState(CharacterState):
    """Final state: no actions and no transitions."""

    can_act = False

    def modify_damage(self, amount: int) -> int:
        return amount

    def defend(self) -> CharacterState:
        return self

    def relax(self) -> CharacterState:
        return self
