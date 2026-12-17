# The profile

Read when building or changing the profile. Flow and wording: `conversation.md`.

## Flow

1. **Sign in once.** `setup` > `doctor` > `login` (First run in SKILL.md). Never ask again while `login` says signed in.
2. **Look.** After one yes to reading: `profile read --out DIR` (private folder; nothing is pressed) and the user's own work. Level (beginner, junior, senior): ask only if the profile does not show it; never invent facts.
3. **Recommend, one section at a time** (`conversation.md`): what you found, why it helps, the text, one question. Keep only what got a yes.
   Commands: `recommend` (below) covers the whole list; single checks: `profile check --input -` (gaps by level) > `profile text-plan` (headline, About facts) > `profile entries` (featured, projects, skills, experience) > `banner check` > `brag plan`.
4. **Show before and after in the chat.** Run `profile text-check`, `brag check`, `banner render`, `brag card`, `brag preview`; put the full texts in the message and send pictures into the chat.
5. **One permission for the list.** The person may take the texts and put them in alone, or let you:
   `profile apply --plan <file>` (preview and a `confirm_code`) > `profile apply --confirm <code>` (no `--plan` there: with it the command only previews again).
   If it stops halfway: `profile apply --resume`, or `--resolve N:done|retry` for the step that stopped. Do not press anything in the browser by hand.
6. **Read back, show the result, offer undo.**

`profile apply` needs `setup` > `doctor` > `login` done first. Everything before step 5 changes nothing on LinkedIn.

## `recommend`

After `profile read`: `recommend --input DIR/profile.json [--facts projects.json] --lang ko` gives the opening and up to 3 cards. Nothing is written to any site.
- Show each card (what, why or say, now > new, basis, answer_with); record the person's own words: `recommend decide --id ID --answer "네"` ("고칠래" needs `--value`).
- `to_write` is not shown to the person: write it from its facts, `recommend draft --id ID --value TEXT` (headline and About may repeat `--value` for a second angle; `--source` for a claim without a number; `--said` for the person's words carrying a number), then `recommend more`.
- A job wish in a draft is refused: ask first, after a yes add `--wish-public`.
- `recommend final` lists only the items with a yes and writes `approved.json`; `profile apply --approved` writes its headline and About (the rest is in `not_yet`).

## What the tool applies, and what is not proven

**What `profile apply` does now (proven only on the local test site):** post, award, certificate, education and featured
entries in one run, with a read-back per section and undo data per entry. Headline and About only from the approved list:
`profile apply --approved` (preview, one yes) > `profile apply --confirm CODE`; `profile apply --undo` puts the old texts back (its own yes).
**Refused on the real site until a learning run
proves them:** featured, headline, About (`not_learned`). For headline and About say the card's `note` before working on the text; `recommend final` and `profile apply --approved` give `say` with the text and where to paste it. Never say it was put in. **Not applied at all, tell the user to do these by hand:** banner upload, skills, experience edits and bullets (experience is not learned yet), recommendations.

**Not yet proven on the real site:** `profile apply` itself and the read-back; every profile entry action; the banner's
crop on a phone; the limits taken from third-party sources (banner 1584x396, headline 220, skills 100, Featured
unlimited, custom URL 3-100; LinkedIn Help confirms only some); the owner's choice of picture style (proof, person, topic);
voice memory on real edits. Say so to the user before the first real apply, and treat it as a trial.

`brag_plan` in a plan file always brings the award or certificate entry with the post. If the user wants only the post, use
`{"entries":[{"action":"post","values":{"text":"..."}}]}`.

## Changes the user makes by hand

| Section | Can the tool apply it now |
|---|---|
| Post, award, certificate, education | Yes, proven on the local test site only |
| Featured (대표 작업) | No on the real site (labels not learned) |
| Headline, About | Local test site only (`profile apply --approved`); not on the real site yet |
| Banner, skills, experience | No: the real edit forms have not been looked at yet |

Say which change the tool cannot do when that section comes up, and once in the approval message. Give the steps for one item, wait, then the next.
The person is often on a phone: give the steps for the LinkedIn phone app first (tap the profile picture > View Profile, then the
pencil or **Add section** button), the desktop steps below only when they say they are at a computer. Labels and places may differ
(not proven by this tool), so say so and let the user tell you what they see. The user presses; you never do.

| Item | Steps |
|---|---|
| Headline | Me (top bar) > View Profile > pencil icon on the top card > **Headline** field > paste > Save |
| About | View Profile > pencil on the About card (no card yet: **Add profile section** > About) > paste > Save |
| Banner | View Profile > pencil or camera icon on the top picture > **Change photo** > pick the file you made (1584x396) > Save |
| Featured (대표 작업) | View Profile > **Add profile section** > Recommended > Add featured > Add a link (or post, media) > paste > Save |
| Projects | View Profile > **Add profile section** > Additional > Add projects > fill name, description, link > Save |
| Skills | View Profile > **Add profile section** > Skills > type one, pick it from the list, Save; repeat |

Give the text in its own block so it can be copied as is, and send a picture into the chat (never only a path on the computer). After they say done, read the
profile again (`profile check`) instead of assuming.

## While a section cannot be put in by the tool
Say this once in the whole talk, after the first yes to such a section (not inside a proposal), then give the steps: "이 항목은 아직 제가 바꿀 수 없어요. 휴대폰에서 바꾸는 방법을 알려 드릴게요."
This sentence lives only here; delete this section when `profile apply` covers every section.

## `profile apply`

One plan file (entries `{action, values}`, a `brag plan` result with `post_text`, or a `profile entries` plan). `profile apply --plan FILE` prints the preview and a code and sends nothing. After the user's one yes: `profile apply --confirm CODE` runs the entries one by one through the same guarded prepare, fill and submit (account check before every write), reads each section back once, and returns undo data per entry, seconds and page loads. A stop (check, limit, unknown result) saves the plan: `profile apply --resume` goes on with the entries left; an entry whose result is unknown is never sent again (`--resolve N:done|retry` after looking at the site). Entries without a proven recipe (`featured-add` so far) are refused on the real site until a learning run proves them.

**Undo one entry:** each finished entry has `undo` `{action, values}`; run exactly that with `prepare` > `fill` > `show` the user > `submit --confirm`, one yes for that entry. `profile apply` itself does not undo. Featured cannot be undone by the tool (no `featured-delete` action yet): the user removes it by hand. A post that announces an award is a separate entry: ask whether it goes too (`post-delete`). `read featured` is not available; featured is checked by the apply read-back only.

## Input shapes (JSON on stdin, `--input -`)

Facts, plan and level are always JSON you build from what the user said; copy the shape, never add facts.
- `profile text-plan`: `{"level":"junior","facts":{"role","company","skills":[...],"project","proof":["result with number"]}}`
- `profile text-check`: the same plus `"kind":"headline"|"about"`, `"variants":[...2 texts...]`, optional `"banner_text"`, `"said"` (their own posts and chat words, so their habits pass)
- `profile entries`: `{"level","wanted":{"featured":[{"title","description","source"}],"experience":[...]},"current":{section:[...]},"remove":{section:[...]}}`; `wanted`, `current`, `remove` are objects keyed by section (featured, projects, skills, experience); fields per item: featured `title, url, description`; projects `name, description, url, start_date, end_date`; skills `name` (or plain text); experience `title, company, start_date, end_date, bullets` (list); every item also needs `source` (the user's own words); other fields are refused. The skill certificate goes through the `cert-add` page action, not here
- `brag plan`, `brag check`, `brag card`, `brag preview` shapes: `posts.md`
- Plan file for `profile apply`: `{"entries":[{"action":"post","values":{"text","image":"<card png path, optional>"}},{"action":"award-add","values":{"title","issuer","month":"11","year":"2026","description","image"}},{"action":"cert-add","values":{"name","organization","month","year"}},{"action":"education-add","values":{"school","degree","start_year","end_year"}},{"action":"featured-add","values":{"title","url","description"}}]}`, or `{"brag_plan":<brag plan answer>,"post_text":"..."}` (gives the post and its award or certificate entry; `issue_date` becomes month and year). A `profile entries` plan is accepted, but only its add rows for these sections run.
- `profile text-check`: takes 1 or 2 versions; two are refused only when they use the same set of words (`variants_too_alike`). The same first word or paragraph shape is fine. No title or number the user did not give (`리드`/lead counts as a title).
- `profile check`: `{"headline","about","experience":[{"title","company","lines":[...]}],"featured_count":0,"skills":[...],"awards":[{"title"}],"certification_count":0,"education_count":0,"post_count":0,"recommendation_count":0,"has_custom_photo":true,"has_custom_banner":false,"years_of_work":8}`; pass `--level` when the user said it (without it the level is guessed).
- In `profile entries`, every number in an item's `description` or `bullets` must be in that item's own `source`.
- `banner check|render`: `{"template":"topic","text":"at most 5 words","ground":null}`
- If a command answers `bad_input`, read its `next`; do not read the source.

## Writing the headline and About

`profile text-plan` gives the level's limits and what to ask when proof is missing; **you write 2 versions** in the person's voice that leave a different thing in the reader's mind (what was built; what they want next, only if they said it, else who uses it). When the facts do not support two, write one from the confirmed facts only. Then `profile text-check`. Show them in one message, say which you would pick and why in one sentence; nothing changes on the profile without the yes.

- Write as `writing.md` says: the point in the person's own manner, no section names, no list of virtues.
- About, by substance, in no fixed order (the same paragraph shape is fine): what they do now; one or two things made, each with one plain phrase on what it is for and who uses it; contact or direction only in their words.
- Facts about the current work missing (a job with no description): ask ONE good question first ("예시컴퍼니에서 지금 어떤 일을 맡고 계세요?"). Never fill the space with README details (languages of the docs, folder names).
- Headline: at most one kind of separator; a phrase is better than a list.
- **A wish to leave, job search, salary, reason for leaving or a conflict never goes into a public text by default**, even when they said it in chat: the present employer reads it. Ask first ("지금 회사 분들도 프로필을 볼 수 있어요. 이직을 생각 중이라는 얘기도 공개할까요?") and offer a version without it that shows the skill, not the wish ("파이썬으로 업무 도구를 만드는 재고관리 담당"). Only after a yes: `"is_wish_public": true` in `profile text-check` / `brag check`.
- **A number from inside the company** (users, response times, money) needs its own yes, apart from the job wish. List them in `"inside_numbers"` for `profile text-check` / `brag check`; they are refused until `"is_numbers_public": true`. Show the version without them first.
- **Inside numbers** told in chat (team size, users, speed, money): ONE question for all of them before they go into a public text ("매일 학생 3,200명이 앱을 쓴다고 하셨죠. 주문 목록을 불러오는 시간도 1.8초에서 0.2초로 줄었고요. 이 수치를 모두 프로필에 공개해도 될까요?"). On no, write without them.
- Facts only: every number, title (senior, lead, staff ...), school and company comes from the user. A level never earns a bigger title; beginners show a project, not a role they do not have.
- Headline: 25-220 characters (the upper number is a third-party value). Role, tools and a result need not all fit in one line; the banner line must not repeat it word for word (`banner_text` in the check).
- About: the point in a short first sentence (only the first lines show before "see more"; length limits are level-based and third-party), short paragraphs, no "passionate", no boasting words, no list of every job (senior).
- Examples per level, 2 versions each, tested: `profile-text-examples.md`.

## Example proposals (made-up people)

Wording to take the manner from, never the facts.

Student, About:
```text
GitHub에서 본 작업을 바탕으로 소개를 두 가지 써 봤어요. 1번은 해커톤에서 받은 상을, 2번은 식단 알림 봇을 먼저 소개해요.
```
```text
1번
빈 강의실을 찾아 주는 웹사이트로 2026년 11월 교내 해커톤에서 장려상을 받았어요. 엑셀 파일에 담긴 시간표를 변환하는 프로그램은 Python으로 짰어요.

학과 디스코드 서버에서 식단을 알려 주는 봇도 만들었어요.

2번
학과 디스코드 서버에서 식단을 알려 주는 봇을 Python으로 만들었어요. 이름은 meal-bot이에요.

빈 강의실을 찾아 주는 웹사이트로는 2026년 11월 교내 해커톤에서 장려상을 받았어요.

첫 문장에 만든 것과 수상 결과가 함께 나오는 1번을 추천해요. 어느 쪽이 더 마음에 드세요?
```

Senior, ask about the job first and show the two versions without the headcount:
```text
예시컴퍼니에서 지금 어떤 일을 맡고 계세요?
```
```text
1번
예시컴퍼니에서 사내 배포와 공통 컴포넌트를 맡고 있어요. GitHub에는 배포 소식을 슬랙과 디스코드로 보내는 도구인 deploy-bell을 올려 뒀어요.

2번
PostgreSQL에서 오래 걸린 쿼리의 기록을 요약하는 도구를 Go로 만들었어요. GitHub에 pg-slowlog라는 이름으로 올려 뒀어요. 예시컴퍼니에서는 사내 배포와 공통 컴포넌트를 맡고 있어요.

지금 하시는 일을 먼저 알리고 싶다면 1번이 잘 맞아요. 이대로 쓸까요?
```

Only if they want the headcount in the text too, ask these, one question per message:
```text
개발팀 12명이 쓰는 건 어떤 건가요?
```
After the answer:
```text
개발팀 12명이 쓴다는 점도 프로필에 공개해도 될까요?
```

Junior, show the About without numbers first, then ask how the facts relate:
```text
예시스튜디오에서 백엔드 개발자로 일해요. 캠퍼스 버스 앱 서버를 맡고 있어요.
```
```text
주문 목록도 캠퍼스 버스 앱에 있는 기능인가요?
```
After the answer, ask the **Inside numbers** question above, once. Only on a yes show the two versions below; on a no use the first text.
```text
1번
예시스튜디오에서 캠퍼스 버스 앱 서버를 맡고 있어요. 학생 3,200명이 매일 쓰는 앱이에요.

2번
예시스튜디오에서 백엔드 개발자로 일해요. 주문 목록을 불러오는 시간을 1.8초에서 0.2초로 줄였어요.

서버를 맡은 앱을 누가 얼마나 쓰는지 알 수 있어서 1번을 추천해요. 어느 쪽으로 할까요?
```

Career change, ask before naming the wish; the two versions are for when it stays private:
```text
GitHub에서 재고를 확인하는 도구를 봤어요. 이걸 소개에 넣어 볼게요. 지금 회사 분들도 볼 수 있는데, 백엔드 개발로 옮기고 싶다는 얘기도 넣을까요?
```
```text
1번
창고에서 재고를 맞추다가 파이썬을 배웠어요. 엑셀 재고표를 읽고 모자란 품목을 알려 주는 프로그램을 만들었어요. 창고에서 매일 써요.

2번
예시물류에서 6년 동안 재고를 관리했어요. 창고에서 매일 쓰는 재고 확인 도구도 파이썬으로 만들었어요.

파이썬으로 어떤 문제를 풀었는지 1번에 잘 나와요. 이쪽으로 할까요?
```

Student, headline:
```text
이름 아래 한 줄을 헤드라인이라고 해요. 지금은 ‘예시대학교 학생’이라고만 적혀 있어요.

1번
빈 강의실을 찾는 웹사이트로 교내 해커톤 장려상을 받은 예시대학교 학생

2번
학과 식단을 알려 주는 디스코드 봇을 Python으로 만든 예시대학교 학생

만든 것과 받은 상이 함께 나오는 1번은 어떠세요?
```

Junior, headline (numbers only after the yes above):
```text
지금 이름 아래에는 ‘백엔드 개발자 at 예시스튜디오’라고 적혀 있어요. 응답 시간과 이용자 수를 각각 넣어 봤어요.

1번
주문 목록을 불러오는 시간을 1.8초에서 0.2초로 줄인 백엔드 개발자

2번
학생 3,200명이 매일 쓰는 캠퍼스 버스 앱의 서버를 맡은 백엔드 개발자

얼마나 빨라졌는지 바로 알 수 있는 1번은 어떠세요?
```

Senior, headline:
```text
지금 이름 아래에는 ‘Software Engineer at 예시컴퍼니’라고 쓰여 있어요.

1번
예시컴퍼니에서 사내 배포와 공통 컴포넌트를 맡은 Software Engineer

2번
Go로 느린 쿼리 기록을 요약하는 도구를 만든 Software Engineer

지금 맡은 일을 알리고 싶다면 1번이 잘 맞아요. 이대로 쓸까요?
```

Career change, headline:
```text
지금은 이름 아래에 ‘예시물류 재고관리 담당’이라고 적혀 있어요. 만든 도구도 넣어 봤어요.

1번
창고에서 매일 쓰는 재고 확인 도구를 파이썬으로 만든 재고 관리 담당자

2번
엑셀 재고표에서 부족한 품목을 찾는 프로그램을 만든 예시물류 재고 관리 담당자

매일 쓰는 도구라는 점이 좋아서 1번을 추천해요. 어느 쪽이 더 마음에 드세요?
```
