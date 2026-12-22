"""form remove: one entry out of a section, named by its exact title, after its own yes"""
from __future__ import annotations

import hashlib
import json
import secrets
import time

from linkedin_ops import form_session, history, realtest, recipes, start, store


def _pending_path():
    return form_session.paths.work_dir("form", "remove-pending.json")


def remove(name: str, title: str | None, confirm: str | None) -> dict:
    """form remove: the code first (nothing is opened), then the same command with --confirm deletes this one entry"""
    recipe = form_session.sections()["sections"].get(name, {})
    if not recipe.get("list"):
        raise store.SettingError("form remove works for sections with a list of entries")
    if not title:
        raise store.SettingError("form remove needs --entry with the entry's exact title")
    # 확인 코드는 한 번만, 24시간만 (같은 코드로 두 번 지우지 않음)
    target = [store.settings()["expected_account"], name, title]
    pending = store.read_json(_pending_path(), {})
    is_current = pending.get("target") == target and time.time() - pending.get("made_at", 0) <= form_session.SESSION_VALID_SECONDS
    if not confirm or not is_current or confirm != pending.get("code"):
        code = hashlib.sha256(json.dumps([*target, secrets.token_hex(8)], ensure_ascii=False).encode()).hexdigest()[:form_session.CODE_LENGTH]
        _pending_path().parent.mkdir(parents=True, exist_ok=True)
        store.write_json(_pending_path(), {"target": target, "code": code, "made_at": time.time()})
        return {"code": "confirm_mismatch" if confirm else "ok", "ok": not confirm, "confirm_code": code, "summary": f"would delete {title!r}; nothing is opened",
                "next": f"after a yes for exactly this entry: the same command with --confirm {code}"}
    refused = realtest.refusal_for({"action": f"form-remove-{name}", "values": {}}) or history.pacing_refusal(store.settings(), recipes.is_local_site())
    if refused:
        return refused
    pressed = []
    session = {"id": f"remove-{confirm}", "section": name}
    result = form_session.run_plan(form_session.engine_plan(session, "form-remove", title=title, before_press=lambda: (pressed.append(True), _pending_path().unlink(missing_ok=True)),
                                                            list_way=form_session.ways().get(name, {}).get("list_way")))
    form_session.log(session, "remove", result)
    form_session.learn(name, list_way=result.get("list_way"))
    if pressed and not recipes.is_local_site():
        history.record_submit()
    if not result.get("pressed"):
        return {**result, "ok": False}
    if not result["is_read_back"]:
        return {"ok": False, "code": "result_unknown", "error": "delete was pressed but the entry still shows", "next": f"form open {name} shows what is there now"}
    start.update_entries([{"section": name, "values": {recipe.get("main_role", "title"): title}}], is_removed=True)
    return {"summary": f"{title!r} is gone from the list", "page_loads": result.get("page_loads", 0), "next": "tell the user it is taken out"}
