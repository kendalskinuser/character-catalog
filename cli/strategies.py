"""Command groups: output, transforming actions and infrastructure."""

from collections.abc import Callable

from core.catalog import WEAPONS, CatalogEntry, CharacterCatalog

from .args import Args
from .facade import CLI, Command, ICommandStrategy
from .renderables import IRenderable, IRenderer, Message, Table

Ask = Callable[[str], str]


class EntryCard(IRenderable):
    """Standard view of one character."""

    def __init__(self, entry: CatalogEntry) -> None:
        self._entry = entry

    def render(self, renderer: IRenderer) -> None:
        e = self._entry
        renderer.table(["Field", "Value"], [
            ["Id", e.identifier], ["Name", e.name], ["Rarity", str(e.rarity)],
            ["Weapon", e.weapon_type], ["Source", e.source],
            ["Image", e.image_url or "-"]])
        renderer.message(e.description or "No description")


class _Base(Command):
    def __init__(self, cli: CLI, catalog: CharacterCatalog) -> None:
        self._cli = cli
        self._catalog = catalog

    def _say(self, text: str) -> None:
        self._cli.display(Message(text))

    def _one_argument(self, args: Args) -> str:
        if len(args.args) != 1:
            raise ValueError(self.usage)
        return args.args[0]


class ListCommand(_Base):
    name, usage = "list", "list [--source api|user]"

    def execute(self, args: Args) -> None:
        source = args.options.get("source")
        if source not in (None, "api", "user"):
            raise ValueError(self.usage)
        rows = [[i, s] for i, s in self._catalog.listing() if source in (None, s)]
        if rows:
            self._cli.display(Table(["Id", "Source"], rows))
        else:
            self._say("The list is empty. Try update or create")


class ShowCommand(_Base):
    name, usage = "show", "show <id>"

    def execute(self, args: Args) -> None:
        self._cli.display(EntryCard(self._catalog.get(self._one_argument(args))))


class CreateCommand(_Base):
    name, usage = "create", "create  (dialog)"

    def __init__(self, cli: CLI, catalog: CharacterCatalog, ask: Ask) -> None:
        super().__init__(cli, catalog)
        self._ask = ask

    def execute(self, args: Args) -> None:
        name = self._ask("Name: ")
        rarity = self._ask("Rarity (4/5): ")
        if not rarity.isdecimal():
            raise ValueError("Rarity must be 4 or 5")
        weapon = self._ask(f"Weapon ({'/'.join(WEAPONS)}): ").capitalize()
        description = self._ask("Description: ")
        image = self._ask("Image link (Enter - none): ")
        entry = self._catalog.create(name, int(rarity), weapon, description, image)
        self._say(f"Saved: {entry.identifier}")


class DeleteCommand(_Base):
    name, usage = "delete", "delete <id>  (only your characters)"

    def execute(self, args: Args) -> None:
        identifier = self._one_argument(args)
        self._catalog.delete(identifier)
        self._say(f"Deleted: {identifier}")


class UpdateCommand(_Base):
    name, usage = "update", "update  (load the list from the server)"

    def execute(self, args: Args) -> None:
        self._say("Loading...")
        self._say(f"Characters on the server: {self._catalog.update()}")


class OutputStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog) -> None:
        self._commands = [ListCommand(cli, catalog), ShowCommand(cli, catalog)]

    def commands(self) -> list[Command]:
        return self._commands


class TransformStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog, ask: Ask) -> None:
        self._commands = [CreateCommand(cli, catalog, ask), DeleteCommand(cli, catalog)]

    def commands(self) -> list[Command]:
        return self._commands


class InfrastructureStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog) -> None:
        self._commands = [UpdateCommand(cli, catalog)]

    def commands(self) -> list[Command]:
        return self._commands
