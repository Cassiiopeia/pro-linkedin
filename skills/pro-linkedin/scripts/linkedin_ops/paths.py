"""Every folder pro-linkedin uses, under one home: ~/.pro-linkedin (PRO_LINKEDIN_HOME overrides it)"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path


def home() -> Path:
    return Path(os.environ.get("PRO_LINKEDIN_HOME") or Path.home() / ".pro-linkedin")


def config_file() -> Path:
    return home() / "config" / "config.json"


def work_dir(*parts: str) -> Path:
    return home().joinpath("work", *parts)


def venv_python() -> Path:
    return home() / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def temp_dir(*parts: str) -> Path:
    folder = Path(tempfile.gettempdir()).joinpath("pro-linkedin", *parts)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def cli_command() -> str:
    """The command to paste into a terminal for this install (no `pro-linkedin` is on PATH after `npx skills add`)"""
    installed_command = os.environ.get("PRO_LINKEDIN_COMMAND")
    if installed_command:
        return installed_command
    script = Path(__file__).resolve().parents[1] / "linkedin_cli.py"
    return f'{"python" if os.name == "nt" else "python3"} "{script}"'
