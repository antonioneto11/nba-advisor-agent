"""Tiny .env loader — pure stdlib, no python-dotenv dependency.

Reads KEY=VALUE lines from a .env file and sets them in os.environ *without*
overriding variables already set in the real environment (so an explicit
`export` always wins). Quotes and `#` comments are handled; malformed lines are
skipped silently. Safe to call when no .env exists.
"""

from __future__ import annotations

import os


def load_env(path: str = ".env") -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
