"""Page addresses, form labels and steps per action (recipes.json), with this computer's overrides on top"""
from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote

from linkedin_ops import store

RECIPES_PATH = Path(__file__).with_name("recipes.json")
BASE_URL_ENV = "PRO_LINKEDIN_BASE_URL"
SITE_HOSTS = ("www.linkedin.com", "linkedin.com")
LOCAL_HOSTS = ("127.0.0.1", "localhost")


# A label kept by `override` can never point a step at a destructive button, or a step before the final one at a send button
DESTRUCTIVE_WORDS = ("delete", "remove", "deactivate", "close account", "삭제", "제거", "탈퇴")
SEND_WORDS = ("post", "send", "comment", "reply", "save", "submit", "게시", "보내기", "댓글", "답글", "저장")


class RecipeError(ValueError):
    pass


def base_url() -> str:
    """LinkedIn, or a loopback fixture site for development. Any other host is refused"""
    override = os.environ.get(BASE_URL_ENV)
    if not override:
        return "https://www.linkedin.com"
    if urlsplit(override).hostname not in LOCAL_HOSTS:
        raise RecipeError(f"{BASE_URL_ENV} may only point to localhost")
    return override.rstrip("/")


def is_local_site() -> bool:
    return urlsplit(base_url()).hostname in LOCAL_HOSTS


def _overrides_path() -> Path:
    return store.work_folder() / "overrides.json"


def _shipped() -> dict:
    return json.loads(RECIPES_PATH.read_text(encoding="utf-8"))


def _expand(data: dict, name: str) -> dict:
    recipe = copy.deepcopy(data["actions"][name])
    if "same_as" in recipe:
        parent = _expand(data, recipe.pop("same_as"))
        parent.update(recipe)
        recipe = parent
    return recipe


def action_names() -> list[str]:
    return list(_shipped()["actions"])


def load(name: str) -> dict:
    data = _shipped()
    if name not in data["actions"]:
        raise RecipeError(f"unknown action {name!r}; known: {', '.join(data['actions'])}")
    recipe = _expand(data, name)
    mine = store.read_json(_overrides_path(), {}).get(name, {})
    # 이전에 저장된 주소도 다시 확인
    if is_own_address(mine.get("url", "")):
        recipe["url"] = mine["url"]
    for step in [*recipe.get("steps", []), recipe.get("final") or {}]:
        change = mine.get("steps", {}).get(step.get("id"))
        if change:
            step["names"] = change
    recipe["overridden"] = bool(mine)
    return recipe


def _check_names(step: dict | None, step_id: str, names: list[str]) -> None:
    lowered = [name.strip().lower() for name in names]
    if any(word in name for name in lowered for word in DESTRUCTIVE_WORDS):
        raise RecipeError("a label of a delete or remove control is not accepted")
    if step_id == "final" or not step or step.get("do") != "click" or step.get("without_buttons"):
        return
    kept = {name.lower() for name in step["names"]}
    if any(name in SEND_WORDS and name not in kept for name in lowered):
        raise RecipeError(f"step {step_id!r} happens before the user's approval; it cannot press a send or save button")


# 바꿔 넣을 수 있는 화면: 본인 프로필과 피드뿐 (다른 화면은 상대가 방문·읽음을 알 수 있음)
OVERRIDE_PATH_PREFIXES = ("/feed/", "/in/me/")


def is_own_address(url: str) -> bool:
    return (plain_path(url.split("?")[0]) or "").startswith(OVERRIDE_PATH_PREFIXES)


def set_override(name: str, step_id: str | None, names: list[str] | None, url: str | None, is_reset: bool) -> dict:
    """Keep a label or address that works when the site has changed; the shipped recipe stays as it is"""
    recipe = load(name)
    data = store.read_json(_overrides_path(), {})
    if is_reset:
        data.pop(name, None)
    else:
        entry = data.setdefault(name, {})
        if url:
            if not is_own_address(url):
                raise RecipeError("--url takes an address of your own profile or the feed, such as /in/me/details/honors/")
            entry["url"] = url
        if step_id:
            step_ids = [s["id"] for s in recipe.get("steps", [])] + ["final"]
            if step_id not in step_ids or not names:
                raise RecipeError(f"--step must be one of {', '.join(step_ids)} and needs --names")
            shipped = _expand(_shipped(), name).get("steps", [])
            _check_names(next((s for s in shipped if s["id"] == step_id), None), step_id, names)
            entry.setdefault("steps", {})[step_id] = names
        if not entry:
            raise RecipeError("give --url, or --step with --names, or --reset")
    store.write_json(_overrides_path(), data)
    return load(name)


def plain_path(path: str) -> str | None:
    """Path as the site will read it (decoded, lower case) for guards; None when it can be read in more than one way"""
    decoded = unquote(path)
    if re.search(r"[\x00-\x20\\%]|//|(^|/)\.{1,2}(/|$)", decoded):
        return None
    return decoded.lower()


def post_path(url: str) -> str:
    """A post address the user gave > path on the site. Only LinkedIn posts (or the fixture site)"""
    parts = urlsplit((url or "").strip())
    allowed = SITE_HOSTS if not is_local_site() else (*SITE_HOSTS, *LOCAL_HOSTS)
    if parts.hostname and parts.hostname not in allowed:
        raise RecipeError("url must be a linkedin.com post")
    if plain_path(parts.path) is None or not re.match(r"^/(feed/update/|posts/)", parts.path):
        raise RecipeError("url must be a post address (/feed/update/... or /posts/...)")
    return parts.path + (f"?{parts.query}" if parts.query else "")
