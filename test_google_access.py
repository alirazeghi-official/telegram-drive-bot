from pathlib import Path

import bot


def main() -> None:
    for file_format in ("xlsx", "pdf"):
        file_path: Path | None = None
        try:
            file_path = bot.download_export(file_format)
            print(f"{file_format.upper()} OK - downloaded {file_path.stat().st_size} bytes")
        finally:
            if file_path and file_path.exists():
                file_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
