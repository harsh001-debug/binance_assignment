from __future__ import annotations

import os
from pathlib import Path

from trading_bot.bot.validators import ValidationError


def load_env_file(path: str = ".env") -> None:
    """Load simple KEY=value pairs without adding an external dependency."""
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get_credentials() -> tuple[str, str]:
    load_env_file()
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    if not api_key or not api_secret:
        raise ValidationError(
            "Missing credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables."
        )
    return api_key, api_secret
