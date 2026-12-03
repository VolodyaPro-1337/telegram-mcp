import json
from pathlib import Path

from telethon import TelegramClient

ROOT = Path(__file__).parent
CONFIG = ROOT / "config.json"
SESSION = ROOT / "tg"  # telethon сам допишет .session


def load_config():
    if not CONFIG.exists():
        return None
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def make_client():
    cfg = load_config()
    if not cfg:
        raise RuntimeError("Нет config.json — сначала запусти login.py")
    return TelegramClient(str(SESSION), int(cfg["api_id"]), cfg["api_hash"])
