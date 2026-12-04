"""Command groups: output, transforming actions and infrastructure."""

from collections.abc import Callable

from core.catalog import WEAPONS, CharacterCatalog, Query
from core.portraits import PortraitService
from core.view_models import CharacterViewModel, to_view_model

from .args import Args
from .facade import CLI, Command, ICommandStrategy
from .renderables import IRenderable, IRenderer, Message, Table

Ask = Callable[[str], str]


class CharacterCard(IRenderable):
    """Console view of a CharacterViewModel."""

    def __init__(self, model: CharacterViewModel) -> None:
        self._model = model

    def render(self, renderer: IRenderer) -> None:
        m = self._model
        renderer.message(f"{m.heading}  {m.stars}")
        renderer.table(["Field", "Value"], [
            ["Id", m.identifier], *[list(fact) for fact in m.facts],
            ["Image", m.image_url or "-"]])
        renderer.message(m.description)
        for section in m.sections:
            renderer.message("\n".join([f"\n{section.title}:", *section.lines]))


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

    def __init__(self, cli: CLI, catalog: CharacterCatalog,
                 portraits: PortraitService) -> None:
        super().__init__(cli, catalog)
        self._portraits = portraits

    def execute(self, args: Args) -> None:
        profile = self._catalog.get(self._one_argument(args))
        self._cli.display(CharacterCard(to_view_model(profile)))
        path = self._portraits.cached(profile.identifier, profile.image_url)
        self._say(f"Local portrait: {path or 'not downloaded'}")


class SearchCommand(_Base):
    name = "search"
    usage = ("search [--name text] [--element X] [--weapon Y] [--rarity N] "
             "[--sort name|rarity]")

    def execute(self, args: Args) -> None:
        options = args.options
        allowed = {"name", "element", "weapon", "rarity", "sort"}
        if args.args or set(options) - allowed or True in options.values():
            raise ValueError(self.usage)
        rarity = options.get("rarity", "0")
        if not rarity.isdecimal():
            raise ValueError("Rarity must be a number")
        found = self._catalog.search(Query(**{**options, "rarity": int(rarity)}))
        if found:
            self._cli.display(Table(["Id", "Name", "Rarity", "Element", "Weapon"], [
                [p.identifier, p.name, str(p.rarity), p.element or "-", p.weapon_type or "-"]
                for p in found]))
        else:
            self._say("Nothing found among loaded characters. See update --details")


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
    name, usage = "update", "update [--details]  (load the list, optionally all characters)"

    def execute(self, args: Args) -> None:
        self._say("Loading...")
        self._say(f"Characters on the server: {self._catalog.update()}")
        if "details" in args.options:
            loaded, failed = self._catalog.load_details()
            self._say(f"Details loaded: {loaded}, failed: {len(failed)}")


class PortraitCommand(_Base):
    name, usage = "portrait", "portrait <id> [--refresh]"

    def __init__(self, cli: CLI, catalog: CharacterCatalog,
                 portraits: PortraitService) -> None:
        super().__init__(cli, catalog)
        self._portraits = portraits

    def execute(self, args: Args) -> None:
        identifier = self._one_argument(args)
        path, downloaded = self._portraits.get(
            identifier, self._catalog.image_url(identifier), "refresh" in args.options)
        self._say(f"{'Downloaded' if downloaded else 'From cache'}: {path}")


class PortraitsCommand(PortraitCommand):
    name, usage = "portraits", "portraits  (download all missing portraits)"

    def execute(self, args: Args) -> None:
        if args.args:
            raise ValueError(self.usage)
        downloaded = cached = failed = skipped = 0
        for identifier, _ in self._catalog.listing():
            url = self._catalog.image_url(identifier)
            if not url:
                skipped += 1
                continue
            try:
                _, is_new = self._portraits.get(identifier, url)
                downloaded += is_new
                cached += not is_new
            except (ValueError, OSError):
                failed += 1
        self._say(f"Downloaded: {downloaded}, already cached: {cached}, "
                  f"failed: {failed}, without link: {skipped}")


class ClearCacheCommand(_Base):
    name, usage = "clear-cache", "clear-cache  (delete downloaded portraits)"

    def __init__(self, cli: CLI, catalog: CharacterCatalog,
                 portraits: PortraitService) -> None:
        super().__init__(cli, catalog)
        self._portraits = portraits

    def execute(self, args: Args) -> None:
        self._say(f"Deleted files: {self._portraits.clear()}")


class OutputStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog,
                 portraits: PortraitService) -> None:
        self._commands = [ListCommand(cli, catalog), ShowCommand(cli, catalog, portraits),
                          SearchCommand(cli, catalog)]

    def commands(self) -> list[Command]:
        return self._commands


class TransformStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog, ask: Ask) -> None:
        self._commands = [CreateCommand(cli, catalog, ask), DeleteCommand(cli, catalog)]

    def commands(self) -> list[Command]:
        return self._commands


class InfrastructureStrategy(ICommandStrategy):
    def __init__(self, cli: CLI, catalog: CharacterCatalog,
                 portraits: PortraitService) -> None:
        self._commands = [UpdateCommand(cli, catalog),
                          PortraitCommand(cli, catalog, portraits),
                          PortraitsCommand(cli, catalog, portraits),
                          ClearCacheCommand(cli, catalog, portraits)]

    def commands(self) -> list[Command]:
        return self._commands
