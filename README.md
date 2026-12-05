# SneakerCheckPriceBot

A Telegram bot that finds and compares sneaker prices across stores and delivers
the latest sneaker news - asynchronous, container-ready, and small enough to read
in one sitting.

[Русская версия](./README_RU.md)

![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![License](https://img.shields.io/badge/license-MIT-green)
[![tests](https://github.com/Nikita-Pugach/SneakerCheckPriceBot/actions/workflows/tests.yml/badge.svg)](https://github.com/Nikita-Pugach/SneakerCheckPriceBot/actions/workflows/tests.yml)
![ruff](https://img.shields.io/badge/ruff-checked-261230)
![mypy](https://img.shields.io/badge/mypy-checked-2A6DB2)

> Try it: [@SneakersCheckPrice_bot](https://t.me/SneakersCheckPrice_bot)

## Screenshots

| Main menu | Choosing a brand |
|---|---|
| ![Main menu](docs/screenshots/menu.png) | ![Brand buttons](docs/screenshots/brands.png) |

| Choosing a model | Choosing a size |
|---|---|
| ![Model buttons](docs/screenshots/model-choice.png) | ![Size buttons](docs/screenshots/sizes.png) |

## What it does

- **Price check** - searches several stores and shows matching offers with prices
  and links.
- **Guided search** - instead of one free-text prompt the bot walks the user
  through brand → model → size as a conversation (aiogram FSM), with a "show
  everything" shortcut at every step.
- **News** - up to ten sneaker headlines from several RSS feeds, filtered so
  film, TV and music stories never get through.
- **Size guide** - measure your foot once and see the matching EU size for
  Nike, Jordan, Adidas, Puma, New Balance, Reebok, Vans, Converse, Asics,
  Mizuno, Under Armour and Saucony; the measurement is remembered for next
  time.
- **Subscription gate** - the bot checks that the user is subscribed to a channel
  before unlocking the menu.
- **Menu-driven UI** - inline keyboards, no commands to memorise beyond `/start`.
- **Price filters** - a price cap, new or used only, and Kufar listings
  narrowed to Minsk, with pagination for long result lists.
- **Size-aware search** - the size picked in the guided search filters Kufar
  (up to 20 matches); bunt.by and sneakers.by do not publish sizes, so their
  results are marked as unchecked.
- **Search history** - every search is stored in SQLite and can be replayed
  with one tap; a repeat also shows how the price moved since last time.
- **Price watches** - follow a query, optionally with a target price; the bot
  checks every three hours and sends a morning digest.
- **Typed queries** - `nike air max 42` in the chat turns into a one-tap
  search, the buttons stay available.

## Sources

| Store | How it is read |
|---|---|
| bunt.by | its public WooCommerce Store API, price and link in one response |
| sneakers.by | catalogue pages, then the product page for the price |
| kufar.by | its public JSON search API, prices come with the results |

Kufar is a classifieds board, so conditions and prices vary - it is there for
coverage, not as a shop. A new store is a module in `sneaker_bot/parsers/` with a
search function and a price extractor.

### Crawling policy

The bot reads only catalogue pages, paginates the way each store allows, waits
between pages, keeps at most six product pages in flight and introduces itself
with an honest user-agent. Both stores' `robots.txt` disallow their search
endpoints; the bot never calls them. When a store answers 403, that answer is
respected instead of bypassed with a headless browser.

## How the search flow works

```
/start → subscription check → main menu
                                 │
                    ┌────────────┴────────────┐
                 Prices                     News
                    │                         │
        brand → model → size          last N hours
                    │                         │
             parse stores → offers      headlines
```

State machine: `aiogram.fsm`. Parsing: `aiohttp` + BeautifulSoup, one module per
store, so adding a store means adding one function and registering it.

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.12 |
| Bot framework | aiogram 3.x |
| HTTP / parsing | aiohttp, BeautifulSoup, lxml |
| News | feedparser |
| Config | python-dotenv |
| Packaging | Poetry |
| Lint and types | ruff, mypy, pre-commit |
| Runtime | Docker (python:3.12-slim) |

## Quick start

```bash
git clone https://github.com/Nikita-Pugach/SneakerCheckPriceBot.git
cd SneakerCheckPriceBot
poetry install
cp .env.template .env      # then fill in the values
poetry run python -m sneaker_bot.main
```

You need a bot token from [@BotFather](https://t.me/BotFather) and a channel the
bot can check subscriptions against.

## Code quality

```bash
ruff check .        # lint
mypy sneaker_bot    # types
pytest -q           # tests
pre-commit install  # the same checks before every commit
```

CI runs all three on every push.

## Configuration

Everything comes from `.env` (see [`.env.template`](./.env.template)):

| Variable | Purpose |
|---|---|
| `SECRET_TOKEN_BOT` | Telegram bot token |
| `ID_CHANNEL` | Channel used for the subscription check |
| `ADMIN_ID` | Optional; where crash and health alerts go, defaults to `ID_CHANNEL` |
| `NEWS_URL` | RSS feed for the news section |
| `LAST_HOURS` | How far back to look for news |
| `MAX_PAGES`, `MAX_PAGES_SNEAK`, `PER_CAT` | How deep the parsers go |
| `USER_AGENT` | User-Agent header for HTTP requests |
| `SNEAKERS_WOMEN_URL`, `SNEAKERS_MEN_URL` | Store catalogue URLs |
| `DB_PATH` | Optional; SQLite path, defaults to `data/bot.db` (Docker: `/app/data/bot.db`) |
| `LOG_PATH` | Optional; log path, defaults to `data/bot.log` |

Nothing secret is committed: `.env` is ignored, `.env.template` holds placeholders.

## Docker

```bash
docker compose up -d --build
docker compose logs -f
```

`docker-compose.yml` mounts `./data` into the container and points
`DB_PATH` at it, so the search history survives image rebuilds. Without
that volume every `docker compose up --build` starts with an empty history.

The image installs dependencies from the lock file and starts
`python -m sneaker_bot.main`.

### Without compose

```bash
docker build -t sneaker-bot .
docker run --rm --env-file .env -v "$PWD/data:/app/data" \
  -e DB_PATH=/app/data/bot.db sneaker-bot
```

Run either the container or the local bot, never both: Telegram allows a
single long poller, and the second one dies with `409 Conflict`.

## Keeping it running

The bot is started by hand, on purpose: it should never decide on its own to
wake Docker on a laptop.

`bot_menu.cmd` is a small menu with five actions:

```
1. start   - open Docker Desktop if needed, wait for the engine, compose up -d
2. stop    - docker compose down
3. logs    - last 20 lines of the container log
4. backup  - consistent copy of data/bot.db into data/backups, keeps 14 days
0. exit
```

The backup uses the SQLite backup API rather than a file copy: the bot writes
in WAL mode, and a plain copy can catch a half-written page. Snapshots are
named `bot-YYYY-MM-DD.db`, so one per day and older ones are pruned.

Put a shortcut to it on the Desktop:

```powershell
$desktop = [Environment]::GetFolderPath('Desktop')
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut("$desktop\Bot.lnk")
$lnk.TargetPath = "$env:SystemRoot\System32\cmd.exe"
$lnk.Arguments = '/c ""' + $PWD + '\bot_menu.cmd""'
$lnk.WorkingDirectory = $PWD
$lnk.Save()
```

Opening Docker Desktop by hand does the same job: the container has
`restart: unless-stopped` and comes back with the engine.

For a machine without Docker, `run_bot.ps1` runs the bot natively and restarts
it after a crash, backing off from 5 seconds up to 5 minutes. The bot writes
`data/bot.log` (rotated at 5 MB, three files) and the wrapper appends every
exit to `data/run.log`.

An unhandled exception is reported to `ADMIN_ID` (the channel by default)
right before the process exits, so a silent death turns into a message.

Once a day, at 10:30, the bot runs housekeeping: a canary search checks that
every shop still returns products, old searches are pruned to the newest 100
per user, and a database snapshot goes to `data/backups`. The snapshot uses the
SQLite backup API, so it is consistent while the bot keeps writing. Menu item 4
does the same snapshot on demand.

A shop that quietly returns nothing is worse than a crash: the bot keeps
answering "nothing found" and nobody notices.

## Project layout

```
sneaker_bot/
├── handlers/     routers for commands and button callbacks
├── menu/         keyboards and menu texts
├── parsers/      price and news parsers
├── services/     message sending, text building, shared logic
├── setting.py    bot and dispatcher setup
├── startup.py    command registration
├── sub_checker.py subscription check
├── tasks.py      async task helpers
└── main.py       entry point
```

## FAQ

**The bot does not start.** Check `.env` - a missing `SECRET_TOKEN_BOT` is the
usual cause. Then confirm Python 3.12 and Poetry are installed.

**How do I add a store?** Add a parser function in `parsers/price_parser.py` and
call it from the search flow.

**How do I change menus or texts?** `menu/` for keyboards,
`services/send_messages.py` for messages.

## Authors

- [Kirill](https://github.com/Kirill-Unix) - project skeleton: handlers split,
  menus, news and price parsers, first Docker packaging.
- [Nikita Pugach](https://github.com/Nikita-Pugach) - search pipeline, price
  filters, search history, price watches, Kufar and bunt.by APIs, tests, CI,
  Docker setup, documentation.

## License

MIT. See [LICENSE](./LICENSE).
