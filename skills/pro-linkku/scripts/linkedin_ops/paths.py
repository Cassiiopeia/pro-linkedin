"""Every folder pro-linkku uses, under one home: ~/.pro-linkku (PRO_LINKKU_HOME overrides it)"""
from __future__ import annotations

import contextlib
import functools
import itertools
import os
import sqlite3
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
    return _choose(Path.home() / FOLDER_NAME, Path.home() / FORMER_FOLDER_NAME)


@functools.lru_cache(maxsize=None)  # 한 명령 안에서는 같은 폴더
def _choose(folder: Path, former: Path) -> Path:
    if not former.is_dir():
        return folder
    if not folder.is_dir():
        return former
    # 새 폴더에 사람의 것이 하나도 없다고 분명할 때만 예전 폴더. 애매하면 0.20.0 처럼 새 폴더
    return former if not _holds_data(folder) and _holds_data(former) else folder


# 도구가 스스로 남기는 것 (보안 점검의 멈춤 기록은 여기에 넣지 않음: 있으면 폴더를 바꾸지 않음)
OWN_FOLDERS = ("venv", "work/log", "work/shots", "work/github-cache")
OWN_FILES = ("work/page-loads.json", "work/action.lock", "work/signin_resends", "work/store-probe-cache.json")


def _holds_data(folder: Path) -> bool:
    """Anything of the person's, or a sign-in that cannot be ruled out without opening Chrome"""
    for place, folders, files in os.walk(folder):
        inside = Path(place).relative_to(folder).as_posix()
        if inside == "work/browser":
            if any(_may_be_signed_in(Path(place) / name) for name in folders):
                return True
            folders.clear()  # 창의 상태 파일 (<profile>.json, .used, .watch)
            continue
        folders[:] = [name for name in folders if (Path(inside) / name).as_posix() not in OWN_FOLDERS]
        if any((Path(inside) / name).as_posix() not in OWN_FILES for name in files):
            return True
    return False


def _may_be_signed_in(profile: Path) -> bool:
    """False only when the window holds nothing, or its cookie list reads and has no LinkedIn sign-in"""
    if not any(path.is_file() for path in profile.rglob("*")):
        return False
    lists = [path for pattern in ("*/Network/Cookies", "*/Cookies") for path in profile.glob(pattern)]
    if not lists:
        return True
    for path in lists:
        try:  # 이름만 봄, 값은 읽지 않음
            with contextlib.closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0)) as database:
                if database.execute("select 1 from cookies where name = 'li_at' and host_key like '%linkedin.com'").fetchone():
                    return True
        except (sqlite3.Error, OSError):  # 창이 열려 있어 잠김, 깨짐
            return True
    return False


def home_note() -> str | None:
    """One line when both folders are there and something of the person's is in the one not used
    (or the older one is used); nothing is ever moved or deleted"""
    folder, former = Path.home() / FOLDER_NAME, Path.home() / FORMER_FOLDER_NAME
    if os.environ.get("PRO_LINKKU_HOME") or not (folder.is_dir() and former.is_dir() and _holds_data(former)):
        return None
    if home() == former:
        return (f"using the older folder {former}: {folder} holds nothing of yours yet; "
                f"to use it instead, set PRO_LINKKU_HOME={folder}")
    return (f"two folders hold data: {folder} is used, {former} is not; to use the older one, set PRO_LINKKU_HOME={former}; "
            "tell the person, nothing was moved or deleted")


def keep_former(path: Path) -> None:
    """A dated copy of a file that is about to be written again (the date is when the old one was made).
    An existing copy is never replaced; the same content is not copied twice"""
    if not path.is_file():
        return
    made = time.strftime("%Y%m%d-%H%M%S", time.localtime(path.stat().st_mtime))
    content = path.read_bytes()
    for number in itertools.count(1):
        copy = path.with_name(f"{path.stem}-{made}{'' if number == 1 else f'-{number}'}{path.suffix}")
        try:
            with open(copy, "xb") as stream:
                stream.write(content)
        except FileExistsError:
            if copy.read_bytes() == content:
                return
            continue
        copy.chmod(0o600)
        return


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
