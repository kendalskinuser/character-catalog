# Дизайн-документ: каталог персонажів

## 1. Огляд
Консольний каталог персонажів гри Genshin Impact. Список і описи беруться з віддаленого API,
користувач може додавати власних персонажів. У проєкті також залишені режими гри та тексту
з попередніх практичних.

**Користувачі:** гравці та розробник (консоль як інструмент перевірки даних).

## 2. Вимоги
Функціональні:
- оновити та вивести список доступних персонажів;
- показати інформацію про персонажа з посиланням на графіку;
- створити персонажа через діалог, видалити власного;
- зберегти створені дані між запусками.

Нефункціональні: Python 3.10+ без сторонніх бібліотек; помилки мережі, файлу та введення не
завершують програму; тести не потребують мережі.

Поза межами: графічний інтерфейс, редагування записів.

## 3. Структура додатка
```mermaid
flowchart TD
    UI["cli, ui: інтерфейс користувача"] --> Core["core: логіка та моделі"]
    UI --> Data["data: репозиторій JSON"]
    UI --> Infra["infra: HTTP, API, консоль"]
    Data --> Core
    Infra --> Core
    Tests["tests"] -.-> UI
```
`CharacterCatalog` отримує джерело даних і репозиторій через конструктор (їх складає
`cli/app.py`), тому не залежить від мережі чи консолі.

## 4. Консольний інтерфейс
```mermaid
classDiagram
    class CLI {
        +use_strategy(ICommandStrategy)
        +exec_command(str) bool
        +display(IRenderable)
    }
    class ICommandStrategy { <<interface>> +commands() }
    class Command { <<abstract>> +name +usage +execute(Args) }
    class ArgsParser { +parse(str) Args }
    class IRenderer { <<interface>> +message() +table() }
    class IRenderable { <<interface>> +render(IRenderer) }
    CLI o-- Command
    CLI ..> ICommandStrategy
    CLI *-- ArgsParser
    CLI o-- IRenderer
    CLI ..> IRenderable
    ICommandStrategy <|.. OutputStrategy
    ICommandStrategy <|.. TransformStrategy
    ICommandStrategy <|.. InfrastructureStrategy
    ICommandStrategy ..> Command
    IRenderer <|.. ConsoleRenderer
    IRenderable <|.. Message
    IRenderable <|.. Table
    IRenderable <|.. CharacterCard
```

### Обробка команди
1. `exec_command` передає рядок в `ArgsParser`.
2. Отримані `Args` (назва, аргументи, опції) визначають об'єкт `Command`.
3. Команда звертається до `CharacterCatalog`.
4. Результат (`IRenderable`) виводиться через `display` та `IRenderer`.
5. `ValueError` та `OSError` перетворюються на повідомлення.

### Команди
| Категорія (стратегія) | Команда | Дія |
|---|---|---|
| Вивід | `list [--source api\|user]` | список персонажів |
| Вивід | `show <id>` | картка з посиланням на портрет |
| Вивід | `search [опції]` | фільтр і сортування |
| Трансформація | `create` | діалог створення, одразу зберігається |
| Трансформація | `delete <id>` | видалення власного персонажа |
| Інфраструктура | `portrait <id> [--refresh]`, `portraits`, `clear-cache` | кеш портретів |
| Інфраструктура | `update [--details]` | оновлення списку з сервера |
| Загальні | `help`, `exit` | довідка, вихід |

### Рішення
- Обрано другий варіант із методички: об'єкт `IRenderable` описує себе через `IRenderer`.
  Графічний інтерфейс зможе реалізувати інший `IRenderer`.
- Команди є класами, а не лямбдами: мають назву, довідку та залежності.
- Нова категорія команд - нова стратегія; `CLI` не змінюється.
- Керівні символи у зовнішньому тексті замінюються пробілами перед виводом.

### Шаблони
Facade (`CLI`), Strategy (`ICommandStrategy`, `IRenderer`), Command (`Command`).

## 5. Бізнес-логіка (core)

### Потік даних
```mermaid
flowchart LR
    S[ICharacterSource] -->|JSON| P[CharacterParser]
    P --> M[CharacterProfile]
    M --> C[CharacterCatalog]
    C --> V[to_view_model]
    V --> VM[CharacterViewModel]
    VM --> UI[CLI, згодом GUI]
```

### Відповідність полів
| JSON API | CharacterProfile | Правило |
|---|---|---|
| name | name | обов'язкове |
| rarity | rarity | обов'язкове, ціле 1-5 |
| title, vision, nation, weapon, description | title, element, nation, weapon_type, description | немає - порожній рядок |
| skillTalents, passiveTalents, constellations | talents (kind) | записи без назви пропускаються |

### View model
`CharacterViewModel` містить лише готові для показу значення: заголовок, зірки за рідкістю,
колір елемента, посилання на портрет, факти, опис і секції талантів. Графічний інтерфейс
не повинен знати про JSON.

### Правила каталогу
- створення: унікальний id, рідкість 4 або 5, відомий тип зброї, посилання http(s);
- видаляти можна лише власних персонажів;
- пошук: ім'я (частина), елемент, зброя, рідкість; сортування за іменем або рідкістю;
- пошук охоплює лише вже завантажених персонажів (`update --details` завантажує всіх);
- завантажений JSON кешується, некоректні дані в кеш не потрапляють;
- `update` оновлює список і очищує кеш.

### Залежності
`core` оголошує інтерфейс `ICharacterSource`, а `infra` його реалізує: `GenshinApi`
(сервер) та `StubCharacterSource` (вигадані тестові дані, `--offline`).

## 6. Дані
`catalog.json` містить список id із сервера та персонажів користувача
(id, name, rarity, weapon_type, description, image_url, source).
Також зберігається кеш JSON уже завантажених персонажів: їх можна переглядати без мережі.

## 7. Постійність інформації

### Що і де зберігається
| Дані | Файл | Формат |
|---|---|---|
| список id, власні персонажі, кеш описів | `catalog.json` | JSON |
| портрети | `portraits/<id>-<хеш>.<тип>` | двійкові файли |

Папка даних: `%LOCALAPPDATA%\CharacterCatalog` у Windows, `~/.character-catalog` в інших
системах; змінна `CATALOG_HOME` задає іншу. Офлайн-режим пише в окремі
`catalog_offline.json` та `portraits_offline`. Старий `saves/catalog.json` копіюється
під час першого запуску.

### Чому файли, а не база даних
Обсяг даних малий, складних запитів немає, зображення зручніше тримати як файли,
а сторонні залежності не потрібні.

### Буферизація портретів
```mermaid
flowchart TD
    A["portrait id"] --> B{"Файл уже є?"}
    B -- так --> C["Повернути шлях без запиту"]
    B -- ні --> D["Завантажити"]
    D --> E{"Це зображення до 5 МБ?"}
    E -- ні --> F["Помилка, файл не створюється"]
    E -- так --> G["Записати через тимчасовий файл"]
    G --> C
```
- тип визначається за першими байтами (PNG, JPEG, GIF, WEBP), а не за посиланням;
- ім'я файлу безпечне та залежить від посилання: нове посилання дає новий файл;
- `portrait <id> --refresh` завантажує повторно, `clear-cache` видаляє портрети;
- `portraits` пропускає вже збережені та продовжує роботу після помилок.

Залежності: `core/portraits.py` оголошує `IImageSource` та `IImageStore`;
реалізації знаходяться в `infra` та `data`.

## 8. Зовнішній API
`https://genshin.jmp.blue`: `/characters`, `/characters/{id}`, `/characters/{id}/portrait`.

## 9. Тестування
`python -m unittest discover -s tests -t . -v`. Мережа замінена стабом, консоль - списком рядків.

## 10. Подальший розвиток
Редагування записів, графічний інтерфейс.
