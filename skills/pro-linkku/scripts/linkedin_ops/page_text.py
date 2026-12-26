"""Headline and About on an open page, for a session that enters several things: fill > check the old text > Save > read back"""
from __future__ import annotations


def _lines(text: str) -> str:
    """NBSP와 줄 끝 공백, 처음과 끝의 빈 줄만 무시 (문단 사이 빈 줄은 내용)"""
    return "\n".join(line.rstrip() for line in (text or "").replace("\r\n", "\n").replace("\xa0", " ").split("\n")).strip("\n")


def enter_profile_text(page, plan: dict) -> dict:
    """plan: text_entry.plan(). The caller has checked the account and holds the yes. Never raises a StepFailed
    ok + pressed False: already there. pressed True with ok False: the result is not proven, do not send again"""
    name = next(iter(plan["values"]))
    try:
        filled = fill(page, plan)
        current = filled["before"].get(name, "")
        if _lines(current) == _lines(plan["values"][name]):
            return {"ok": True, "code": "already_there", "pressed": False, "before": current}
        if name in plan["known"] and _lines(current) != _lines(plan["known"][name]):  # (저장 전) 미리보기 뒤에 바뀜
            return {"ok": False, "code": "changed_since_preview", "pressed": False, "before": current}
        if plan.get("is_box_named") and name not in plan["known"] and _lines(current):  # (사람이 못 본 글은 덮어쓰지 않음)
            return {"ok": False, "code": "old_text_needed", "pressed": False, "before": current, "shown_value": current,
                    "error": f"the named box holds text the person has not seen; nothing was saved as the {name}"}
        if plan.get("before_press"):  # (누르기 직전에 진행 상태를 남김)
            plan["before_press"]()
        done = submit(page, {**plan, "filled_path": filled["url_path"]})
    except StepFailed as failure:
        return {"ok": False, "code": failure.code, "error": str(failure), "pressed": False, **failure.details}
    is_proven = bool(done.get("confirmed"))
    return {"ok": is_proven, "code": "ok" if is_proven else "result_unknown", "pressed": True, "before": current}
