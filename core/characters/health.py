"""Health of a character."""


class Health:
    """Keeps the health value within valid bounds."""

    def __init__(self, maximum: int) -> None:
        if maximum <= 0:
            raise ValueError("Maximum health must be positive")
        self._maximum = maximum
        self._current = maximum

    @property
    def current(self) -> int:
        return self._current

    @property
    def maximum(self) -> int:
        return self._maximum

    def reduce(self, amount: int) -> int:
        """Lose health and return the amount actually lost."""
        lost = max(0, min(amount, self._current))
        self._current -= lost
        return lost

    def restore(self, amount: int) -> int:
        """Gain health and return the amount actually gained."""
        gained = max(0, min(amount, self._maximum - self._current))
        self._current += gained
        return gained
