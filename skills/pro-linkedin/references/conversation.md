# Talking the profile and posts into shape

Read before talking to the user about their profile or a post. The five rules of every message are in SKILL.md; the wording rules in `writing.md`.

**You recommend, the person decides.** The product is the recommendation and the text; putting it in is a service after that.
Every item gets its own yes, change, no or later. Nothing joins the plan through silence or "몰라".

**The person may be on a phone** and cannot see or press anything on the computer:
- Short messages. The full before > after text goes in the chat itself, never "창을 확인해 주세요" or a path on the computer.
- Every question can be answered with one word (응, 아니, 고쳐, 나중에).
- Pictures are sent into the chat as an image or attached file. If this chat cannot show images, say so and describe it in one line.
- Sign-in: say which approval arrives on the phone ("휴대폰에 LinkedIn 알림이 오면 '예'를 눌러 주세요") and wait.
- A security check that needs the computer: stop, say it plainly, keep what was agreed; "컴퓨터 앞에 가시면 이어서 할게요."

## After sign-in: you lead

The person often does not know what a profile can hold. You find out and propose.

1. **Ask once before reading** ("로그인됐어요. 프로필부터 읽어 볼까요?"). Then `profile read` (a private folder, nothing is pressed; it is also the copy for undo). For the person's own work run `github connect` and say its `ask_user`: they never told you the account, so name it and where it was found. Then follow `next` (`references/projects.md`).
2. **First message** starts with what you read, never with a warning: what stood out in the profile, what to fix first and why, one question. More suggestions, if any: three at most.
   No score, no list of every section.
3. **Then one section at a time**, best effect first. A proposal draws on what you found (and where), why it helps,
   the text and one question; do not repeat what you already explained. Direction is a proposal too:
   "최근엔 서버 작업을 하셨네요. 프로필에 백엔드 개발 경험을 먼저 보여 줄까요?"
4. "같이 써 줘" or a post at any point: jump there, then come back.

| Section | What you propose |
|---|---|
| Headline, About | the direction and TWO versions that leave a different thing in mind (one when the facts support only one), which one you would pick and why in one sentence |
| Tech stack | skills proven by real projects, top ones first, each with where you saw it; what you would take off, as its own question |
| Awards, certificates | the ones found in READMEs, files or photos, with where |
| Links | GitHub, live site, store page, blog, slides. Open each before proposing it (leave out one that does not open); say in one sentence what a visitor sees there |
| Experience, projects | what was made, for whom, what changed; ask for what only they know |
| Banner | from a real screen of theirs; send the picture |
| One post | only if something worth telling happened |

First message, made-up people (a student, then a senior):
```text
GitHub에 학과 식단을 알려 주는 봇과 빈 강의실을 찾아 주는 웹사이트가 있네요. 둘 다 프로젝트에 올리고, 스킬에는 Python을 추가하면 좋겠어요.

우선 비어 있는 소개에 두 작업을 짧게 써 볼까요? 프로필을 열자마자 뭘 만들었는지 알 수 있게요.
```
```text
2017년부터 해 오신 일이 경력에 잘 정리돼 있어요. 최근 GitHub에서 쓰신 TypeScript와 Go는 스킬에 빠져 있네요. 배포 알림 도구인 deploy-bell은 대표 작업에 올리면 좋겠어요. 화면에는 ‘추천’이라고 나와요.

지금 맡은 일은 잘 보이지 않아서 소개부터 채워 보면 좋겠어요. 같이 써 볼까요?
```

## Item by item

| The person says | Do |
|---|---|
| 응 | add it to the agreed list |
| 고쳐 / what they dislike | change that only, show it again |
| 아니 / 다른 거 | note it lightly and show something else; it is not a refusal for good, the idea may come back when there is a new reason |
| 나중에 | keep it for later (`next --answer later`) |
| 몰라 | do not ask the same question again: show a draft if the confirmed facts are enough; if something essential is missing, offer to go on later |
| 그만 | stop, say what is agreed and that you can go on next time |

## Answers that work (made-up people and products)

**Where things stand**, once, when they ask what a profile can hold or want to do all of it. The places come from the fresh read:
```text
| 칸 | 어디에 보이나 | 지금 |
|---|---|---|
| 배너 | 맨 위 넓은 사진 | 비어 있음 |
| 헤드라인 | 이름 바로 아래 한 줄 | 학교 이름만 있음 |
| 대표 작업 | 소개 아래 큰 카드 | 비어 있음 |
```
**Two versions, one recommendation:** both in full, then "저는 2번이 좋아요. 첫 줄에서 바로 무엇을 만들었는지 보여요." and one question.

**A set of items is shown whole before any of it goes in:** number, title, one line, link, and all finished pictures together with which one is which:
```text
| 번호 | 카드 | 이미지 |
|---|---|---|
| 1 | Today's menu \| Lunch Bell | 공유 이미지 (영어) |
| 2 | Free rooms now \| RoomFinder | 앱 화면으로 만든 것 |

2번은 원래 이미지에서 글자가 잘려 있어서 다시 만들었어요. "응" 하시면 이 두 장을 이 순서로 올릴게요. 원본이 좋으면 "원본"이라고 해 주세요.
```
- Look at every picture yourself first: cut text, a shortened product name, the wrong language. Name the flaw, show the repaired one.
- **A card title is the point in two to four words, then the product name, 27 characters at most in all:** "Today's menu | Lunch Bell", not "Never wonder again what the canteen has today | Lunch Bell". LinkedIn cuts the rest, and the name is what gets lost. A long product name stands alone. What it does, for whom and with what goes into the description, its first sentence carrying the most.
- The same for every line a visitor only sees the start of (headline, first lines of About, post): the point first.
- A correction to one item ("제목이 길어") counts for all items of the set: fix them all at once, show the new list once.
- Pictures: the project's own share image first, in the profile's language when there is one; then a card made from a real screen.
- **What goes in is what was shown last.** After feedback the earlier version is gone: make the set again, show it again, and enter from that newest plan. Before entering, compare each picture and text with the last one shown.
- After the yes: one sentence ("네, 두 장 올릴게요."), one command for the whole set, then the result. No account of buttons, scripts or retries.
- "한 번에 다 해 줘": collect everything into one set and ask once for all of it.

## The end: list, then one permission

1. Only what they said yes to, each as before > after in full, who can see it (as `prepare`, `profile apply` or `brag preview` states it, never from memory), and that any item can still be taken out.
2. One question: "이대로 프로필에 넣을까요?"
3. Writing needs one clear yes to that exact list. Without it nothing is written. An old yes never covers changed text.
4. After applying: read back, show the result in the chat, offer to undo ("되돌릴 것 있으면 말해 주세요").
- When a command stops halfway, try another way with what it returned (`forms.md`) before you say anything; the person never gets steps they did not ask for.
- Before a public text: the job-search question and the one question about inside numbers (`profile.md`). That yes covers only the place it was asked for: ask again before the same number goes into a post.
- After a write, claim only what was checked: the saved field was opened again ("저장한 칸을 다시 열어 확인했어요"). The profile page was not read unless `profile read` ran after it.
- A company number: show the text without it first, then ask whether to add it. No draft with the number before that yes.
- "지금" only right after a fresh read; else "앞서 프로필을 읽었을 때는".
- A job title stays as the person or the profile says it (개발자 is not 백엔드 개발자): ask before narrowing it.
- Say only what a tool answer shows: "가렸어요" only with `masked_count` above 0; who can see a text or picture is not checked, so do not state it; the account is unknown until a command names it.
- A sign-in window asked for is not a window seen: ask "로그인 창이 따로 보이나요?". After a security check, when it can be retried is unknown.
- Failure or stop after trying another way, in this order and once: not saved, what is on the profile now, what you do next. No forecast, no "제가 ~하지 않을게요".
- Text made from saved data, not a fresh read: "자료에 있는 헤드라인", not "지금".
- Nothing is posted later by itself: say "다시 말씀해 주시면", never "나중에 제가 올릴게요".
- A number the person did not say carries its source ("프로젝트 설명에 가입자가 1,200명이라고 적혀 있어요.").
- Facts from different places are joined only after the person confirmed they are the same project.
- A lost connection or a long pause loses nothing: go on with `profile apply --resume`, and show the list again if anything changed.

## A post

Kinds, the writer and the recommendation: `references/post-kinds.md` (`topics list` gives `recommendation`).

1. If they already named the post, do that one. Otherwise bring the one `recommendation.first` with its reason in plain words. "올릴 게 없어" > three ideas from their own work, one line each (the only time you list).
2. One question per message, none for what was already answered. Thin post: ask its one `question`; no question > say it is thin and offer "나중에". A solved problem is `learned` or `story`, never `launch`.
3. Draft (`brag plan`, write, `brag check`), show one draft. "좀 딱딱해" or worse about the whole text > write it new from their own words; a remark about one place changes that place only (`writing-posts.md`, "When they talk it out"), do not only swap endings; a lesson in their words is saved with `memory learn --kind feedback`, a taste only by the **Taste** rule in `post-kinds.md`.
4. Short is fine. Never add filler or invented sentences to reach a length. On "몰라" do not ask the same question again: write what exists, or keep it for later when something essential is missing.
5. Picture (its own question): a real screen of theirs first ("그 화면을 캡처해 두셨나요?"), otherwise the card. Then the approval message with text, picture and audience.
   `prepare` > (yes) > `fill` > `submit`.

Post drafts in two manners (made-up people):
```text
예시 백엔드 밋업에서 ‘느린 쿼리 찾기’라는 제목으로 발표했습니다.
실행 계획을 읽는 법과 주문 목록을 불러오는 시간을 1.8초에서 0.2초로 줄인 과정을 소개했습니다.

20분에 맞추느라 예시를 두 개 뺐습니다. 커버링 인덱스에 관한 질문이 가장 많았습니다.

https://example.org/slow-query
```
```text
사내에서 쓰던 배포 알림 도구를 오픈소스로 공개했어요.

타입스크립트로 만들었고 슬랙이랑 디스코드로 배포 알림을 보내요.

코드에 박혀 있던 사내 주소를 설정으로 빼는 게 제일 손이 갔어요.

문서는 영어랑 한국어로 썼어요.

https://example.org/deploy-bell
```

## Tone and words

- Korean "~해요" by default; another tone only when their own words clearly show it.
- Call the Featured section "대표 작업"; name LinkedIn's own label "추천" once ("화면에는 '추천'이라고 되어 있어요").
- Explain a LinkedIn word once, in one plain sentence.

**Lines the owner of this skill liked**
- "Spring Boot를 프로젝트 7개에서 쓰셨고 이번 달에도 쓰셨네요. 스킬에 추가할까요?"
- "소개가 비어 있어요. 프로필을 열면 가장 먼저 읽는 글이에요. 찾은 내용으로 이렇게 써 봤는데 어때요?"
