# Grok Build на русском

[![Release](https://img.shields.io/github/v/release/Aeroflot2021/grok-build-russifier?label=release)](https://github.com/Aeroflot2021/grok-build-russifier/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue)

![Grok Build на русском](docs/og.png)

**[Сайт проекта →](https://aeroflot2021.github.io/grok-build-russifier/)** · **[Инструкция](https://aeroflot2021.github.io/grok-build-russifier/kak-rusifitsirovat-grok-build.html)** · **[Скачать v1.0.0](https://github.com/Aeroflot2021/grok-build-russifier/releases/tag/v1.0.0)**

Полная русификация интерфейса **Grok Build** — приложения на базе Cursor от xAI.

Это не расширение и не языковой пакет IDE: переводятся само приложение, его меню,
настройки, чат, композер, боковая панель, кнопки, подсказки и диалоги.

Русификатор работает полностью локально, ничего не отправляет в интернет и не
требует устанавливать сторонние библиотеки.

> Неофициальный проект. Не связан с xAI, Cursor или Anysphere.
> Все изменения выполняются только на вашем компьютере.

---

## Возможности

- русский интерфейс Grok Build, а не только подсветка кода;
- установка и восстановление в один клик;
- автоматический поиск Grok Build;
- сохранение резервной копии оригинального интерфейса;
- пересчёт контрольной суммы, чтобы приложение не считало установку повреждённой;
- понятное окно на Tkinter — без консоли и без pip-зависимостей;
- работа после обновлений Grok Build: достаточно нажать «Обновить русификацию».

---

## Требования

- Windows 10/11;
- установленный **Grok Build** (папка `%LOCALAPPDATA%\Programs\cursor`);
- Python 3.10+ с Tkinter (в обычной установке Python для Windows уже есть).

Проверено на Grok Build **3.34.8**.

---

## Быстрый старт

1. Скачайте репозиторий (Code → Download ZIP) или клонируйте:

   ```bat
   git clone https://github.com/Aeroflot2021/grok-build-russifier.git
   cd grok-build-russifier
   ```

2. Запустите:

   ```bat
   python "Запустить.py"
   ```

   Или двойным щелчком по **`Запустить без консоли.vbs`** — тогда не будет
   лишнего чёрного окна.

3. Нажмите **«Русифицировать интерфейс»**.

Если Windows открывает `.py` в редакторе вместо запуска: правый клик →
**Открыть с помощью** → **Python**, либо используйте `.vbs`.

---

## Что делают кнопки

| Кнопка | Действие |
|---|---|
| **Русифицировать интерфейс** | Устанавливает русский язык. Если Grok Build открыт, приложение закроет его, поставит перевод, пересчитает контрольную сумму и запустит Grok Build заново. |
| **Обновить русификацию** | Появляется, когда перевод уже установлен. Повторная установка безопасна: словари просто обновятся. |
| **Запустить Grok Build** | Запускает Grok Build с правильным окружением (без `ELECTRON_RUN_AS_NODE`). |
| **Восстановить оригинал** | Удаляет русификатор и возвращает английский интерфейс. |
| **Проверить статус** | Заново ищет приложение и проверяет, установлен ли перевод. |

---

## После обновления Grok Build

Обновление заменяет `workbench.html`, поэтому русский интерфейс может пропасть.
Откройте русификатор и нажмите **«Обновить русификацию»** — этого достаточно.

Если версия приложения сильно изменилась и часть строк снова стала английской,
словари можно дополнить: см. раздел «Как это работает».

---

## Как это работает

Grok Build — Electron-приложение Cursor. Интерфейс рисуется веб-страницей
`resources/app/out/vs/code/electron-sandbox/workbench/workbench.html`.

Русификатор:

1. находит установленный Grok Build;
2. сохраняет оригинальный `workbench.html` в `russifier/backups/`;
3. копирует в `workbench` два движка и два словаря:
   - `ru_nls.js` + `ru_nls_data.js` — перевод системных строк через
     `_VSCODE_NLS_MESSAGES`;
   - `ru_dom.js` + `ru_dom_data.js` — перевод видимого DOM: меню, кнопок,
     подсказок, настроек, автоматизаций;
4. добавляет в `workbench.html` строку подключения `ru_dom.js`;
5. пересчитывает SHA-256 контрольную сумму `workbench.html` в `product.json`,
   чтобы Grok Build не показывал предупреждение о повреждённой установке.

При восстановлении оригинальный HTML возвращается, а контрольная сумма
пересчитывается заново.

### Структура репозитория

```
grok-build-russifier/
├── Запустить.py                  ← запуск с консолью
├── Запустить.pyw                 ← запуск без консоли
├── Запустить без консоли.vbs     ← удобный запуск для Windows
├── README.md
├── LICENSE
└── russifier/
    ├── core.py                   ← поиск, установка, восстановление, checksum
    ├── gui.py                    ← окно приложения
    └── runtime/
        ├── ru_nls.js             ← движок перевода системных строк
        ├── ru_nls_data.js        ← словарь NLS
        ├── ru_dom.js             ← движок перевода DOM
        └── ru_dom_data.js        ← словарь интерфейса
```

Папка `russifier/backups/` создаётся автоматически при установке и не входит в
репозиторий: в ней лежит оригинальный `workbench.html` конкретной установки.

---

## Ограничения

- Некоторые технические названия остаются латиницей: имена моделей, плагинов,
  команд, расширений и служебные строки. Это нормально.
- Перевод рассчитан на структуру интерфейса Grok Build 3.34.8. После крупного
  обновления отдельные новые строки могут остаться английскими — их можно
  добавить в словарь.
- Приложение работает только с Grok Build для Windows. Cursor и другие
  редакторы не затрагиваются.
- Это неофициальная модификация. Используйте на свой риск.

---

## Безопасность

- Никаких сетевых запросов: всё работает офлайн.
- Никаких сторонних Python-пакетов: только стандартная библиотека.
- Перед изменениями сохраняется резервная копия.
- Кнопка «Восстановить оригинал» возвращает интерфейс в исходное состояние.
- В репозитории нет файлов Grok Build, только код русификатора и словари.

---

## Благодарности

- Русские переводы системных строк VS Code — из официального языкового пакета
  Microsoft (MIT).
- Проект вдохновлён открытыми работами по локализации Cursor.

Grok Build, Cursor и связанные названия принадлежат их правообладателям.

---

## English

Community, MIT-licensed Russian UI localization for the Grok Build desktop
client (Cursor-based) on Windows 10/11. The installer is written in Python,
applies NLS + DOM dictionaries, creates a backup, and restores the original
interface in one click.

1. Download `grok-build-russifier-1.0.0.zip` from the [latest release](https://github.com/Aeroflot2021/grok-build-russifier/releases/latest).
2. Unpack and run `Запустить.py`.
3. Press **«Установить русский»**.

- [Project site](https://aeroflot2021.github.io/grok-build-russifier/)
- [Russian installation guide](https://aeroflot2021.github.io/grok-build-russifier/kak-rusifitsirovat-grok-build.html)

Not affiliated with xAI, Anysphere, or Cursor.

---

## Лицензия

MIT. См. [LICENSE](LICENSE).
