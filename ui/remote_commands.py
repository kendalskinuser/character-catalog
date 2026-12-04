"""Commands that use the remote database."""

from core.character_sheet import build_sheet
from core.characters import Game
from core.genshin import create_character, create_weapon
from infra import Message
from infra.api import GenshinApi

from .interpreter import Command, Terminal
from .parser import Request


class Remote(Command):
    name, usage = "remote", "remote <characters|weapons>"

    def __init__(self, terminal: Terminal, api: GenshinApi) -> None:
        self._terminal = terminal
        self._lists = {"characters": api.character_ids, "weapons": api.weapon_ids}

    def execute(self, request: Request) -> None:
        if len(request.args) != 1 or request.args[0] not in self._lists:
            raise ValueError(self.usage)
        self._terminal.write(", ".join(self._lists[request.args[0]]()))


class Import(Command):
    name, usage = "import", "import <char|weapon> <api id>"

    def __init__(self, terminal: Terminal, api: GenshinApi, catalog, game: Game) -> None:
        self._terminal = terminal
        self._api = api
        self._catalog = catalog
        self._game = game
        self._importers = {"char": self._character, "weapon": self._weapon}

    def execute(self, request: Request) -> None:
        if len(request.args) != 2 or request.args[0] not in self._importers:
            raise ValueError(self.usage)
        self._importers[request.args[0]](request.args[1])

    def _store(self, kind: str, value) -> str:
        key = self._catalog.next_id(kind)
        self._catalog.objects[kind][key] = value
        return key

    def _character(self, identifier: str) -> None:
        character = create_character(self._api.character(identifier))
        self._catalog.check_free("char", self._catalog.next_id("char"), character.name)
        self._game.add_character(character)
        abilities = [self._store("ability", a) for a in character.learned]
        key = self._store("char", character)
        self._terminal.write(f"Imported {key}: {character.name}, "
                             f"abilities: {', '.join(abilities) or '-'}")

    def _weapon(self, identifier: str) -> None:
        item = create_weapon(self._api.weapon(identifier))
        self._catalog.check_free("item", self._catalog.next_id("item"), item.name)
        key = self._store("item", item)
        self._terminal.write(f"Imported {key}: {item.name} ({item.weapon_type})")


class Show(Command):
    name, usage = "show", "show <char id|name>"

    def __init__(self, terminal: Terminal, catalog) -> None:
        self._terminal = terminal
        self._catalog = catalog

    def execute(self, request: Request) -> None:
        if len(request.args) != 1:
            raise ValueError(self.usage)
        character = self._catalog.find("char", request.args[0])[1]
        self._terminal.displayer.show(Message(build_sheet(character).render()))
