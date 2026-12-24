"""The plan page_text.enter_profile_text() takes: one headline or About change, with the text the user saw as current"""
from __future__ import annotations

from linkedin_ops import drafts, recipes

ACTIONS = ("headline-edit", "about-edit")


def plan(action: str, value: str, before: str | None) -> dict:
    """action, new text, old text (None: not read) > engine plan; the value is checked like any draft"""
    if action not in ACTIONS:
        raise ValueError(f"not a profile text action: {action}")
    name = action.removesuffix("-edit")
    draft = drafts.build(action, {name: value})
    drafts.discard(draft["id"])
    recipe = recipes.load(action)
    return {"base": recipes.base_url(), "url": draft["url"], "steps": recipe["steps"], "final": recipe["final"],
            "success": recipe["success"], "not_kept": recipe.get("not_kept", []), "editor_param": None,
            "values": draft["values"], "known": {} if before is None else {name: before},
            "image": None, "image_hash": None, "screenshot": None, "mask_words": None, "stamp": draft["id"]}
