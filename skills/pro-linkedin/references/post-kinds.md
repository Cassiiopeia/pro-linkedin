# Post kinds, the writer, the recommendation

`topics list` returns `kinds` (six, from `playbook.json`), `recommendation` and each topic's `kind`. Say kinds in plain words, never as a list or form.

| kind | ko | occasion | must have | `brag` type |
|---|---|---|---|---|
| news | 굵직한 소식 | release, award, certificate, new job | what, result, own part | award, launch, certificate, job, talk |
| story | 프로젝트하다 생긴 일 | a bug, a wrong decision, a surprise | scene, turn, what changed | story |
| learned | 배운 것 정리 | a solved problem others meet too | problem, cause, way out | learned |
| brag | 가벼운 자랑 | a number, a finished thing, a streak | one fact, a picture | small |
| thought | 요즘 드는 생각 | a theme that repeats | own experience, own words | thought |
| belief | 개발자로서의 생각 | a virtue or way of working | one own episode, own words | belief |

- **Writer**: `recommendation.writer` counts posts by kind (status `posted`) and lists kinds the user liked or refused. Tell it as an
  observation, never a verdict: "주로 큰 소식만 올리셨네요. 이번에도 그렇게 짧게 갈까요, 아니면 만들다 생긴 일로 풀어 볼까요?"
  (`is_same_kind_as_usual`). Under 3 posts: say nothing about their style.
- **No posts, or always one kind** (`sample_kinds`): write two short samples of the same fact, one per listed kind. The user picks.
  Remember it: `memory learn --kind preference --text "<which they picked>" --tags liked-kind:<kind>`; a refusal: `--tags refused-kind:<kind>`.
  A refused kind is not recommended again; a liked kind ranks higher.
- **Recommend** `first` with its `reason` and at most two `others`. `skip` lists what is better not posted (company work, too small): say why, kindly.
- **Thin post** (`thin`): one `question` from facts already found. No `question` (`offer_later`): say it is thin and offer "나중에":
  `topics set --id <id> --status draft`.
- **thought and belief**: never invent an opinion. Ask one question, or use the words the user really said and show which ("이 말을 쓸게요: ..."). They go into `facts.own_words` exactly as said.
- Solved problem others meet too > `learned`; something surprising during work > `story`; never `launch`.
