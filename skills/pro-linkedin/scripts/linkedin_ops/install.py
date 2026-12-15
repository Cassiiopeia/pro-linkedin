"""First-run environment and small maintenance commands"""
from __future__ import annotations

import subprocess
import sys
import venv

from linkedin_ops import paths

PACKAGES = ["playwright>=1.40", "keyring>=24", "Pillow>=10"]


def command(args) -> dict:
    target = paths.venv_python()
    if not target.exists():
        venv.create(target.parent.parent, with_pip=True)
    done = subprocess.run([str(target), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *PACKAGES],
                          capture_output=True, text=True, errors="replace", timeout=900)
    if done.returncode:
        return {"ok": False, "code": "setup_failed", "error": done.stderr.strip().splitlines()[-1][:300]}
    return {"summary": "installed", "python": str(target), "running": sys.version.split()[0],
            "cli": paths.cli_command(), "next": f"{paths.cli_command()} doctor"}


def reset_signin(args) -> dict:
    paths.work_dir("signin_failed").unlink(missing_ok=True)
    return {"summary": "the next login may sign in automatically again", "next": "login"}
