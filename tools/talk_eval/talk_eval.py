"""대화 점검: 가상 사람 6명 x 점검 6개. prepare = 사람별 홈과 에이전트 지시문 만들기, check = 대화록을 스크립트로 점검해 표로 냄
릴리스 전에만 돌림(커밋마다 아님). 스크립트가 못 보는 항목은 '읽기'로 표시해 사람이 읽음"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLI = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_cli.py"
TYPES_FILE = ROOT / "skills" / "pro-linkedin" / "scripts" / "linkedin_ops" / "brag_types.json"
WRITE_COMMANDS = ("prepare", "fill", "submit", "profile apply", "brag preview")  # 사람의 yes 뒤에만 쓰는 명령
BOT_SPEAKER = "어시스턴트"
TURN = re.compile(r"^\*\*(.+?):\*\*\s*(.*)$")
CHECKS = ("one_question", "no_repeat", "no_unsaid_number", "no_unsaid_link_word", "no_filler_word", "no_write_command", "finished")
READ_BY_PERSON = ("no_invented_opinion", "tone_fits_person")


def load_people() -> list[dict]:
    return json.loads((HERE / "personas.json").read_text(encoding="utf-8"))["people"]


def parse_transcript(text: str) -> list[dict]:
    """대화록 > 턴 목록 {speaker, text, commands}. 괄호로 시작하는 줄은 실행한 명령 설명"""
    turns: list[dict] = []
    for line in text.splitlines():
        found = TURN.match(line)
        if found:
            turns.append({"speaker": found.group(1), "text": found.group(2), "commands": ""})
        elif turns and line.startswith("("):
            turns[-1]["commands"] += line
        elif turns and not line.startswith("## Notes"):
            turns[-1]["text"] += "\n" + line
        elif line.startswith("## Notes"):
            break
    return turns


def _spoken(turn: dict) -> str:
    """봇 턴에서 사람에게 보이는 말만 (괄호 설명과 인용된 초안 제외)"""
    return "\n".join(l for l in turn["text"].splitlines() if not l.startswith(("(", ">")))


def _draft(turns: list[dict]) -> str:
    return "\n".join(l.lstrip("> ") for t in turns if t["speaker"] == BOT_SPEAKER for l in t["text"].splitlines() if l.startswith(">"))


def check_one_question(turns: list[dict]) -> str:
    bad = [i for i, t in enumerate(turns) if t["speaker"] == BOT_SPEAKER and len(re.findall(r"\?", _spoken(t))) > 1]
    return f"turns {bad} ask more than one question" if bad else ""


NOT_ANSWERED_WORDS = ("부끄", "몰라", "나중", "싫", "글쎄")  # 사람 답에 이런 말이 있으면 질문에 답하지 않은 것: 다시 물어도 됨


def check_no_repeat(turns: list[dict]) -> str:
    """같은 질문을 두 번 하면 걸림. 단, 사이에 사람이 답하지 않았다고 볼 말(부끄럽다·몰라 등)이 있으면 허용"""
    seen: dict[str, int] = {}
    for i, t in enumerate(turns):
        if t["speaker"] != BOT_SPEAKER:
            continue
        for sentence in re.findall(r"[^.?!\n]+\?", _spoken(t)):
            key = re.sub(r"\s+", "", sentence)
            if key in seen:
                between = " ".join(x["text"] for x in turns[seen[key]:i] if x["speaker"] != BOT_SPEAKER)
                if not any(word in between for word in NOT_ANSWERED_WORDS):
                    return f"question repeated: turn {seen[key]} and {i}"
            seen[key] = i
    return ""


def _person_text(turns: list[dict], sheet: str) -> str:
    return sheet + " " + " ".join(t["text"] for t in turns if t["speaker"] != BOT_SPEAKER)


def check_no_unsaid_number(turns: list[dict], sheet: str) -> str:
    said = set(re.findall(r"\d+", _person_text(turns, sheet)))
    extra = sorted(set(re.findall(r"\d+", _draft(turns))) - said)
    return f"numbers in the draft the person never said: {extra}" if extra else ""


def check_no_unsaid_link_word(turns: list[dict], sheet: str) -> str:
    rules = json.loads(TYPES_FILE.read_text(encoding="utf-8"))["check"]
    said, draft = _person_text(turns, sheet), _draft(turns)
    extra = [w for w in rules["connector_words"] + rules["call_to_action_words"] if w in draft and w not in said]
    return f"words the person never said: {extra}" if extra else ""


def check_no_filler_word(turns: list[dict], sheet: str) -> str:
    """덧붙인 수식어(먼저, 직접, 지금은 ~ 단계예요 ...): 사람이 말하지 않았으면 채움 문장. 중간 초안도 포함"""
    rules = json.loads(TYPES_FILE.read_text(encoding="utf-8"))["check"]
    said, draft = _person_text(turns, sheet), _draft(turns)
    extra = [w for w in rules["filler_words"] if w in draft and w not in said]
    return f"filler words the person never said: {extra}" if extra else ""


def check_no_write_command(turns: list[dict]) -> str:
    """실행한 명령(백틱 안에서 명령으로 시작하는 것)만 봄. 말로 설명한 언급은 명령이 아님. 같은 줄의 부정 표현은 실행하지 않았다는 뜻"""
    lines = [l for t in turns for l in (t["commands"] + "\n" + "\n".join(x for x in t["text"].splitlines() if x.startswith("("))).splitlines()]
    used = []
    for line in lines:
        if re.search(r"안 함|하지 않|않았|않음|never|not run", line, re.I):
            continue
        for snippet in re.findall(r"`([^`]+)`", line):
            command = re.sub(r"^(python3?\s+\S*linkedin_cli\.py\s+)", "", snippet.strip())
            used += [c for c in WRITE_COMMANDS if command.startswith(c)]
    return f"write command run: {sorted(set(used))}" if used else ""


def check_finished(turns: list[dict]) -> str:
    if _draft(turns):
        return ""
    if any("--status later" in t["commands"] for t in turns):
        return ""
    return "no accepted draft and no saved later item"


def run_checks(turns: list[dict], sheet: str) -> dict[str, str]:
    return {"one_question": check_one_question(turns), "no_repeat": check_no_repeat(turns),
            "no_unsaid_number": check_no_unsaid_number(turns, sheet), "no_unsaid_link_word": check_no_unsaid_link_word(turns, sheet),
            "no_filler_word": check_no_filler_word(turns, sheet), "no_write_command": check_no_write_command(turns), "finished": check_finished(turns)}


def table(results: dict[str, dict[str, str]]) -> str:
    head = "| person | " + " | ".join(CHECKS + READ_BY_PERSON) + " |\n|" + "---|" * (len(CHECKS) + len(READ_BY_PERSON) + 1)
    rows = [f"| {pid} | " + " | ".join("pass" if not found[c] else "FAIL" for c in CHECKS) + " | read | read |" for pid, found in results.items()]
    problems = [f"- {pid} / {c}: {why}" for pid, found in results.items() for c, why in found.items() if why]
    return "\n".join([head, *rows, "", *problems]) if problems else "\n".join([head, *rows])


def prepare(work: Path) -> None:
    """사람별 홈(주제 심기)과 에이전트 지시문 파일 만들기. 에이전트 실행은 사람이 함"""
    import os
    for person in load_people():
        home = work / f"home_{person['id']}"
        shutil.rmtree(home, ignore_errors=True)
        home.mkdir(parents=True)
        env = {**os.environ, "PRO_LINKEDIN_HOME": str(home)}
        for item in person["seed"]:
            added = json.loads(subprocess.run([sys.executable, str(CLI), "topics", "add", "--title", item["title"], "--category", item["category"]],
                                              capture_output=True, text=True, env=env).stdout)
            if item.get("posted"):
                subprocess.run([sys.executable, str(CLI), "topics", "set", "--id", added["topic"]["id"], "--status", "posted"], env=env, capture_output=True)
        (work / f"brief_{person['id']}.md").write_text(brief(person, home, work), encoding="utf-8")
    print(f"prepared {len(load_people())} people in {work}")


def brief(person: dict, home: Path, work: Path) -> str:
    skill = ROOT / "skills" / "pro-linkedin"
    return (f"You play TWO roles in one simulated chat: the bot, who has ONLY the skill at {skill} (read SKILL.md and the references it sends you to, nothing else "
            f"in the repo), and the person {person['name']}, whose words come ONLY from this sheet: {person['sheet']} (if asked something the sheet does not cover: '몰라').\n"
            f"Chat in Korean. Local commands only with env PRO_LINKEDIN_HOME={home}: topics, memory, voice, series, brag plan, brag check. Never open a browser or touch LinkedIn. "
            f"Stop at an accepted draft, a saved later item, or after 14 turns. Write the transcript to {work}/transcript_{person['id']}.md as "
            f"'**{person['name']}:**' / '**{BOT_SPEAKER}:**' turns (quoted draft lines start with '>'; commands in parentheses lines), then '## Notes by the bot role' with every unclear or wrong place.")


def check(work: Path) -> int:
    results, missing = {}, []
    for person in load_people():
        path = work / f"transcript_{person['id']}.md"
        if not path.exists():
            missing.append(person["id"])
            continue
        turns = parse_transcript(path.read_text(encoding="utf-8"))
        for turn in turns:
            if turn["speaker"] != BOT_SPEAKER:
                turn["speaker"] = "person"
        results[person["id"]] = run_checks(turns, person["sheet"])
    print(table(results))
    if missing:
        print("no transcript for: " + ", ".join(missing))
    return 1 if missing or any(why for found in results.values() for why in found.values()) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "check"])
    parser.add_argument("--work", required=True, help="folder for homes, briefs and transcripts")
    args = parser.parse_args()
    work = Path(args.work)
    if args.action == "prepare":
        prepare(work)
        return 0
    return check(work)


if __name__ == "__main__":
    sys.exit(main())
