"""Persistence of named states."""

import json
from abc import ABC, abstractmethod
from pathlib import Path


class IRepository(ABC):
    @abstractmethod
    def save(self, name: str, state: dict) -> None: ...

    @abstractmethod
    def load(self, name: str) -> dict: ...

    @abstractmethod
    def names(self) -> list[str]: ...


class JsonRepository(IRepository):
    """Keeps all states in one JSON file."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def save(self, name: str, state: dict) -> None:
        states = self._read()
        states[name] = state
        self._path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._path.with_suffix(".tmp")
        temporary.write_text(json.dumps(states, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self._path)

    def load(self, name: str) -> dict:
        states = self._read()
        if name not in states:
            raise ValueError(f"No saved state: {name}")
        return states[name]

    def names(self) -> list[str]:
        return list(self._read())

    def _read(self) -> dict:
        if not self._path.exists():
            return {}
        try:
            states = json.loads(self._path.read_text(encoding="utf-8"))
        except ValueError:
            raise ValueError(f"Damaged file: {self._path}") from None
        if not isinstance(states, dict):
            raise ValueError(f"Damaged file: {self._path}")
        return states
