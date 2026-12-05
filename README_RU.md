# SneakerCheckPriceBot

Telegram-бот, который ищет и сравнивает цены на кроссовки в нескольких
магазинах и присылает свежие новости из мира кроссовок. Асинхронный, готов к
запуску в Docker, достаточно компактный, чтобы прочитать целиком.

[English version](./README.md)

![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![License](https://img.shields.io/badge/license-MIT-green)
[![tests](https://github.com/Nikita-Pugach/SneakerCheckPriceBot/actions/workflows/tests.yml/badge.svg)](https://github.com/Nikita-Pugach/SneakerCheckPriceBot/actions/workflows/tests.yml)
![ruff](https://img.shields.io/badge/ruff-checked-261230)
![mypy](https://img.shields.io/badge/mypy-checked-2A6DB2)

> Попробовать: [@SneakersCheckPrice_bot](https://t.me/SneakersCheckPrice_bot)

## Скриншоты

| Главное меню | Выбор бренда |
|---|---|
| ![Главное меню](docs/screenshots/menu.png) | ![Кнопки брендов](docs/screenshots/brands.png) |

| Выбор модели | Выбор размера |
|---|---|
| ![Кнопки моделей](docs/screenshots/model-choice.png) | ![Кнопки размеров](docs/screenshots/sizes.png) |

## Что умеет

- **Проверка цен** - ищет по нескольким магазинам и показывает подходящие
  предложения с ценами и ссылками.
- **Пошаговый поиск** - вместо одного текстового запроса бот ведёт диалог
  бренд → модель → размер (FSM в aiogram), на каждом шаге есть кнопка
  «посмотреть всё».
- **Новости** - до десяти заголовков из нескольких RSS-лент, с фильтром,
  отсекающим кино, сериалы и музыку.
- **Подбор размера** - измерьте стопу один раз и посмотрите EU-размер для
  Nike, Jordan, Adidas, Puma, New Balance, Reebok, Vans, Converse, Asics,
  Mizuno, Under Armour и Saucony; значение запоминается.
- **Проверка подписки** - меню открывается только подписчикам канала.
- **Меню на кнопках** - запоминать нужно только `/start`.
- **Фильтры** - цена, только новые или только б/у, объявления Kufar по Минску,
  плюс постраничный вывод длинных списков.
- **Поиск с размером** - выбранный размер фильтрует Kufar (до 20 объявлений);
  у bunt.by и sneakers.by размеров в данных нет, поэтому их выдача помечается
  как непроверенная.
- **История поиска** - каждый запрос сохраняется в SQLite и повторяется одним
  касанием; при повторе видно, как изменилась цена.
- **Подписка на цену** - следит за запросом, можно задать свою цену; проверка
  раз в три часа и утренний дайджест.
- **Запрос текстом** - `nike air max 42` в чате превращается в поиск, кнопки
  остаются на месте.

## Источники

| Магазин | Как читается |
|---|---|
| bunt.by | публичный WooCommerce API, цена и ссылка в одном ответе |
| sneakers.by | страницы каталога, затем страница товара ради цены |
| kufar.by | публичный JSON API поиска, цена приходит вместе с выдачей |

Kufar - это объявления, а не магазин: состояние и цены там разные, он добавлен
ради охвата. Новый магазин - это модуль в `sneaker_bot/parsers/` с функцией
поиска и извлечением цены.

### Политика обхода

Бот читает только страницы каталога, листает их тем способом, который разрешён
магазином, делает паузы между страницами, держит не больше шести страниц товаров
одновременно и представляется честным User-Agent. В `robots.txt` обоих
магазинов поисковые адреса запрещены - бот их не вызывает. Ответ 403 уважается,
а не обходится headless-браузером.

## Как устроен поиск

```
/start → проверка подписки → главное меню
                                 │
                    ┌────────────┴────────────┐
                 Цены                     Новости
                    │                         │
        бренд → модель → размер      за последние N часов
                    │                         │
             парсинг магазинов → предложения  заголовки
```

Состояния - `aiogram.fsm`. Парсинг - `aiohttp` + BeautifulSoup, отдельный модуль
на магазин: чтобы добавить магазин, достаточно одной функции и её регистрации.

## Стек

| Слой | Выбор |
|---|---|
| Язык | Python 3.12 |
| Фреймворк бота | aiogram 3.x |
| HTTP и парсинг | aiohttp, BeautifulSoup, lxml |
| Новости | feedparser |
| Конфигурация | python-dotenv |
| Пакеты | Poetry |
| Линтер и типы | ruff, mypy, pre-commit |
| Запуск | Docker (python:3.12-slim) |

## Быстрый старт

```bash
git clone https://github.com/Nikita-Pugach/SneakerCheckPriceBot.git
cd SneakerCheckPriceBot
poetry install
cp .env.template .env      # затем заполнить значения
poetry run python -m sneaker_bot.main
```

Понадобится токен от [@BotFather](https://t.me/BotFather) и канал, подписку на
который бот будет проверять.

## Качество кода

```bash
ruff check .        # линтер
mypy sneaker_bot    # типы
pytest -q           # тесты
pre-commit install  # те же проверки перед каждым коммитом
```

CI запускает все три на каждый пуш.

## Конфигурация

Всё берётся из `.env` (см. [`.env.template`](./.env.template)):

| Переменная | Назначение |
|---|---|
| `SECRET_TOKEN_BOT` | Токен Telegram-бота |
| `ID_CHANNEL` | Канал для проверки подписки |
| `NEWS_URL` | RSS-лента для новостей |
| `LAST_HOURS` | За сколько часов собирать новости |
| `MAX_PAGES`, `MAX_PAGES_BUNT`, `MAX_PAGES_SNEAK`, `PER_CAT` | Глубина обхода парсеров |
| `USER_AGENT` | User-Agent для HTTP-запросов |
| `SNEAKERS_WOMEN_URL`, `SNEAKERS_MEN_URL` | Каталоги магазина |
| `BASE_URL`, `CATALOG_MEN_PATH`, `CATALOG_WOMEN_PATH` | Каталоги второго магазина |

Секретов в репозитории нет: `.env` игнорируется, в `.env.template` только
заглушки.

## Docker

```bash
docker compose up -d --build
docker compose logs -f
```

`docker-compose.yml` монтирует `./data` внутрь контейнера и указывает
`DB_PATH` в эту папку, поэтому история поисков переживает пересборку образа.
Без volume каждый `docker compose up --build` начинал бы с пустой историей.

Образ ставит зависимости из lock-файла и запускает `python -m sneaker_bot.main`.

### Без compose

```bash
docker build -t sneaker-bot .
docker run --rm --env-file .env -v "$PWD/data:/app/data" \
  -e DB_PATH=/app/data/bot.db sneaker-bot
```

Запускайте либо контейнер, либо локального бота - но не оба сразу: Telegram
держит только один long polling, второй процесс падает с `409 Conflict`.

## Запуск и остановка

Бот запускается вручную, намеренно: он не должен сам решать, когда будить
Docker на ноутбуке.

`bot_menu.cmd` - маленькое меню из пяти пунктов:

```
1. запустить - открыть Docker Desktop при необходимости, дождаться движка,
               выполнить docker compose up -d
2. остановить - docker compose down
3. логи      - последние 20 строк лога контейнера
4. бэкап     - консистентная копия data/bot.db в data/backups, хранится 14 дней
0. выход
```

Бэкап делается через backup API SQLite, а не копированием файла: бот пишет в
режиме WAL, и обычный `copy` может поймать недописанную страницу. Копии
называются `bot-ГГГГ-ММ-ДД.db` - одна в день, старые удаляются.

Ярлык на рабочий стол:

```powershell
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut("$desktop\Бот.lnk")
$lnk.TargetPath = "$env:SystemRoot\System32\cmd.exe"
$lnk.Arguments = '/c ""' + $PWD + '\bot_menu.cmd""'
$lnk.WorkingDirectory = $PWD
$lnk.Save()
```

Открыть Docker Desktop вручную - то же самое: у контейнера
`restart: unless-stopped`, он поднимется вместе с движком.

Для машины без Docker есть `run_bot.ps1`: он запускает бота локально и
перезапускает после падения, увеличивая паузу с 5 секунд до 5 минут. Бот
пишет `data/bot.log` (ротация на 5 МБ, три файла), обёртка дописывает каждый
выход в `data/run.log`.

Необработанное исключение уходит в `ADMIN_ID` (по умолчанию - канал) прямо
перед завершением процесса, так что тихая смерть превращается в сообщение.

Раз в день, в 10:30, бот делает обслуживание: проверочный поиск убеждается,
что все магазины отвечают товарами, старые поиски подрезаются до последних
100 на пользователя, а снимок базы кладётся в `data/backups`. Снимок делается
через backup API SQLite, поэтому он консистентен, пока бот продолжает писать.
Пункт 4 в меню делает такой же снимок по требованию.

Магазин, который молча отдаёт пустоту, хуже падения: бот продолжает отвечать
«ничего не найдено», и никто этого не замечает.

## Структура проекта

```
sneaker_bot/
├── handlers/     роутеры команд и callback-кнопок
├── menu/         клавиатуры и тексты меню
├── parsers/      парсеры цен и новостей
├── services/     отправка сообщений, сборка текста, общая логика
├── setting.py    настройка бота и диспетчера
├── startup.py    регистрация команд
├── sub_checker.py проверка подписки
├── tasks.py      вспомогательные async-задачи
└── main.py       точка входа
```

## Частые вопросы

**Бот не запускается.** Проверьте `.env` - чаще всего забыт `SECRET_TOKEN_BOT`.
Затем убедитесь, что установлены Python 3.12 и Poetry.

**Как добавить магазин?** Добавьте функцию-парсер в `parsers/price_parser.py` и
вызовите её из сценария поиска.

**Как поменять меню или тексты?** Клавиатуры - в `menu/`, сообщения - в
`services/send_messages.py`.

## Авторы

- [Kirill](https://github.com/Kirill-Unix) - каркас проекта: разделение на
  хендлеры, меню, парсеры новостей и цен, первая упаковка в Docker.
- [Nikita Pugach](https://github.com/Nikita-Pugach) - поиск и фильтры,
  история запросов, подписки на цену, API Kufar и bunt.by, тесты, CI,
  настройка Docker, документация.

## Лицензия

MIT. См. [LICENSE](./LICENSE).
