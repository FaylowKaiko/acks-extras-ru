# AGENTS.md — памятка для ИИ-агентов

Этот репозиторий — **не код модуля, а данные перевода** и Python-инструменты вокруг них.
Неофициальный русский языковой пакет для Foundry VTT переводит интерфейс модуля
**ACKS II — Extras**. Оригинальный модуль не копируется и не правится: из него
читаются только `lang/en.json` и `scripts/**/*.mjs`.

> **Главное правило:** `lang/ru.json` — сгенерированный файл. Не редактируй его
> вручную. Источник правды — `work/translated/*.json`, `work/literal-labels.json`
> и `work/system-overlay-ru.json`.

Текущая ветка (`main`) переводит оригинал **2026.12.9**: в `module.json` версия
`2026.12.9-ru.1`, `flags.sourceVersion` = `2026.12.9`.

## Карта репозитория

| Путь | Что это |
|---|---|
| `module.json` | манифест Foundry: id, версия, совместимость, зависимости |
| `lang/ru.json` | **результат сборки**, его читает Foundry |
| `scripts/ru-shim.mjs` | шим локализации выпадающих списков (ES-модуль) |
| `work/source/*.json` | английские части, разбитые по namespace (только чтение) |
| `work/translated/*.json` | русские части — **здесь правят перевод** |
| `work/en.snapshot.json` | снимок английского `en.json`, с которым сверяются |
| `work/glossary.tsv` | глоссарий, 396 терминов (`en`, `ru`, `abbr`, `category`) |
| `work/TRANSLATION_GUIDE.md` | правила перевода; это же промпт для `batch_translate.py` |
| `work/literal-labels.json` | захардкоженные подписи: ключ — английская строка |
| `work/system-overlay-ru.json` | 146 ключей `ACKS.*`, которые модуль печатает напрямую |
| `work/literal-candidates.json` | кандидаты, извлечённые из JS оригинала |
| `work/manifest.json` | список частей: 67 файлов, 14 111 ключей |
| `tools/*.py` | весь конвейер сборки и проверок |
| `dist/acks-extras-ru.zip` | собранный модуль для установки; лежит в git |
| `work/logs/` | исторические логи пакетного перевода, не источник правды |

## Поток данных

```
upstream lang/en.json
        │  split.py --size 250 (нарезка по namespace)
        ▼
work/source/<NAMESPACE>.<NN>.json      английский текст, ~250 ключей на часть
        │  перевод (check_part.py проверяет одну часть)
        ▼
work/translated/<NAMESPACE>.<NN>.json  русский текст, те же ключи и порядок
        │  merge.py
        │    + work/literal-labels.json    (ключи — сами английские подписи)
        │    + work/system-overlay-ru.json (ключи ACKS.*)
        ▼
lang/ru.json  →  build_zip.py  →  dist/acks-extras-ru.zip
```

Части нарезаются по первому сегменту ключа до точки. Части и их размеры описаны
в `work/manifest.json`; `merge.py` всегда берёт порядок ключей из оригинала.
Для текущей версии: 14 111 исходных ключей, 14 918 ключей в `lang/ru.json`
(14 111 + 661 literal + 146 overlay).

## Обязательная настройка окружения

Все скрипты ищут оригинальный модуль через `tools/upstream.py`. Автопоиск берёт
первый подходящий каталог из соседних и **не сверяет версию** с `module.json`.
Рядом с репозиторием лежат несколько чекаутов оригинала, поэтому путь нужно
задавать явно и сверять с `flags.sourceVersion`:

```bash
# для текущей ветки main нужен оригинал 2026.12.9
export ACKS_EXTRAS_DIR="../acks-extras-ru old/module"
```

Проверка, что взят правильный оригинал:

```bash
python3 tools/upstream.py
python3 -c "import json;print(len(json.load(open('work/en.snapshot.json'))))"  # 10878
```

Ориентир для `2026.12.9`: 10 878 верхнеуровневых ключей в снимке, 14 111
плоских ключей в `validate.py`. Если `validate.py` показывает 14 586 исходных
ключей — случайно взят оригинал 2026.12.12; если после обновления пакета
показывает 14 111 при новом снимке — наоборот, остался старый. После смены
версии оригинала обязательно обнови `ACKS_EXTRAS_DIR`.

## Команды

| Команда | Назначение |
|---|---|
| `python3 tools/check_part.py <part>` | проверить одну часть: ключи, `{...}`, HTML, CJK, «не переведено» |
| `python3 tools/check_part.py --all` | проверить все части (строгая проверка перевода) |
| `python3 tools/merge.py` | собрать `lang/ru.json` из частей, literal и overlay |
| `python3 tools/test_expand.py` | эмуляция `foundry.utils.expandObject` (ключи не теряются) |
| `python3 tools/validate.py` | сверить `lang/ru.json` с оригиналом; `--strict` — падать и на warnings |
| `python3 tools/check_literals.py` | набор literal-ключей должен точно совпадать с кандидатами |
| `python3 tools/check_overlay.py [en.json]` | ключи overlay есть в системе ACKS, подстановки/теги совпадают |
| `python3 tools/review.py [--limit N]` | терминологический дозор: запрещённые варианты, латиница |
| `python3 tools/report.py [--plural]` | покрытие по namespace и просмотр plural-ключей |
| `python3 tools/check_all.py [--build]` | весь конвейер: merge → expand → validate → literals → overlay → review (+ ZIP) |
| `python3 tools/build_zip.py` | собрать `dist/acks-extras-ru.zip` |
| `python3 tools/split.py --size 250` | пересобрать `work/source` и `work/manifest.json` из оригинала |
| `python3 tools/sync_upstream.py /path/en.json` | diff нового оригинала с текущим снимком (ничего не меняет) |
| `python3 tools/extract_literals.py` | обновить `literal-candidates.json` из JS оригинала |
| `python3 tools/batch_translate.py --workers 6 [--only PART]` | массовый перевод через `opencode run` (нужен CLI) |

В этой ветке **нет** `sync_parts.py` и `apply_translations.py`: перенос переводов
по ключам и массовое применение плоского файла здесь не автоматизированы
(эти инструменты появились в ветке `update/2026.12.12`).

## Правила перевода (кратко)

Полные правила — `work/TRANSLATION_GUIDE.md`, терминология — `work/glossary.tsv`.
Если меняешь правила, обновляй и гид: `batch_translate.py` вставляет его в промпт.

1. Не меняй ключи, их количество и порядок. Значения — только строки.
2. Сохраняй `{name}`, `{count}` и любые `{...}`: те же имена и столько же раз.
3. Сохраняй HTML-теги, `@UUID[...]`, формулы, кости, числа, коды, URL.
4. Не добавляй и не убирай двоеточия, многоточия, ведущие/замыкающие пробелы.
5. Стиль UI: коротко, инфинитив/имперсонально, без «ты» и «вы»; кнопки — с заглавной.
6. Кавычки — «ёлочки», вложенные — „лапки“. Ссылки `RR p.267` не трогай;
   главы пиши как `RR гл. 8` (merge сам нормализует `RR ch./Chapter` → `RR гл.`).
7. Термины: Judge → Арбитр, Proficiencies → Навыки, Armor Class → Класс брони (КБ),
   Hit Dice → Кости Здоровья (КЗ), Hit Points → Очки Здоровья (ОЗ), XP → Опыт (ОП).
   Запрещены «Судья», «Ведущий», «Хиты», «ХП», «Класс Защиты», «Профа» (см. `review.py`).
8. Множественное число: у модуля только `.one`/`.other`, формулируй нейтрально
   («Раундов: {amount}»), а не «{amount} раундов». `.other` без парного `.one` —
   это «Прочее/Другое», а не множественное число.
9. Латинскими допустимо оставлять имена собственные, названия книг, аббревиатуры
   (AC, HD, XP, GP), коды и технические ключи. Всё остальное — переводить.

## Инварианты и частые ловушки

- **Не редактируй** `lang/ru.json`, `work/source/*`, `work/manifest.json` вручную.
- **`check_all.py` возвращает 0 даже при `problems > 0`**: для `validate` и `review`
  код 1 разрешён. Всегда читай сводку (`problems`, `missing`, `extra`), а не только
  код возврата. `review.py` вообще всегда завершается успешно — его находки
  анализируются вручную (латинские названия книг и технические ключи — норма).
- `sync_upstream.py` сравнивает новый файл с **текущим** `work/en.snapshot.json`.
  Поэтому сначала запускай его, и только потом заменяй снимок. Порядок из README
  («замените снимок, затем запустите sync_upstream») даёт пустой diff.
- После `split.py` границы частей могут сдвинуться: старые `work/translated/*.json`
  перестанут совпадать с новыми `work/source/*.json`. Автоматического переноса
  в `main` нет — сверяй `check_part.py --all` и переноси значения по ключам.
  Для больших обновлений проще взять `tools/sync_parts.py` из ветки
  `update/2026.12.12` или делать обновление там.
- `merge.py` молча пропускает часть с битым JSON (`skip ... invalid JSON`).
  После массовых правок запускай `check_part.py --all`.
- `merge.py` не переносит «лишние» ключи: переводы удалённых ключей просто исчезают.
  Строки без букв (только теги/подстановки/пунктуация) копируются из оригинала.
- `split.py` сносит только `work/source` (и `work/manifest.json`), но не
  `work/translated`. Не запускай его без нужды: это не безопасное обновление.
- Ключи `literal-labels.json` — это **английские строки**, а не dotted-ключи.
  Они должны точно совпадать с `literal-candidates.json`; точка в ключе запрещена
  (Foundry развернёт её в вложенный объект). Пустые значения запрещены.
- `system-overlay-ru.json` — только те 146 ключей, которые модуль печатает напрямую.
  Не превращай его в полный перевод системы ACKS. `check_overlay.py` по умолчанию
  смотрит `~/.local/share/FoundryVTT/Data/systems/acks/lang/en.json`; путь можно
  передать аргументом.
- `scripts/ru-shim.mjs` выставляет `localize=true` только если он не задан явно.
  `localize=false` трогать нельзя — это пользовательские данные и имена предметов.
- `batch_translate.py` удаляет целевой файл перед попыткой, делает до 3 попыток,
  требует установленный `opencode` CLI и пишет логи в `work/logs/` (часть логов
  уже в git, новые появятся как неотслеживаемые).
- CI (`.github/workflows/build.yml`) проверяет только синтаксис JSON и собирает ZIP.
  Проверки перевода в CI **не запускаются** — их надо гонять локально.
- `.gitignore` в `main` минимальный (`__pycache__`, `*.pyc`, `.venv`, `.DS_Store`).
  Не коммить отчёты, временные JSON и новые логи, если это не часть задачи.
- `dist/acks-extras-ru.zip` хранится в git: после изменений в `lang/`, `scripts/`
  или `module.json` пересобери архив, если готовишь релиз.

## Рецепты

### Исправить или добавить перевод

1. Найди ключ: `grep -n '"KEY"' work/source/*.json`.
2. Отредактируй значение в `work/translated/<та же часть>.json`.
3. `python3 tools/check_part.py <часть>` → исправь замечания.
4. `python3 tools/merge.py`, затем `python3 tools/check_all.py`.

### Обновить пакет под новый оригинал

1. Получи новый `lang/en.json`, **не заменяя** текущий снимок.
2. `python3 tools/sync_upstream.py /path/to/new/en.json` — сохрани списки
   добавленных, удалённых и изменённых ключей; это единственный diff-отчёт.
3. Замени снимок: `cp /path/to/new/en.json work/en.snapshot.json`.
4. `python3 tools/split.py --size 250` — пересоберёт `work/source` и manifest.
5. Перенеси переводы в новые части по ключам (автопереноса в `main` нет) и
   переведи новые ключи; изменённый английский перепроверь вручную.
6. `python3 tools/extract_literals.py`, обнови `work/literal-labels.json`,
   затем `python3 tools/check_literals.py`.
7. Подними версию в `module.json` (`version`, `flags.sourceVersion`, при
   необходимости `relationships.requires.minimum`), добавь запись в `CHANGELOG.md`.
8. `ACKS_EXTRAS_DIR=/path/to/new/acks-extras python3 tools/check_all.py --build`.

Версия пакета: `<версия оригинала>-ru.<номер>`, например `2026.12.9-ru.1`.

### Добавить захардкоженную подпись

1. `python3 tools/extract_literals.py` — обновит кандидатов из `scripts/**/*.mjs`.
2. Добавь в `work/literal-labels.json` пару `"English label": "Русская подпись"`.
3. `python3 tools/check_literals.py` — наборы должны совпасть, без точек и пустых.
4. `python3 tools/check_all.py`.

### Добавить системный ключ ACKS

1. Убедись, что ключ реально печатается модулем напрямую (иначе он не нужен).
2. Добавь `"ACKS.Key": "Перевод"` в `work/system-overlay-ru.json`.
3. `python3 tools/check_overlay.py [путь/к/systems/acks/lang/en.json]`.
4. `python3 tools/check_all.py`.

## Готово, если

- `python3 tools/check_part.py --all` → `All <N> part(s) OK`;
- `ACKS_EXTRAS_DIR="../acks-extras-ru old/module" python3 tools/check_all.py` →
  `missing: 0`, `extra: 0`, `problems: 0`, `literals: OK`, `overlay: OK`;
- `validate.py` показывает 14 111 исходных и 14 918 итоговых ключей для 2026.12.9;
- находки `review.py` просмотрены, новых реальных ошибок нет;
- для релиза: версия и `CHANGELOG.md` обновлены, ZIP пересобран.

## Стиль изменений

- JSON: UTF-8, отступ 2 пробела, `ensure_ascii=False`, завершающий перевод строки,
  порядок ключей как в исходной части.
- Коммиты — по-русски, в стиле истории: «Обновление перевода до ACKS II — Extras …»,
  «Полный русский перевод …». Один коммит — одна логическая порция работы.
