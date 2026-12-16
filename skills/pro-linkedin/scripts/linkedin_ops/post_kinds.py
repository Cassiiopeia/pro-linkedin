"""글 종류 6개: 주제 > 종류 판정, 글쓴이 성향(지난 글·좋아함·거절), 추천 1개 + 다른 후보 2개, 글감이 얇을 때 질문 1개
종류 정의는 playbook.json "kinds" 한 곳 (카테고리 목록은 따로 두지 않음). 파이썬은 판정만 하고 글과 의견은 만들지 않음"""
from __future__ import annotations

import datetime as dt

from linkedin_ops import audience

OPEN_STATUSES = ("idea", "draft", "ready")
MIN_POSTS_FOR_STYLE = 3  # 이 수 미만이면 글쓴이 성향을 말하지 않음
MOSTLY_SHARE = 0.7  # 한 종류가 이 비율 이상이면 "주로 ~만"
MAX_OTHER_CHOICES = 2
LATER_RETURN_DAYS = 14  # 미뤄 둔 글감이 이 일수 뒤에는 스스로 돌아옴
THIN_SCORE = 4.0  # backlog score 가 이보다 낮으면 올릴 만한 글감이 못 됨
LIKED_TAG = "liked-kind:"  # memory 태그: 사용자가 고른 종류
REFUSED_TAG = "refused-kind:"  # memory 태그: 사용자가 거절한 종류
SAMPLE_PAIR = {"news": "story", "story": "learned", "learned": "story", "brag": "news", "thought": "story", "belief": "story"}


def kinds() -> dict:
    return {name: data for name, data in audience.playbook()["kinds"].items() if not name.startswith("_")}


def kind_of(row: dict) -> str:
    """주제 한 건 > 종류. 해결한 문제(solved)가 있는 회고는 learned, 그 외 카테고리는 playbook 매핑"""
    if row.get("category") == "retrospective" and row.get("detail", {}).get("solved"):
        return "learned"
    for name, data in kinds().items():
        if row.get("category") in data["from_categories"]:
            return name
    return "story" if row.get("source") == "session" else "news"


def _tagged(memories: list[dict], prefix: str) -> set[str]:
    return {tag[len(prefix):] for entry in memories for tag in entry.get("tags", []) if tag.startswith(prefix)}


def writer_type(rows: list[dict], memories: list[dict]) -> dict:
    """올린 글(status posted)의 종류 분포 + 기억의 좋아함·거절. 판정이 아니라 관찰만 돌려줌"""
    counts: dict[str, int] = {}
    for row in rows:
        if row.get("status") == "posted":
            counts[kind_of(row)] = counts.get(kind_of(row), 0) + 1
    total = sum(counts.values())
    top = max(counts, key=counts.get) if counts else ""
    is_mostly_one_kind = total >= MIN_POSTS_FOR_STYLE and counts[top] / total >= MOSTLY_SHARE
    return {"posted_total": total, "counts": counts, "mostly": top if is_mostly_one_kind else "",
            "has_history": total >= MIN_POSTS_FOR_STYLE, "liked": sorted(_tagged(memories, LIKED_TAG)),
            "refused": sorted(_tagged(memories, REFUSED_TAG))}


def found_facts(row: dict) -> list[dict]:
    """주제에 이미 들어 있는 구체 사실 (질문 재료)"""
    detail = row.get("detail", {})
    facts = []
    if detail.get("release"):
        facts.append({"kind": "release", "value": str(detail["release"])})
    if detail.get("stars", 0) >= 3:
        facts.append({"kind": "stars", "value": str(detail["stars"])})
    if detail.get("site"):
        facts.append({"kind": "site", "value": str(detail["site"])})
    if detail.get("solved"):
        facts.append({"kind": "solved", "value": str(detail["solved"])})
    return facts


QUESTION_BY_FACT = {
    "release": "{project} {value} 낼 때 직접 맡은 부분이 어디였어요?",
    "solved": "{value}, 이걸 풀기 전에 가장 먼저 의심한 게 뭐였어요?",
    "stars": "{project}에 별이 {value}개 모였네요. 처음 써 준 사람이 어떤 사람이었어요?",
    "site": "{project} 사이트를 처음 열었을 때 가장 먼저 확인한 게 뭐였어요?",
}


FIRST_FACT_QUESTION_BY_KIND = {"news": "직접 맡은 부분이 뭐였어요?", "story": "어떤 때 생겼어요?", "learned": "원인이 뭐였어요?",
                               "brag": "무엇을 끝냈어요?", "thought": "그 생각이 든 장면이 있어요?", "belief": "그 생각이 든 장면이 있어요?"}


def thin_post_help(row: dict) -> dict | None:
    """얇은 글감 > 찾은 사실로 만든 구체 질문 1개. 찾은 사실이 아예 없으면 종류별 첫 질문 1개(몰라 > 나중에). 충분하면 None"""
    facts = found_facts(row)
    if row.get("score", 0) >= THIN_SCORE and facts:
        return None
    project = row.get("detail", {}).get("project") or row.get("title", "")
    for fact in sorted(facts, key=lambda f: list(QUESTION_BY_FACT).index(f["kind"])):
        return {"is_thin": True, "question": QUESTION_BY_FACT[fact["kind"]].format(project=project, value=fact["value"]),
                "based_on": fact, "offer_later": False}
    first_question = FIRST_FACT_QUESTION_BY_KIND[kind_of(row)]
    return {"is_thin": True, "question": first_question, "based_on": None, "offer_later": False,
            "if_dont_know": "아직 글로 쓰기엔 얇아요. 나중에 할 일에 두고, 더 모이면 다시 꺼낼까요?  (topics set --status later)"}


def later_items(rows: list[dict]) -> list[dict]:
    """미뤄 둔 글감 전부(지우지 않음): 미룬 이유, 부족한 것, 미룬 날, 그 뒤 새로 생긴 사실, 보관한 본문과 그림. 목록을 물으면 항상 보임"""
    return [{"id": r["id"], "title": r["title"], "kind": kind_of(r), "since": r.get("later_since", ""),
             "reason": r.get("later_reason", ""), "missing": r.get("later_missing", ""),
             "new_facts": r.get("later_new_facts", []),
             "text": r.get("later_text", ""), "image": r.get("later_image", "")} for r in rows if r.get("status") == "later"]


def returning_later(rows: list[dict], today: dt.date | None = None) -> dict | None:
    """돌아올 때가 된 미뤄 둔 글감 1개: 새 사실이 생겼거나 14일이 지남(새 사실이 먼저, 그 다음 오래된 것). 없으면 None"""
    today = today or dt.date.today()
    due = []
    for item in later_items(rows):
        days = (today - dt.date.fromisoformat(item["since"])).days if item["since"] else LATER_RETURN_DAYS
        if item["new_facts"] or days >= LATER_RETURN_DAYS:
            due.append((not item["new_facts"], -days, {**item, "days_waiting": days,
                        "why_back": "new_facts" if item["new_facts"] else "waited_long_enough"}))
    return min(due, key=lambda entry: entry[:2])[2] if due else None


def _preference(kind: str, writer: dict) -> float:
    return (2.0 if kind in writer["liked"] else 0.0) - (4.0 if kind in writer["refused"] else 0.0)


def recommend(rows: list[dict], writer: dict, today: dt.date | None = None) -> dict:
    """추천 본문 + 돌아온 미뤄 둔 글감(later_item, 한 번에 최대 1개; 첫 추천은 아님)"""
    return {**_recommend(rows, writer), "later_item": returning_later(rows, today)}


def _recommend(rows: list[dict], writer: dict) -> dict:
    """열린 주제 > 첫 추천 1개(이유 포함) + 다른 후보 최대 2개 + 올리지 않는 게 나은 것.
    성향이 한 종류에 몰려 있으면 같은 사실을 다른 종류로 풀 선택지를 함께 줌. 기록이 없으면 두 종류 견본을 고르게 함"""
    open_rows = [r for r in rows if r.get("status") in OPEN_STATUSES]
    skip = [{"id": r["id"], "title": r["title"], "why": "회사 소속 작업이라 이 저장소의 허락 없이는 올리지 않아요"}
            for r in open_rows if r.get("is_company")]
    skip += [{"id": r["id"], "title": r["title"], "why": "아직 글로 쓰기엔 작아요"}
             for r in open_rows if not r.get("is_company") and r.get("score", 0) < THIN_SCORE and not found_facts(r)]
    skipped_ids = {s["id"] for s in skip}
    scored = sorted(((r.get("score", 0) + _preference(kind_of(r), writer), r) for r in open_rows if r["id"] not in skipped_ids),
                    key=lambda pair: -pair[0])
    candidates = [r for value, r in scored if kind_of(r) not in writer["refused"]]
    if not candidates:
        return {"first": None, "others": [], "skip": skip, "sample_kinds": None, "writer": writer,
                "summary": "nothing worth posting right now" if open_rows else "no open topics"}
    first, others = candidates[0], []
    for row in candidates[1:]:
        if len(others) < MAX_OTHER_CHOICES and row["id"] != first["id"]:
            others.append({"id": row["id"], "title": row["title"], "kind": kind_of(row)})
    first_kind = kind_of(first)
    reason = f"점수 {first.get('score', 0)}" + (" · 지난번에 고르신 종류" if first_kind in writer["liked"] else "")
    alternative = SAMPLE_PAIR[first_kind]
    is_always_same_kind = writer["mostly"] == first_kind
    return {"first": {"id": first["id"], "title": first["title"], "kind": first_kind, "label": kinds()[first_kind]["label"],
                      "reason": reason, "is_same_kind_as_usual": is_always_same_kind},
            "others": others, "skip": skip, "writer": writer,
            "sample_kinds": [first_kind, alternative] if (not writer["has_history"] and not writer["liked"]) or is_always_same_kind else None,
            "thin": thin_post_help(first),
            "summary": f"first: {first['title']} ({first_kind})"}
