"""Portraits as local files."""

import hashlib
import re
from pathlib import Path

from core.portraits import IImageStore

# first bytes of the supported formats -> file extension
SIGNATURES = {b"\x89PNG\r\n\x1a\n": ".png", b"\xff\xd8\xff": ".jpg",
              b"GIF87a": ".gif", b"GIF89a": ".gif"}
EXTENSIONS = (".png", ".jpg", ".gif", ".webp")
MAX_SIZE = 5_000_000


def detect_extension(data: bytes) -> str:
    """Trust the content, not the link. Raise ValueError if it is not an image."""
    if len(data) > MAX_SIZE:
        raise ValueError("The image is too large")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    for signature, extension in SIGNATURES.items():
        if data.startswith(signature):
            return extension
    raise ValueError("The server did not return an image")


class FileImageStore(IImageStore):
    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def find(self, identifier: str, url: str) -> Path | None:
        stem = self._stem(identifier, url)
        for extension in EXTENSIONS:
            path = self._folder / f"{stem}{extension}"
            if path.is_file():
                return path
        return None

    def save(self, identifier: str, url: str, data: bytes) -> Path:
        extension = detect_extension(data)
        self._folder.mkdir(parents=True, exist_ok=True)
        old = self.find(identifier, url)
        path = self._folder / f"{self._stem(identifier, url)}{extension}"
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(path)
        if old and old != path:
            old.unlink()
        return path

    def clear(self) -> int:
        if not self._folder.is_dir():
            return 0
        files = [p for p in self._folder.iterdir() if p.suffix in EXTENSIONS]
        for path in files:
            path.unlink()
        return len(files)

    def _stem(self, identifier: str, url: str) -> str:
        """Safe file name; a new link gives a new name."""
        name = re.sub(r"[^\w-]", "_", identifier)[:50]
        digest = hashlib.sha256(f"{identifier}\n{url}".encode("utf-8")).hexdigest()[:10]
        return f"{name}-{digest}"
