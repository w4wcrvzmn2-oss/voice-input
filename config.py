import os
import json
from copy import deepcopy

_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "VoiceInput")
_FILE = os.path.join(_DIR, "config.json")

_BUILTIN_PROFILES = [
    {"name": "Русский текст", "model_size": "medium", "language": "ru",
     "mode": "toggle", "hotkey": "ctrl+alt+r", "ptt_key": "f9", "builtin": True},
    {"name": "English",       "model_size": "medium", "language": "en",
     "mode": "toggle", "hotkey": "ctrl+alt+r", "ptt_key": "f9", "builtin": True},
    {"name": "Код",           "model_size": "small",  "language": "ru",
     "mode": "ptt",    "hotkey": "ctrl+alt+r", "ptt_key": "f9", "builtin": True},
]

_DEFAULTS = {
    "active_profile": "Русский текст",
    "profiles": _BUILTIN_PROFILES,
    "sound_enabled": True,
    "first_run": True,
}


def load() -> dict:
    if os.path.exists(_FILE):
        try:
            with open(_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                result = deepcopy(_DEFAULTS)
                result.update(saved)
                return result
        except Exception:
            pass
    return deepcopy(_DEFAULTS)


def save(data: dict):
    os.makedirs(_DIR, exist_ok=True)
    with open(_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def active_profile(data: dict | None = None) -> dict:
    d = data or cfg
    name = d["active_profile"]
    for p in d["profiles"]:
        if p["name"] == name:
            return p
    return d["profiles"][0]


cfg = load()
