"""Parsing of command lines (reuses the parser of the previous labs)."""

from ui.parser import Request as Args
from ui.parser import parse


class ArgsParser:
    def parse(self, raw: str) -> Args:
        return parse(raw)
