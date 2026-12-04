"""Buffering of portraits: ask the server only for what is not stored yet."""

from abc import ABC, abstractmethod
from pathlib import Path


class IImageSource(ABC):
    @abstractmethod
    def fetch(self, url: str) -> bytes:
        """Download an image. Raise ValueError on failure."""


class IImageStore(ABC):
    @abstractmethod
    def find(self, identifier: str, url: str) -> Path | None: ...

    @abstractmethod
    def save(self, identifier: str, url: str, data: bytes) -> Path: ...

    @abstractmethod
    def clear(self) -> int:
        """Delete all stored images and return their number."""


class PortraitService:
    def __init__(self, source: IImageSource, store: IImageStore) -> None:
        self._source = source
        self._store = store

    def cached(self, identifier: str, url: str) -> Path | None:
        return self._store.find(identifier, url) if url else None

    def get(self, identifier: str, url: str, refresh: bool = False) -> tuple[Path, bool]:
        """Return the local file and True if it was downloaded now."""
        if not url:
            raise ValueError("This character has no image link")
        path = None if refresh else self._store.find(identifier, url)
        if path:
            return path, False
        return self._store.save(identifier, url, self._source.fetch(url)), True

    def clear(self) -> int:
        return self._store.clear()
