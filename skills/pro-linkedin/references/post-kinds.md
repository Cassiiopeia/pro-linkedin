# Post kinds, the writer, the recommendation

`topics list` returns `kinds` (six, from `playbook.json`), `recommendation` and each topic's `kind`. Say kinds in plain words, never as a list or form.

| kind | ko | occasion | must have | `brag` type |
|---|---|---|---|---|
| news | 굵직한 소식 | release, award, certificate, new job | what, result, own part | award, launch, certificate, job, talk |
| story | 프로젝트하다 생긴 일 | a bug, a wrong decision, a surprise | scene, turn, what changed | story |
| learned | 배운 것 정리 | a solved problem others meet too | problem, cause, way out | learned |
| brag | 가벼운 자랑 | a number, a finished thing, a streak | one fact, a picture | small |
| thought | 요즘 드는 생각 | a theme that repeats | own experience, own words | thought |
| belief | 일하는 방식 이야기 | a virtue or way of working | one own episode, own words | belief |

- **Writer**: `recommendation.writer` counts posts by kind (status `posted`) and lists kinds the user liked or refused. Tell it as an
  observation, never a verdict: "그동안은 주로 큰 소식을 올리셨네요. 이번에도 소식만 전할까요, 만드는 과정도 담을까요?"
  (`is_same_kind_as_usual`). Under 3 posts: say nothing about their style.
- **No posts, or always one kind** (`sample_kinds`): write two short samples of the same fact, one per listed kind. The user picks.
  A pick is one choice, not a taste: see **Taste** below. A refusal the person states: `--tags refused-kind:<kind>`.
  A refused kind is not recommended again; a liked kind ranks higher.
- **Recommend** `first` with its `reason` and at most two `others`. `skip` lists what is better not posted (company work, too small): say why, kindly.
- **Thin post** (`thin`): one `question` from facts already found. No `question` (`offer_later`): say it is thin and offer "나중에":
  (see **Later** below).
- **thought and belief**: never invent an opinion. Ask one question, or use the words the user really said and show which ("이 말을 쓸게요: ..."). They go into `facts.own_words` exactly as said.
- **Say kinds as a person would**, with the `say.ko` phrase from `kinds`, never the table label inside a sentence that already has a verb:
  "결과부터 쓸까요, 겪은 일부터 쓸까요?" (news `큰 소식으로`, story `겪은 일로`, learned `배운 걸 정리하는 글로`,
  brag `가볍게 자랑하는 글로`, thought `요즘 생각으로`, belief `일하는 방식 이야기로`).
- **One question per message**, never two ("에피소드가 있었나요? 그리고 한 문장으로?" is two). Belief: ask the episode first; the person's own words in the next message.
- **Hesitation** ("부끄러운데", "좀 그런데", "굳이"): answer that in the very next message, before anything else. Offer exactly two ways:
  the same post without the part they feel awkward about, or "나중에" (see **Later** below).
  The talk ends in a draft they accept or in the saved later item, never in the air. Say which one happened.
  After they choose, go on with the next question.
- Solved problem others meet too > `learned`; something surprising during work > `story`; never `launch`.

## Later is a to-do, not a bin
`topics set --id <id> --status later --reason "<why it waits>" --missing "<what is missing>"` keeps the item, never deletes it. A draft already shown goes with it:
  add `--draft <draft id>` so its text and picture are kept (`later` then carries `text` and `image`; use them, do not rewrite).
  A draft only shown in the chat has no draft id: keep it with `--text "<the draft>"`.
- Not the first recommendation right away. It returns as `recommendation.later_item`, one per call and one per talk, when new facts
  for it turn up (a release, a number: `new_facts`, found by `topics refresh`, `projects new` or project work) or after 14 days
  (`why_back`: `new_facts` or `waited_long_enough`). Say its `reason` and `missing`: "지난번에 출시 전이라 미뤘어요. 이제 v1.3이 나왔는데 이걸로 써 볼까요?"
- `topics list` always carries `later` (all kept items, with `reason`, `missing`, `since`). When they ask "내 목록", "뭐 올리지?", show it.
- "나중에" again restarts the 14 days. "다시는 제안하지 마" is a separate, explicit choice: `topics set --id <id> --status skipped`; it never returns. Do not turn one into the other.

## Gaps found in real talks (fresh agents, 2026-12-16)
- **Length**: never pad, never mention a character count or limit to the person. `brag check` only refuses a text under 10 characters; under 30 it adds `notes: short_but_true` instead: a short true post is fine, say "이렇게 써 봤어요." or offer "나중에" to wait for one more real fact. Text added only to make it longer ("지금은 ~ 단계예요", "이미", "열심히") is an invented fact: remove it.
- **One fact only** (news with just `what`): ask one thing ("어떤 부분을 맡으셨어요?"). "몰라" > write the short plain post from what exists, or offer "나중에". Do not look for a scene that is not there.
- **No past posts and no facts in the topic**: ask one question about what happened first; the two samples then use only what the person said.
- **Closing lines**: no bait ("댓글", "팔로우"); one plain sentence to the reader ("많은 관심 부탁드립니다", "써 보시고 이상한 게 있으면 알려 주세요") is how people close and is fine; and no link words ("그래서", "그 뒤로", "때문에") unless the person said them; `brag check` refuses the invitations and only notes the link words.
- **thought / belief**: `facts.what` = the theme in a few words; the episode goes in `facts.moment`; `facts.own_words` exactly as said, ending included. The person's words win over the default ~해요 tone and over every check. No picture or card for these; the post is text only.

## Order, commands and what to ask (from round 2 talks)
- **Commands, exact forms**: `topics list` · `topics add --title "<fact>" --category <category>` · `topics set --id ID --status idea|draft|ready|posted|skipped|later` · `memory recall` · `voice show` · `brag plan|check --input -` (JSON on stdin). One flag per value, quote each value separately.
- **Order**: `topics list` > talk, collect facts one question at a time > `brag plan` only when the facts are in > write > `brag check` > show. Samples (two kinds) are two short texts you write from the same facts; no plan or check for samples, only for the draft they accept. The chosen sample is then the draft: run `brag plan` and `brag check` on it once.
- **The person already named the post**: do that post. Skip the recommendation, the writer observation and the kind suggestion; the first reply confirms it and asks ONE question for the first missing fact. Observations belong only where you recommend.
- **What to ask for which fact** (stop when the post stands; a short post takes at most 3 questions, a retrospective or a longer story follows "Material first" in `writing-posts.md`).
  Ask what happened at the time only when the course of events is really needed. Ask about a difficulty, a lesson or thanks only when the person brought it up first and there is more to confirm:
  | kind | must have | brag facts | ask |
  |---|---|---|---|
  | story | scene, turn, what changed | `what`, `moment` (+ `hard`, `solved`) | "언제 그런 문제가 생겼어요?" then "원인은 어떻게 찾으셨어요?" then "어떻게 고치셨어요?" |
  | learned | problem, cause, way out | `what`, `hard`, `solved` | "원인이 뭐였어요?" then "어떻게 풀었어요?" |
  | news | what, result, own part | `what`, `organizer`, `how` | "어떤 부분을 맡으셨어요?" |
  | brag | one fact | `what` | none |
  | thought, belief | own experience, own words | `what` (theme), `moment`, `own_words` | episode first, own words next |
- **Awkward part** (the person feels embarrassed): name in the offer what will be left out, never an empty promise. Default: leave out the mistake and blame framing and any word the person did not choose ("가끔", "또"); tell only what they found and did. "실수 얘기는 빼고 문제를 어떻게 찾고 고쳤는지만 쓸까요? 나중에 써도 괜찮아요." If they say what to drop, drop that.
- **Keep the sample reason**: when `sample_kinds` lists the recommended kind against another, say why in one sentence ("하나는 그때 있었던 일에, 다른 하나는 배운 점에 초점을 맞췄어요.").
- **Taste** (one rule, used everywhere): a taste is saved with `memory learn --kind preference --tags liked-kind:<kind>` only when the person STATES it ("저는 이런 글이 좋아", "짧은 건 싫어") or picks the same kind a second time. One "응" to one draft, or one sample pick, is not a taste: save nothing and say nothing about remembering. When you do save, one short line once, never after every draft. A taste the person contradicts in the same talk ("너무 가벼운데") is not saved.
- **First line**: at most 70 characters (`brag check`), the plain start of the telling; no scene the person did not tell.
- **Status**: draft accepted > `topics set --id ID --status draft`; it stays a draft until the approval message with a yes.

## Write order (two things only after the person accepts the draft with a yes)
1. Choosing a way ("빼고 써 줘", a sample) changes nothing stored.
2. Only after "응" to the shown draft: `topics set --id ID --status draft`. A taste is saved only by the **Taste** rule, never as a side effect of this step.
3. Story facts: how it was found goes in `solved` together with the fix; what they saw in `moment`; `hard` only if the person named a difficulty. `ask_for_better_post` questions are optional: skip them once the post stands (short posts: at most 3 questions before the first draft).
4. JSON for `brag` goes through a file or a quoted heredoc (`cat <<'EOF' > in.json`), never `echo "...\n..."` (the shell breaks the line breaks; the error `bad_input` says so).

## From the six-people run (2026-12-16): decisions
- **A fresh beginner, nothing found yet** ("링크드인 뭐부터 해야 해?"): first offer the choice, with your recommendation: "처음이면 프로필부터 채워 보는 게 좋아요. 프로필부터 볼까요, 글을 먼저 써 볼까요?" Only after they choose, one question for that path. Never steer straight to a post.
- **A named post vs `conversation.md` "bring the recommendation first"**: a named post wins. Skip `recommendation.first`, the writer observation and the kind suggestion.
- **Categories for `topics add --category`**: `promotion` (release, launch), `award`, `milestone` (number, finished thing), `retrospective` (bug, fix, what happened), `learning`, `opinion`, `career`, `review`.
- **Thin topic** (`recommendation.thin`): when there are no found facts it carries `question` = the first fact question of its kind; ask it. On "몰라" say `if_dont_know` and keep it for later. A topic with real facts and a good score has `thin: null`.
- **Repeating a question**: only when the person hesitated instead of answering ("부끄러운데"): answer that first, then ask once more. After "몰라" never ask the same question again: draft from the confirmed facts, or offer "나중에" when something essential is missing.
- **"너무 가벼운데" / "딱딱해"**: about the whole text, the build is wrong, not the endings (about one place: change only that). Keep the facts, take more of their own words and one real scene, write it new and show it. Only when the person mentioned a difficulty first, and only if needed, ask "어떤 점이 어려우셨어요?".
- **What you tell about safety, in plain words**: "올리기 전에 보여 드릴게요. 올려도 된다고 하실 때만 게시해요." Do not use technical words like "로그인 단계에서 한 번 더 확인" in the talk.
- **Numbers in a "got faster / better" post**: a story about a fix asks "얼마나 빨라졌어요?" only when the person said it improved something; `brag` news with no result number stays without one.
- **One word per argument**: run `linkedin_cli.py topics list` as separate words, never `"topics list"` in one quote (`bad_args`). There is no `series list` (only `series add` and `series calendar`).
- **A fact already said is not asked again**: a brag kind (`ask: none`) with its fact in the person's first message goes straight to the draft. An existing topic that matches is reused (`topics set`), not added twice.
- **"몰라" to the profile-or-post choice**: take your recommendation (profile) and say so in one line; do not ask the choice again.
- **Quote shell arguments one by one** (`topics add --title "..." --category retrospective`); one quoted string with everything gives `bad_args`.
- **Memory**: see **Taste**; `memory learn` for a taste never before the person said yes to the draft.
