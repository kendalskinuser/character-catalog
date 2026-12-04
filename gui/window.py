"""The main window: a scrollable list of character cards."""

import tkinter as tk
from tkinter import ttk

from core.view_models import ELEMENT_COLORS

from .images import has_pillow, load_thumbnail
from .presenter import CardViewModel, GalleryPresenter
from .tasks import BackgroundRunner

PORTRAIT_WIDTH, PORTRAIT_HEIGHT = 96, 120
ALL_ELEMENTS = "Усі стихії"
SORTS = {"За іменем": "name", "За рідкістю": "rarity"}
EMPTY_TEXT = "Немає персонажів. Натисніть «Оновити з сервера» або змініть пошук."


class CatalogWindow:
    def __init__(self, root: tk.Tk, presenter: GalleryPresenter, title: str) -> None:
        self._root = root
        self._presenter = presenter
        self._runner = BackgroundRunner()
        self._refreshing = False
        self._portrait_labels: dict[str, tk.Label] = {}
        self._images: dict[str, object] = {}  # tkinter needs live references
        root.title(title)
        root.geometry("720x640")
        root.minsize(620, 320)
        self._build_toolbar()
        self._status = tk.StringVar(value="Готово")
        ttk.Label(root, textvariable=self._status, anchor="w", padding=(8, 4)).pack(
            side="bottom", fill="x")
        self._build_list()
        self._poll()
        self._show_cards()
        self._load_portraits()

    # layout

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self._root, padding=8)
        bar.pack(side="top", fill="x")
        ttk.Label(bar, text="Пошук:").pack(side="left")
        self._name = tk.StringVar()
        self._search = ttk.Entry(bar, textvariable=self._name, width=18)
        self._search.pack(side="left", padx=(4, 8))
        self._element = tk.StringVar(value=ALL_ELEMENTS)
        self._elements = ttk.Combobox(bar, textvariable=self._element, state="readonly",
                                      width=12, values=[ALL_ELEMENTS, *ELEMENT_COLORS])
        self._elements.pack(side="left", padx=(0, 8))
        self._sort = tk.StringVar(value=next(iter(SORTS)))
        self._sorts = ttk.Combobox(bar, textvariable=self._sort, state="readonly",
                                   width=12, values=list(SORTS))
        self._sorts.pack(side="left")
        self._update_button = ttk.Button(bar, text="Оновити з сервера",
                                         command=self._refresh)
        self._update_button.pack(side="right")
        self._search.bind("<KeyRelease>", lambda event: self._show_cards())
        self._elements.bind("<<ComboboxSelected>>", lambda event: self._show_cards())
        self._sorts.bind("<<ComboboxSelected>>", lambda event: self._show_cards())

    def _build_list(self) -> None:
        area = ttk.Frame(self._root)
        area.pack(side="top", fill="both", expand=True)
        self._canvas = tk.Canvas(area, highlightthickness=0)
        scrollbar = ttk.Scrollbar(area, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)
        self._list = ttk.Frame(self._canvas)
        window = self._canvas.create_window((0, 0), window=self._list, anchor="nw")
        self._list.bind("<Configure>", lambda event: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda event: self._canvas.itemconfigure(
            window, width=event.width))
        self._root.bind_all("<MouseWheel>", self._on_wheel)  # Windows, macOS
        self._root.bind_all("<Button-4>", self._on_wheel)    # Linux
        self._root.bind_all("<Button-5>", self._on_wheel)

    def _on_wheel(self, event) -> None:
        # the details window scrolls itself; a short list does not scroll
        if str(event.widget).startswith(str(self._canvas)) \
                and self._list.winfo_height() > self._canvas.winfo_height():
            up = event.num == 4 or event.delta > 0
            self._canvas.yview_scroll(-2 if up else 2, "units")

    # cards

    def _current_cards(self) -> list[CardViewModel]:
        element = self._element.get()
        return self._presenter.cards(self._name.get(),
                                     "" if element == ALL_ELEMENTS else element,
                                     SORTS[self._sort.get()])

    def _show_cards(self) -> None:
        if self._refreshing:  # the catalog belongs to the background thread now
            return
        try:
            cards = self._current_cards()
        except (OSError, ValueError) as error:
            self._status.set(f"Помилка: {error}")
            return
        for child in self._list.winfo_children():
            child.destroy()
        self._portrait_labels.clear()
        for card in cards:
            self._add_card(card)
        if not cards:
            ttk.Label(self._list, text=EMPTY_TEXT, padding=24).pack()
        self._canvas.yview_moveto(0)

    def _add_card(self, card: CardViewModel) -> None:
        """A composite element: color stripe, portrait and text."""
        frame = tk.Frame(self._list, bg="white", bd=1, relief="solid")
        frame.pack(fill="x", padx=8, pady=4)
        tk.Frame(frame, bg=card.color, width=8).pack(side="left", fill="y")
        box = tk.Frame(frame, width=PORTRAIT_WIDTH, height=PORTRAIT_HEIGHT, bg="#eeeeee")
        box.pack(side="left", padx=8, pady=8)
        box.pack_propagate(False)  # keep the size with any content
        portrait = tk.Label(box, text="Немає\nпортрета", bg="#eeeeee", fg="#777777")
        portrait.pack(fill="both", expand=True)
        self._portrait_labels[card.identifier] = portrait
        if card.portrait:
            self._set_portrait(card.identifier, card.portrait)
        text = tk.Frame(frame, bg="white")
        text.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=8)
        tk.Label(text, text=card.name, bg="white", anchor="w",
                 font=("Segoe UI", 13, "bold")).pack(fill="x")
        tk.Label(text, text=card.stars, bg="white", fg="#c8940a",
                 anchor="w").pack(fill="x")
        tk.Label(text, text=card.facts, bg="white", fg=card.color,
                 anchor="w").pack(fill="x")
        tk.Label(text, text=card.summary, bg="white", anchor="w", justify="left",
                 wraplength=420).pack(fill="x")
        self._make_clickable(frame, card.identifier)

    def _make_clickable(self, widget, identifier: str) -> None:
        widget.bind("<Button-1>", lambda event: self._show_details(identifier))
        widget.configure(cursor="hand2")
        for child in widget.winfo_children():
            self._make_clickable(child, identifier)

    def _set_portrait(self, identifier: str, path) -> None:
        label = self._portrait_labels.get(identifier)
        if label is None:  # the card is hidden by the filter now
            return
        key = str(path)
        if key not in self._images:
            self._images[key] = load_thumbnail(path, PORTRAIT_WIDTH, PORTRAIT_HEIGHT)
        if self._images[key] is not None:
            label.configure(image=self._images[key], text="")
        elif not has_pillow():
            label.configure(text="Потрібен\nPillow")

    def _show_details(self, identifier: str) -> None:
        view = self._presenter.details(identifier)
        window = tk.Toplevel(self._root)
        window.title(view.heading)
        window.geometry("520x460")
        scrollbar = ttk.Scrollbar(window, orient="vertical")
        text = tk.Text(window, wrap="word", padx=12, pady=12,
                       yscrollcommand=scrollbar.set)
        scrollbar.configure(command=text.yview)
        scrollbar.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        lines = [view.heading, view.stars, ""]
        lines += [f"{label}: {value}" for label, value in view.facts]
        lines += ["", view.description]
        for section in view.sections:
            lines += ["", section.title, *(f"- {line}" for line in section.lines)]
        text.insert("1.0", "\n".join(lines))
        text.configure(state="disabled")

    # slow actions

    def _refresh(self) -> None:
        def work():
            return self._presenter.refresh(
                lambda message: self._runner.post(self._status.set, message))

        def finished(message, error):
            self._refreshing = False
            self._set_controls("normal")
            self._status.set(f"Помилка: {error}" if error else message)
            self._show_cards()
            if not error:
                self._load_portraits()

        if self._runner.start(work, finished):
            self._refreshing = True
            self._set_controls("disabled")

    def _load_portraits(self) -> None:
        try:
            cards = self._presenter.cards()  # all cards, not only the filtered ones
        except (OSError, ValueError):
            return
        if not any(c.image_url and c.portrait is None for c in cards):
            return

        def work():
            return self._presenter.download_portraits(
                cards,
                lambda identifier, path: self._runner.post(
                    self._set_portrait, identifier, path),
                lambda message: self._runner.post(self._status.set, message))

        def finished(result, error):
            self._update_button.configure(state="normal")
            if error:
                self._status.set(f"Помилка: {error}")
                return
            done, failed = result
            self._status.set(f"Портретів завантажено: {done}, не вдалося: {failed}")

        if self._runner.start(work, finished):
            self._update_button.configure(state="disabled")

    def _set_controls(self, state: str) -> None:
        self._update_button.configure(state=state)
        self._search.configure(state=state)
        readonly = "readonly" if state == "normal" else state
        self._elements.configure(state=readonly)
        self._sorts.configure(state=readonly)

    def _poll(self) -> None:
        self._runner.process()
        self._root.after(100, self._poll)
