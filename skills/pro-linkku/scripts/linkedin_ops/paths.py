"""Every folder pro-linkku uses, under one home: ~/.pro-linkku (PRO_LINKKU_HOME overrides it)"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path


FOLDER_NAME = ".pro-linkku"
FORMER_FOLDER_NAME = ".pro-linkedin"
SHOT_KEEP_SECONDS = 24 * 3600


def home() -> Path:
    """예전 폴더만 있으면 그대로 씀 (로그인 창과 venv 는 옮기면 깨짐)"""
    chosen = os.environ.get("PRO_LINKKU_HOME")
    if chosen:
        return Path(chosen)
    folder, former = Path.home() / FOLDER_NAME, Path.home() / FORMER_FOLDER_NAME
    if not former.is_dir():
        return folder
    if not folder.is_dir():
        return former
    # 새 폴더가 비어 있으면(로그인 창도 설정도 없음) 데이터가 있는 예전 폴더를 그대로 씀
    return former if _holds_data(former) and not _holds_data(folder) else folder


def _holds_data(folder: Path) -> bool:
    """A sign-in window or settings"""
    return (folder / "config" / "config.json").is_file() or any((folder / "work" / "browser").glob("*/*"))


def home_note() -> str | None:
    """One line when both folders are there and the older one holds data; nothing is ever moved or deleted"""
    folder, former = Path.home() / FOLDER_NAME, Path.home() / FORMER_FOLDER_NAME
    if os.environ.get("PRO_LINKKU_HOME") or not (folder.is_dir() and former.is_dir() and _holds_data(former)):
        return None
    if not _holds_data(folder):
        return f"using the older folder {former}: {folder} has no sign-in and no settings"
    return f"two folders hold data: {folder} is used, {former} is not; tell the person, nothing was moved or deleted"


def keep_former(path: Path) -> None:
    """A dated copy of a file that is about to be written again (the date is when the old one was made)"""
    if path.is_file():
        made = time.strftime("%Y%m%d-%H%M%S", time.localtime(path.stat().st_mtime))
        copy = path.with_name(f"{path.stem}-{made}{path.suffix}")
        copy.write_bytes(path.read_bytes())
        copy.chmod(0o600)


def config_file() -> Path:
    return home() / "config" / "config.json"


def work_dir(*parts: str) -> Path:
    return home().joinpath("work", *parts)


def venv_python() -> Path:
    return home() / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def shots_dir() -> Path:
    """Pictures of the window: under the user's own home, for the owner only (Windows: the profile folder's
    permissions), removed after a day. The former place in the temporary folder is emptied by the same rule"""
    folder = work_dir("shots")
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    for place in (folder, Path(tempfile.gettempdir()) / "pro-linkku" / "shots"):
        for old in place.glob("*.png"):
            try:
                if time.time() - old.stat().st_mtime > SHOT_KEEP_SECONDS:
                    old.unlink()
            except OSError:  # 다른 사용자의 파일, 열려 있는 파일
                pass
    return folder


def cli_command() -> str:
    """The command to paste into a terminal for this install (no `pro-linkku` is on PATH after `npx skills add`)"""
    installed_command = os.environ.get("PRO_LINKKU_COMMAND")
    if installed_command:
        return installed_command
    script = Path(__file__).resolve().parents[1] / "linkedin_cli.py"
    return f'{"python" if os.name == "nt" else "python3"} "{script}"'
