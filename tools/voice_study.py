#!/usr/bin/env python3
"""How well machine_signs tells people from models: two folders of .txt posts > flagged counts per sign
Keep the texts outside this repository (they belong to other people). Afterwards set checked_on in natural_rules.json
  python tools/voice_study.py PEOPLE_FOLDER MODEL_FOLDER"""
import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills" / "pro-linkedin" / "scripts"))
from linkedin_ops import natural  # noqa: E402


def study(folder: str) -> dict:
    """한 폴더의 글 > 글 수, 거절된 글 수, 신호별 글 수"""
    limit = natural.load_rules()["machine_signs"]["max_signs"]
    found = [natural.machine_signs(path.read_text(encoding="utf-8")) for path in sorted(pathlib.Path(folder).glob("*.txt"))]
    return {"texts": len(found), "flagged": sum(len(signs) > limit for signs in found),
            "signs": dict(collections.Counter(sign["id"] for signs in found for sign in signs).most_common())}


if len(sys.argv) != 3:
    sys.exit(__doc__)
print(json.dumps({"people": study(sys.argv[1]), "models": study(sys.argv[2])}, ensure_ascii=False, indent=2))
