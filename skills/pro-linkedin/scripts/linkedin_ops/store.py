"""Files pro-linkedin keeps outside the repo: settings (config.json `linkedin` section), local records and the lock"""
from __future__ import annotations

from urllib.parse import unquote
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

from linkedin_ops import paths

# key > (default, lowest, highest); pacing limits are clamped so they cannot be switched off
NUMBER_SETTINGS = {"min_gap_seconds": (120, 60, 3600), "daily_limit": (10, 1, 25)}
TEXT_SETTINGS = {"browser_profile": "default", "signin_method": "manual", "credential": "", "github_credential": "",
                 "post_visibility": "connections", "post_comments": "connections",
                 "expected_account": ""}  # address name of the member that writes go to (/in/<name>/)
CHOICES = {"signin_method": ("manual", "google", "password"), "post_visibility": ("anyone", "connections"),
           "post_comments": ("anyone", "connections", "off")}
BOOL_SETTINGS = {"headed": True, "audience": False}
LOCK_STALE_SECONDS = 600
LOCK_WAIT_SECONDS = 5


class SettingError(ValueError):
    pass


def work_folder() -> Path:
    folder = paths.work_dir()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return default


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _read_config() -> dict:
    """An unreadable config raises: writing over it would drop other skills' settings and tokens"""
    try:
        data = read_json(paths.config_file(), {})
    except (ValueError, OSError) as error:
        raise SettingError(f"config.json cannot be read: {error}") from error
    if not isinstance(data, dict):
        raise SettingError("config.json is not a JSON object")
    return data


def settings() -> dict:
    section = _read_config()
    values = {}
    for key, (default, low, high) in NUMBER_SETTINGS.items():
        raw = section.get(key, default)
        values[key] = min(high, max(low, raw)) if isinstance(raw, int) and not isinstance(raw, bool) else default
    for key, default in TEXT_SETTINGS.items():
        values[key] = section.get(key) if isinstance(section.get(key), str) and section.get(key) else default
    for key, default in BOOL_SETTINGS.items():
        values[key] = section.get(key) if isinstance(section.get(key), bool) else default
    return values


def is_signin_chosen() -> bool:
    """False until the user said how to sign in; the default is only a placeholder"""
    return "signin_method" in _read_config()


def known_accounts() -> list[str]:
    """Names of stored sign-ins (never the address or password)"""
    names = _read_config().get("accounts", [])
    return [name for name in names if isinstance(name, str)] if isinstance(names, list) else []


def remember_account(name: str, is_removed: bool = False) -> None:
    data = _read_config()
    names = [known for known in known_accounts() if known != name]
    data["accounts"] = names if is_removed else [*names, name]
    save_config(data)


def parse_setting(key: str, raw: str):
    if key in NUMBER_SETTINGS:
        _, low, high = NUMBER_SETTINGS[key]
        if not raw.isdigit() or not low <= int(raw) <= high:
            raise SettingError(f"{key} must be a whole number from {low} to {high}")
        return int(raw)
    if key in BOOL_SETTINGS:
        words = {"true": True, "on": True, "false": False, "off": False}
        if raw.lower() not in words:
            raise SettingError(f"{key} must be on or off")
        return words[raw.lower()]
    if key in CHOICES and raw not in CHOICES[key]:
        raise SettingError(f"{key} must be one of {', '.join(CHOICES[key])}")
    if key in TEXT_SETTINGS:
        raw = unquote(raw)
        if not raw.replace("-", "").replace("_", "").isalnum():
            raise SettingError(f"{key} takes letters, digits, - and _")
        return raw
    known = sorted([*NUMBER_SETTINGS, *TEXT_SETTINGS, *BOOL_SETTINGS])
    raise SettingError(f"unknown setting {key!r}; known: {', '.join(known)}")


def save_config(data: dict) -> None:
    """The previous file is kept beside the new one (five backups)"""
    path = paths.config_file()
    if path.exists():
        backup = path.with_name(f"config.json.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        backup.write_bytes(path.read_bytes())
        for old in sorted(path.parent.glob("config.json.bak-*"))[:-5]:
            old.unlink()
    write_json(path, data)


def change_setting(key: str, raw: str | None) -> dict:
    """Set (raw) or remove (None) one setting; everything else in the file is kept"""
    data = _read_config()
    if raw is None:
        data.pop(key, None)
    else:
        data[key] = parse_setting(key, raw)
    save_config(data)
    return settings()


@contextmanager
def single_action_lock():
    """One browser action at a time on this computer. Waits a little for the one before, then raises BusyError"""
    path = work_folder() / "action.lock"
    try:
        if time.time() - path.stat().st_mtime > LOCK_STALE_SECONDS:
            path.unlink()
    except FileNotFoundError:
        pass
    deadline = time.time() + LOCK_WAIT_SECONDS
    while True:
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError as error:
            if time.time() > deadline:
                raise BusyError("another pro-linkedin action is running") from error
            time.sleep(0.2)
    try:
        os.close(descriptor)
        yield
    finally:
        path.unlink(missing_ok=True)


def keep_action_lock() -> None:
    """A long action is still alive: its lock does not grow stale"""
    path = work_folder() / "action.lock"
    if path.exists():
        os.utime(path)


class BusyError(RuntimeError):
    pass
