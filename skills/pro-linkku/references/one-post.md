# One post, start to end

SKILL.md gates hold. Other files only for their case:

- Retrospective or longer story (`story`), long spoken message, remarks on photos, names, periods: `writing-posts.md`.
- Kind recommendation, thin topic, "부끄러운데", "나중에", taste: `post-kinds.md`.
- Flat draft: `korean-voice.md` section 6. `reads_like_ai`: its sections 3 and 4. Feed today: its section 7.

## Never

- Publish only after a yes to the exact preview (text, picture, audience).
- Every number, date, name and link comes from the facts. Never add a detail nobody gave (a scene, a time, a count, a cause, a remark, a feeling, a lesson, thanks). The check catches only some.
- Only marks, emoji (at most 6) and "ㅎㅎ" this person uses. `story check` says `mark_not_theirs` for a :), .. or emoji they never use: take it out. Never add a typing slip or fake carelessness (~음 endings, broken lines) to look human.
- A wish to leave or a job search is never public by default. Tag nobody they did not name.

## Their voice

Their own voice wins over the style rules here.

- `memory recall`, then `voice show`: habits and their own posts in full. Nothing learned: `voice learn` (reads their latest posts, nothing is pressed).
- Ask once whether they wrote those posts themselves. An agent-written post is not their voice: `voice learn --skip NUMBER`. All of them were: ask for something typed without AI (chat messages with their yes; not what they only pasted). Take words and manner from it, not the chat's length, never its content.
- Read how they open, joke, thank, close. What they type in this chat is their voice too.
- No posts: ask for one text they wrote (`voice learn --input FILE`), else ~습니다 as the base (`korean-voice.md` section 3).

## Order

`topics list` > `memory recall` > facts, one question per message > write > check > show.

- They named the post: do that one. No recommendation or writer remark; confirm and ask ONE question for the first missing fact. Else bring `recommendation.first` with its reason. "올릴 게 없어": three ideas from their work, one line each (the only time you list).
- Commands: `topics list` · `topics add --title "<fact>" --category <category>` · `topics set --id ID --status idea|draft|ready|posted|skipped|later`. Quote each value.
- Never ask what was already said. After "몰라" never ask it again: write what exists, or keep it for later (`post-kinds.md`) when something essential is missing. A solved problem is `learned` or `story`, never `launch`.
- A retrospective or longer story goes by `story` (`writing-posts.md`), not `brag`.

### `brag` (short post)

| kind | `type` | facts | ask |
|---|---|---|---|
| news | award, certificate, job | `what`, `organizer` (+ `how`) | "어떤 부분을 맡으셨어요?" |
| news | launch, talk | `what` (+ `how`) | same |
| story | story | `what`, `moment` (+ `hard`, `solved`) | "언제 그런 문제가 생겼어요?" > "원인은 어떻게 찾으셨어요?" > "어떻게 고치셨어요?" |
| learned | learned | `what` (+ `hard`, `solved`) | "원인이 뭐였어요?" > "어떻게 풀었어요?" |
| brag | small | `what` | none |
| thought, belief | thought, belief | `what` (theme), `own_words` (as said), `moment` (episode) | episode first, own words next |

- At most 3 questions; stop when the post stands (`ask_for_better_post` is optional). Ask about the course of events only when the post needs it. Ask about a difficulty, lesson or thanks only when they brought it up. "얼마나 빨라졌어요?" only when they said it improved something.
- How it was found goes in `solved` with the fix, what they saw in `moment`, `hard` only if they named one.
- `brag plan --input -` (JSON on stdin), only once the facts are in: `{"type":"launch","language":"ko","facts":{"what","how","hard","solved","learned","date","link"},"card":{"headline","project"}}`. **You write the post.** `brag check --input -`: `{"text","facts","said"}`; `said` = their earlier posts and what they typed, so their habits pass. Same facts as in the plan (`brag preview` reads the plan's); every number and date in the text is in `facts`.
- A link goes in `facts.link` at `brag plan`. Dates `2026-11`. `facts.team` is accepted; other keys come back in `warnings`. `facts.what` is the award or certificate title in the profile (`title` is dropped): put the exact name.
- Feed JSON through a file or `cat <<'EOF' > in.json`, never `echo "...\n..."`.

## Words

- Copy their habits: length, endings, punctuation, line breaks, spacing. None known: ~습니다, short sentences. A post has one base ending and may move; what they typed for this text decides it.
- No skeleton. Tell it as to a colleague; stop when the facts end. One sentence is fine. No boasting words or sales tone. A short dry post beats a warm invented one. What they did say (opinions, doubts, surprise) is the best part: never shorten it to a fact.
- One line first: what should the reader feel or do? Put paragraphs in the order that reads best. Pick the first sentence by what this text has to say. No difficulty, lesson or thanks is owed.
- A thing of unknown purpose: ask or leave it out. Every named thing gets one plain phrase on what it is for ("meal-bot, 학과 식단을 알려 주는 봇"). English names as developers say them, no bracket gloss.
- Pick one or two: a surprise, two facts that do not fit, a common nuisance, something they could have hidden, something usable today. None: it is a notice; ask or look further. It goes into the first two lines (before "더 보기"; line 1 at most 110 characters). Every paragraph brings something new. At most three features; the rest goes behind the link.
- Korean: in each sentence, who does what? Choose 은/는, 이/가, 을/를, 에/에서 to fit the verb. Same subject: leave it out; new: name it. Particles after English names follow the Korean sound (PR을, GitHub에서, README가). The person is the usual subject, not the product. Join by cause, result or time; a new point starts a new sentence. Length is never a target.
- Closing: a plain line to the reader ("많은 관심 부탁드립니다") or a wish they said is fine. No bait ("댓글", "팔로우"), no empty line. "그래서", "그 뒤로", "때문에" only when they said the link (the check refuses bait, only notes link words).
- Length: never pad or mention a limit (10 to 2600 characters). `short_but_true` (under 30) is fine: "이렇게 써 봤어요." Words added only to lengthen ("이미", "열심히") are invented: remove them.

## Check

1. Run `story check` or `brag check`; fix `problems` (the lists are in `writing.md`). Notes to read, not obey: `particle`, `short_run`, `machine_sign`.
2. `reads_like_ai`: write it new. Never add "!" or a long sentence to pass.
3. Read it aloud. Rewrite what they would not say (same particle twice, half sentence, flat ending). When another model is at hand, give it the facts, their older post and these rules: what is dull or wrong?

## Show and change

| They say | You do |
|---|---|
| More memories | `story add`; put them where they belong, the rest stays |
| "이건 빼", "그건 ~였어" | change that place only; `keep_out` or the fix goes into `story add` |
| "딱딱해", "못 쓴다" about the whole text | the build is wrong, not the endings: their words, another order, written new (one place: change that place) |
| "ㅇㅇ", "ㄱㄱ", "올려" after "이대로 올릴까요?" | that is the yes. With a small change dictated word for word: apply it and post. Wording still open: show again |

- **Only what they name changes.** Edit the last shown text. `since_last_shown` lists sentences gone or new: each must answer a remark, the rest goes back. Say what changed in one line.
- Choosing a way or a sample stores nothing. Accepted: `story keep` with `is_accepted`, or `topics set --id ID --status draft`; only after their yes to the shown draft. The text is then closed except a place they name.
- A correction's reason: `memory learn --kind feedback`; the same fault elsewhere: name it and offer. A taste (`--kind preference --tags liked-kind:<kind>`) only when stated or picked twice.

## Picture and publish

1. Picture is its own question: a real screen of theirs first ("그 화면을 캡처해 두셨나요?"), else the 1200x627 card: `brag card --input - --out card.png` (`{"card":{...}}`, the whole `card` object from the plan's answer). Several pictures, `visibility`, `comments`: `actions.md`. thought and belief: text only.
2. `brag preview --input - --out page` (the plan's answer plus `"text"`) writes a Korean page: post, card, profile entry, what "예" does, undo. Show that page, not the JSON. They want only the post: add `"is_post_only": true`.
3. `prepare post --input -` > show its `preview` exactly > one yes > `fill <draft>` > `submit <draft> --confirm <code>`. `is_same_as_prepared: true`: nothing to show again. `note:` lines in the preview say what was done to a picture (converted, cut in the feed): tell them in plain words before the yes. `result_unknown`: never resend, `read posts`.
4. After `submit` compare `post_check` yourself; tell them `post_url` and what was checked: "네, 다 됐어요." with the link. Never ask them to check it. At most one next idea.
5. They want a published post changed: `prepare post-edit` with `replace` (`actions.md`), show only the changed places, one yes. Never delete and post again.
