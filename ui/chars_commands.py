"""Commands of the characters mode."""

from core.characters import Character, DamageAbility, Game, HealAbility, Item
from data import chars_mapper
from data.repository import IRepository
from infra import CharacterDto
from infra.api import GenshinApi

from .history import TerminalObserver, Undo, Undoable, UndoHistory
from .interpreter import Command, Terminal
from .parser import Request
from .remote_commands import Import, Remote, Show
from .storage import Load, Save

KINDS = ("char", "item", "ability")
ABILITY_TYPES = {"damage": DamageAbility, "heal": HealAbility}


class Catalog:
    """Created objects of each kind, addressed by id or name."""

    def __init__(self) -> None:
        self.objects: dict[str, dict[str, object]] = {kind: {} for kind in KINDS}

    def check_free(self, kind: str, key: str, name: str) -> None:
        for other_key, other in self.objects[kind].items():
            if {key, name} & {other_key, other.name}:
                raise ValueError(f"Id or name is already taken: {key} / {name}")

    def next_id(self, kind: str) -> str:
        number = 1
        while f"{kind[0]}{number}" in self.objects[kind]:
            number += 1
        return f"{kind[0]}{number}"

    def find(self, kind: str, key: object) -> tuple[str, object]:
        if kind not in self.objects:
            raise ValueError(f"Kind must be one of: {', '.join(KINDS)}")
        if key in self.objects[kind]:
            return key, self.objects[kind][key]
        for identifier, value in self.objects[kind].items():
            if value.name == key:
                return identifier, value
        raise ValueError(f"No {kind} with id or name: {key}")


class Create(Command):
    name = "create"
    usage = "create <char|item|ability> [--id <id>]"

    def __init__(self, terminal: Terminal, catalog: Catalog, game: Game) -> None:
        self._terminal = terminal
        self._catalog = catalog
        self._game = game
        self._builders = {"char": self._char, "item": self._item, "ability": self._ability}

    def execute(self, request: Request) -> None:
        if len(request.args) != 1 or request.args[0] not in self._builders:
            raise ValueError(self.usage)
        kind = request.args[0]
        key = request.options.get("id") or self._catalog.next_id(kind)
        if key is True:
            raise ValueError("--id needs a value")
        name = self._terminal.ask("Name")
        self._catalog.check_free(kind, key, name)
        self._catalog.objects[kind][key] = self._builders[kind](name)
        self._terminal.write(f"Created {kind} {key}: {name}")

    def _char(self, name: str) -> Character:
        character = Character(name, self._terminal.ask_int("Health", 1), self._terminal.ask_int("Armor"), self._terminal.ask_int("Attack"))
        self._game.add_character(character)
        return character

    def _item(self, name: str) -> Item:
        slot = self._terminal.ask("Slot")
        attack, armor = self._terminal.ask_int("Attack bonus"), self._terminal.ask_int("Armor bonus")
        granted = self._terminal.read("  Ability id/name (Enter - none): ")
        ability = self._catalog.find("ability", granted)[1] if granted else None
        return Item(name, slot, attack, armor, ability)

    def _ability(self, name: str):
        kind = self._terminal.ask("Type (damage/heal)")
        if kind not in ABILITY_TYPES:
            raise ValueError("Unknown ability type")
        return ABILITY_TYPES[kind](name, self._terminal.ask_int("Power", 1))


class Add(Command):
    name = "add"
    usage = "add --char_id <id|name> --id <item or ability id|name>"

    def __init__(self, terminal: Terminal, catalog: Catalog, game: Game) -> None:
        self._terminal = terminal
        self._catalog = catalog
        self._game = game

    def execute(self, request: Request) -> None:
        owner = request.options.get("char_id")
        owner = self._terminal.ask("Character id/name") if owner in (None, True) else owner
        key = request.options.get("id")
        key = self._terminal.ask("Item or ability id/name") if key in (None, True) else key
        character = self._catalog.find("char", owner)[1]
        matches = []
        for kind in ("item", "ability"):
            try:
                matches.append((kind, self._catalog.find(kind, key)[1]))
            except ValueError:
                pass
        if not matches:
            raise ValueError(f"No item or ability: {key}")
        if len(matches) > 1:
            raise ValueError("Both an item and an ability match, use the id")
        kind, value = matches[0]
        if kind == "item":
            self._game.equip(character.name, value)
        else:
            character.learn(value)
        self._terminal.write(f"{value.name} added to {character.name}")


class Act(Command):
    name = "act"
    usage = "act <attack|heal|ability> <actor> <target> [--id <ability>]"

    def __init__(self, terminal: Terminal, catalog: Catalog, game: Game) -> None:
        self._terminal = terminal
        self._catalog = catalog
        self._game = game
        self._actions = {
            "attack": lambda actor, target, _: game.attack(actor, target),
            "heal": lambda actor, target, _: game.heal(actor, target),
            "ability": self._use_ability,
        }

    def execute(self, request: Request) -> None:
        if len(request.args) != 3 or request.args[0] not in self._actions:
            raise ValueError(self.usage)
        action, actor, target = request.args
        names = [self._catalog.find("char", key)[1].name for key in (actor, target)]
        self._actions[action](*names, request.options.get("id"))

    def _use_ability(self, actor: str, target: str, key: object) -> None:
        if key in (None, True):
            raise ValueError("Specify the ability with --id")
        ability = self._catalog.find("ability", key)[1]
        self._game.use_ability(actor, ability.name, target)


class List(Command):
    name = "ls"
    usage = "ls <char|item|ability> [--id <id|name>]"

    def __init__(self, terminal: Terminal, catalog: Catalog) -> None:
        self._terminal = terminal
        self._catalog = catalog

    def execute(self, request: Request) -> None:
        if len(request.args) != 1 or request.args[0] not in KINDS:
            raise ValueError(self.usage)
        kind = request.args[0]
        wanted = request.options.get("id")
        if wanted:
            self._terminal.write(self._describe(kind, *self._catalog.find(kind, wanted), full=True))
            return
        for key, value in self._catalog.objects[kind].items():
            self._terminal.write(self._describe(kind, key, value, full=False))
        if not self._catalog.objects[kind]:
            self._terminal.write("Nothing yet")

    def _describe(self, kind: str, key: str, value, full: bool) -> str:
        if kind == "char":
            text = CharacterDto(key, value.name, value.health, value.max_health,
                                value.armor, value.attack_power).to_text()
            if full:
                items = [i.name for i in self._catalog.objects["item"].values()
                         if value.has_item(i)]
                text += (f"\n  items: {', '.join(items) or '-'}"
                         f"\n  abilities: {', '.join(value.abilities) or '-'}")
            return text
        users = [c.name for c in self._catalog.objects["char"].values()
                 if self._can_use(c, kind, value)]
        text = f"[{key}] {value.name}, can be used by: {', '.join(users) or 'nobody'}"
        if full and kind == "item":
            granted = value.ability.name if value.ability else "-"
            text += (f"\n  slot: {value.slot}, attack +{value.attack_bonus}, "
                     f"armor +{value.armor_bonus}, ability: {granted}")
        elif full:
            text += f"\n  type: {type(value).__name__}, power: {value.power}"
        return text

    def _can_use(self, character: Character, kind: str, value) -> bool:
        if kind == "ability":
            return character.abilities.get(value.name) is value
        return character.has_item(value)


def commands(terminal: Terminal, repository: IRepository,
             api: GenshinApi | None = None) -> list[Command]:
    """Compose the commands of this mode."""
    catalog, game, history = Catalog(), Game(), UndoHistory()
    game.subscribe(TerminalObserver(terminal))

    def restore(state: dict) -> None:
        objects = chars_mapper.from_state(state)
        game.reset(list(objects["char"].values()))
        catalog.objects = objects
        history.clear()

    remote = [] if api is None else [Remote(terminal, api),
                                     Import(terminal, api, catalog, game)]
    return [*remote, Show(terminal, catalog), Create(terminal, catalog, game), Undoable(Add(terminal, catalog, game), history, catalog),
            Undoable(Act(terminal, catalog, game), history, catalog),
            Undo(history, game), List(terminal, catalog),
            Save(terminal, repository, lambda: chars_mapper.to_state(catalog.objects)),
            Load(terminal, repository, restore)]
