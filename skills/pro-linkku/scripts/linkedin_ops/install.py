"""First-run environment and small maintenance commands"""
from __future__ import annotations

import subprocess
import sys
import venv
from importlib.util import find_spec

from linkedin_ops import paths

INSTALL_TIMEOUT_SECONDS = 900  # 설치 명령 상한 (내려받기 포함)
PACKAGES = ["playwright>=1.40", "keyring>=24", "Pillow>=10"]
MODULES = ("playwright", "keyring", "PIL")  # PACKAGES 를 불러오는 이름


def missing_modules() -> list[str]:
    return [name for name in MODULES if find_spec(name) is None]


def _is_installed(target) -> bool:
    return target.exists() and not subprocess.run([str(target), "-c", f"import {', '.join(MODULES)}"], capture_output=True).returncode


def command(args) -> dict:
    target = paths.venv_python()
    folder = target.parent.parent
    if _is_installed(target):
        return {"summary": "already installed; nothing was downloaded", "python": str(target),
                "cli": paths.cli_command(), "next": f"{paths.cli_command()} doctor"}
    if not args.yes:
        return {"ok": False, "code": "needs_confirmation", "installs": PACKAGES, "into": str(folder),
                "undo": f"delete the folder {folder}",
                "ask_user": f"May I download {', '.join(PACKAGES)} from the Python package index into {folder}? "
                            "Deleting that folder removes them.",
                "next": "ask the user this in their language; only after their yes: setup --yes"}
    if not target.exists():
        venv.create(folder, with_pip=True)
    done = subprocess.run([str(target), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *PACKAGES],
                          capture_output=True, text=True, errors="replace", timeout=INSTALL_TIMEOUT_SECONDS)
    if done.returncode:
        return {"ok": False, "code": "setup_failed", "error": done.stderr.strip().splitlines()[-1][:300]}
    return {"summary": "installed", "python": str(target), "running": sys.version.split()[0],
            "cli": paths.cli_command(), "next": f"{paths.cli_command()} doctor"}


def reset_signin(args) -> dict:
    paths.work_dir("signin_failed").unlink(missing_ok=True)
    return {"summary": "the next login may sign in automatically again", "next": "login"}
