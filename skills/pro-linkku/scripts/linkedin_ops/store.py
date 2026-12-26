"""Files pro-linkku keeps outside the repo: settings (config.json `linkedin` section), local records and the lock"""
from __future__ import annotations

from urllib.parse import unquote
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

from linkedin_ops import limits, paths

LOCK_POLL_SECONDS = 0.2  # 잠금 다시 확인 간격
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
    states, _ = limits.read(section)
    values = {name: limits.number(limits.TABLE[name], state["value"]) for name, state in states.items()}
    values["gap_range"] = list(limits.bounds(limits.TABLE["min_gap_seconds"], states["min_gap_seconds"]["value"]))
    for key, default in TEXT_SETTINGS.items():
        values[key] = section.get(key) if isinstance(section.get(key), str) and section.get(key) else default
    for key, default in BOOL_SETTINGS.items():
        values[key] = section.get(key) if isinstance(section.get(key), bool) else default
    return values


def limit_states() -> tuple[dict, list[str]]:
    """Every limit as it holds now, and what is wrong in config.json"""
    data = _read_config()
    path = paths.config_file()
    return limits.read(data, path.read_text(encoding="utf-8-sig") if path.is_file() else "")


def limit_value(name: str) -> int:
    return limits.number(limits.TABLE[name], limit_states()[0][name]["value"])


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
    if key in limits.TABLE:
        try:
            return limits.normalize(limits.TABLE[key], raw)
        except ValueError as error:
            raise SettingError(f"{key} {error}") from error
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
    known = sorted([*limits.TABLE, *TEXT_SETTINGS, *BOOL_SETTINGS])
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


def change_setting(key: str, raw: str | None, until: str | None = None) -> dict:
    """Set (raw) or remove (None) one setting; everything else in the file is kept
    until: a limit holds this long, then the value before comes back by itself"""
    data = _read_config()
    if key in limits.TABLE:
        _change_limit(data, key, raw, until)
    elif until:
        raise SettingError(f"--until works with limits only: {', '.join(limits.TABLE)}")
    elif raw is None:
        data.pop(key, None)
    else:
        data[key] = parse_setting(key, raw)
    save_config(data)
    return settings()


def _change_limit(data: dict, key: str, raw: str | None, until: str | None) -> None:
    """Write into `limits`; the older top-level key moves there"""
    section = data.get(limits.SECTION, {})
    if not isinstance(section, dict):
        raise SettingError(f"config.json {limits.SECTION} must be an object; fix the file first")
    before = limits.permanent(limits.stored(data, key))
    data.pop(key, None)
    if raw is None:
        section.pop(key, None)
    else:
        value = parse_setting(key, raw)
        if until:
            try:
                entry = {"value": value, "until": limits.parse_until(until)}
            except ValueError as error:
                raise SettingError(str(error)) from error
            section[key] = entry if before is None else {**entry, "before": before}
        else:
            section[key] = value
    if section:
        data[limits.SECTION] = section
    else:
        data.pop(limits.SECTION, None)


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
                raise BusyError("another pro-linkku action is running") from error
            time.sleep(LOCK_POLL_SECONDS)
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
