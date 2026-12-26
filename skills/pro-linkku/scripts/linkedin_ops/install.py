"""First-run environment and small maintenance commands"""
from __future__ import annotations

import subprocess
import sys
import venv
from importlib.util import find_spec

from linkedin_ops import paths, system

INSTALL_TIMEOUT_SECONDS = 900  # 설치 명령 상한 (내려받기 포함)
PACKAGES = ["playwright>=1.40", "keyring>=24", "Pillow>=10"]
MODULES = ("playwright", "keyring", "PIL", *system.base_extra_modules())  # 설치할 것을 불러오는 이름


def missing_modules() -> list[str]:
    return [name for name in MODULES if find_spec(name) is None]


def _is_installed(target) -> bool:
    return target.exists() and not subprocess.run([str(target), "-c", f"import {', '.join(MODULES)}"], capture_output=True).returncode


def _pip(target, *arguments: str) -> str | None:
    """None when it worked, else the last line of what pip said"""
    done = subprocess.run([str(target), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *arguments],
                          capture_output=True, text=True, errors="replace", timeout=INSTALL_TIMEOUT_SECONDS)
    return (done.stderr.strip().splitlines() or ["pip failed"])[-1][:300] if done.returncode else None


def _install_pinned(target, requirements: list) -> str | None:
    """Exactly these versions; a file whose hash differs is refused"""
    if not requirements:
        return None
    listed = target.parent.parent / "pinned.txt"
    listed.write_text("".join(f"{name}{''.join(f' --hash=sha256:{digest}' for digest in hashes)}\n" for name, hashes in requirements),
                      encoding="utf-8")
    return _pip(target, "--no-deps", "--require-hashes", "-r", str(listed))


def _names(requirements: list) -> list[str]:
    return [name for name, _ in requirements]


def heic_question(photo: str | None) -> dict:
    """What, why and how large, before anything is downloaded"""
    name = system.HEIC_REQUIREMENT[0]
    return {"ok": False, "code": "needs_confirmation", "error": f"{photo} is a HEIC photo; nothing was stored" if photo else "nothing was installed",
            "installs": [name], "size": system.HEIC_SIZE,
            "ask_user": f"This computer needs one more package to read iPhone HEIC photos: {name} (with {system.HEIC_PILLOW}), "
                        f"{system.HEIC_SIZE}. Its Windows files are under GPLv2. May I install it? Or send the photo as JPG.",
            "next": "ask the user this in their language; after their yes: setup --heic --yes, then the same command again; "
                    "after a no: ask for a JPG (iPhone: Settings > Camera > Formats > Most Compatible)"}


def heic_command(args, target) -> dict:
    if not system.can_install_heic():
        return {"ok": False, "code": "not_needed", "error": "macOS converts HEIC by itself; on Windows this needs Python 3.11 or newer"}
    if not target.exists():
        return {"ok": False, "code": "setup_needed", "error": "run setup first", "next": "setup"}
    if not args.yes:
        return heic_question(None)
    failed = _pip(target, system.HEIC_PILLOW) or _install_pinned(target, [system.HEIC_REQUIREMENT])
    if failed:
        return {"ok": False, "code": "setup_failed", "error": failed}
    return {"summary": "installed; HEIC photos can be used now", "next": "the same command again"}


def command(args) -> dict:
    target = paths.venv_python()
    folder = target.parent.parent
    if args.heic:
        return heic_command(args, target)
    if _is_installed(target):
        return {"summary": "already installed; nothing was downloaded", "python": str(target),
                "cli": paths.cli_command(), "next": f"{paths.cli_command()} doctor"}
    if not args.yes:
        names = PACKAGES + _names(system.base_extras())
        return {"ok": False, "code": "needs_confirmation", "installs": names, "into": str(folder),
                "undo": f"delete the folder {folder}",
                "ask_user": f"May I download {', '.join(names)} from the Python package index into {folder}? "
                            "Deleting that folder removes them.",
                "next": "ask the user this in their language; only after their yes: setup --yes"}
    if not target.exists():
        venv.create(folder, with_pip=True)
    failed = _pip(target, *PACKAGES) or _install_pinned(target, system.base_extras())
    if failed:
        return {"ok": False, "code": "setup_failed", "error": failed}
    return {"summary": "installed", "python": str(target), "running": sys.version.split()[0],
            "cli": paths.cli_command(), "next": f"{paths.cli_command()} doctor"}


def reset_signin(args) -> dict:
    paths.work_dir("signin_failed").unlink(missing_ok=True)
    return {"summary": "the next login may sign in automatically again", "next": "login"}
