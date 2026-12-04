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

Поза межами: графічний інтерфейс, редагування записів, завантаження самих зображень.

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
    IRenderable <|.. EntryCard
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
| Трансформація | `create` | діалог створення, одразу зберігається |
| Трансформація | `delete <id>` | видалення власного персонажа |
| Інфраструктура | `update` | оновлення списку з сервера |
| Загальні | `help`, `exit` | довідка, вихід |

### Рішення
- Обрано другий варіант із методички: об'єкт `IRenderable` описує себе через `IRenderer`.
  Графічний інтерфейс зможе реалізувати інший `IRenderer`.
- Команди є класами, а не лямбдами: мають назву, довідку та залежності.
- Нова категорія команд - нова стратегія; `CLI` не змінюється.
- Керівні символи у зовнішньому тексті замінюються пробілами перед виводом.

### Шаблони
Facade (`CLI`), Strategy (`ICommandStrategy`, `IRenderer`), Command (`Command`).

## 5. Дані
`saves/catalog.json` містить список id із сервера та персонажів користувача
(id, name, rarity, weapon_type, description, image_url, source).
Описи персонажів із сервера не кешуються: `show` потребує мережі.

## 6. Зовнішній API
`https://genshin.jmp.blue`: `/characters`, `/characters/{id}`, `/characters/{id}/portrait`.

## 7. Тестування
`python -m unittest discover -s tests -t . -v`. Мережа замінена стабом, консоль - списком рядків.

## 8. Подальший розвиток
Редагування записів, кешування описів, графічний інтерфейс.
