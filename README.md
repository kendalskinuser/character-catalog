# Каталог персонажів

Віконний та консольний застосунок на Python 3.10+.

Для показу справжніх портретів у вікні потрібен Pillow: `pip install pillow`.

    python main.py --gui                  (графічне вікно)
    python main.py --gui --offline
    python main.py --catalog
    python main.py --catalog --offline    (вигадані тестові дані, без сервера)
    python -m unittest discover -s tests -t . -v

Перші кроки: `help`, `update`, `list`, `show albedo`, `create`, `update --details`, `search --element Geo`,
`portrait albedo`, `portraits`.

Дані та портрети зберігаються в `%LOCALAPPDATA%\CharacterCatalog` (Windows)
або `~/.character-catalog`.

Режими з попередніх практичних: `--chars`, `--text`.

Дизайн-документ: [DESIGN.md](DESIGN.md).
