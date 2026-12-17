"""form remove: one entry out of a section, named by its exact title, after its own yes"""
from __future__ import annotations

import hashlib
import json

from linkedin_ops import form_session, history, realtest, recipes, store


def remove(name: str, title: str | None, confirm: str | None) -> dict:
    """form remove: the code first (nothing is opened), then the same command with --confirm deletes this one entry"""
    recipe = form_session.sections()["sections"].get(name, {})
    if not recipe.get("list"):
        raise store.SettingError("form remove works for sections with a list of entries")
    if not title:
        raise store.SettingError("form remove needs --entry with the entry's exact title")
    code = hashlib.sha256(json.dumps([store.settings()["expected_account"], "remove", name, title], ensure_ascii=False).encode()).hexdigest()[:form_session.CODE_LENGTH]
    if confirm != code:
        return {"code": "confirm_mismatch" if confirm else "ok", "ok": not confirm, "confirm_code": code, "summary": f"would delete {title!r}; nothing is opened",
                "next": f"after a yes for exactly this entry: the same command with --confirm {code}"}
    refused = realtest.refusal_for({"action": f"form-remove-{name}", "values": {}}) or history.pacing_refusal(store.settings(), recipes.is_local_site())
    if refused:
        return refused
    pressed = []
    session = {"id": f"remove-{code}", "section": name}
    result = form_session.run_plan(form_session.engine_plan(session, "form-remove", title=title, before_press=lambda: pressed.append(True),
                                                            list_way=form_session.ways().get(name, {}).get("list_way")))
    form_session.log(session, "remove", result)
    form_session.learn(name, list_way=result.get("list_way"))
    if pressed and not recipes.is_local_site():
        history.record_submit()
    if not result.get("pressed"):
        return {**result, "ok": False}
    if not result["is_read_back"]:
        return {"ok": False, "code": "result_unknown", "error": "delete was pressed but the entry still shows", "next": f"form open {name} shows what is there now"}
    return {"summary": f"{title!r} is gone from the list", "page_loads": result.get("page_loads", 0), "next": "tell the user it is taken out"}
