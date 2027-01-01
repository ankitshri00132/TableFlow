"""Create local-only environment configuration once, without exposing credentials."""

from pathlib import Path
from secrets import token_hex

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    # Replace the longer placeholder first, including its occurrence in the test URL.
    content = template.replace("replace-with-a-different-local-password", token_hex(24))
    content = content.replace("replace-with-a-local-password", token_hex(24))
    try:
        with (ROOT / ".env").open("x", encoding="utf-8") as output:
            output.write(content)
    except FileExistsError:
        raise SystemExit(".env already exists; left unchanged.") from None
    print("Created ignored .env with random local database credentials.")


if __name__ == "__main__":
    main()
