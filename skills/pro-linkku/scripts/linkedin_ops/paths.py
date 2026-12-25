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
    return former if former.is_dir() and not folder.is_dir() else folder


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
