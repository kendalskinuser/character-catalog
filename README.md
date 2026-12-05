# Каталог персонажів

Віконний та консольний застосунок на Python 3.10+ для перегляду персонажів Genshin Impact.

## Можливості
- картки персонажів із портретами, пошук, фільтр за стихією, сортування;
- оновлення списку з сервера, перегляд подробиць;
- створення власних персонажів (консоль, команда `create`);
- локальне збереження даних і портретів;
- офлайн-режим із тестовими даними.

## Встановлення (для користувача)

1. Завантажте `CharacterCatalog-windows.zip` зі сторінки
   [Releases](https://github.com/kendalskinuser/character-catalog/releases).
2. Розпакуйте та запустіть `CharacterCatalog.exe`
   (`CharacterCatalog-offline.bat` - тестові дані без сервера).

Python та бібліотеки встановлювати не потрібно.

## Збірка (для розробника)

Потрібні Windows, Python 3.10+ (з tkinter) та інтернет. Запустіть `build.bat`: він встановить
PyInstaller і Pillow, запустить тести та створить `release\CharacterCatalog-windows.zip`.

## Запуск із коду

Для показу справжніх портретів у вікні потрібен Pillow: `pip install -r requirements.txt`.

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
