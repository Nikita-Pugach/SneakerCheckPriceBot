"""Command-line wrapper around the backup inside the package."""

from sneaker_bot.services.backup import make_backup


def main() -> int:
    try:
        path, removed = make_backup()
    except FileNotFoundError as exc:
        print(exc)
        return 1

    size_kb = path.stat().st_size / 1024
    total = len(list(path.parent.glob("bot-*.db")))
    print(f"бэкап: {path} ({size_kb:.0f} КБ)")
    print(f"копий в папке: {total}, удалено старых: {removed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
