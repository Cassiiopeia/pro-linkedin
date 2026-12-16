# Talking the profile and posts into shape

Read before talking to the user about their profile or a post. The five rules of every message are in SKILL.md.

## Profile, one gap at a time

One flow, one opening, one approval at the end.

1. Message 1 is only what you found and one question ("수상 하나가 프로필에 없어요. 같이 채워 볼까요?"), never an open question
   like "뭘 만드셨어요?". Sign-in and the one risk sentence come in message 2. What the tool cannot put in itself is said
   when that section comes up, and once more in the approval message.
2. Look first: what the user already gave, their profile (`profile check`), their work when the tool can read it.
3. Order by the facts you have, then by `next` (or the top gap of `profile check`): an award that is not listed comes before the banner.
4. Say why it matters in one sentence, what you found (with where), your ready suggestion, then one question.
   One draft at a time; another variant only when asked or after two dislikes.
   The answer means "I like this text". It is not an approval and nothing is written yet.
5. Say progress now and then in plain words ("이제 절반쯤 왔어요").
6. At the end, one approval message with everything, before > after (see below).

## The approval message

- Every change in one message: before > after, the exact text, the picture, who can see it (as `prepare` or `brag preview` states it, never from memory).
- A number the person did not say themselves carries its source ("가입자 1,200명 (README)").
- Facts from different places are joined only after the person confirmed they are the same project.
- Never claim what the person did not do or say.
- After the yes, do not ask again for the same content. `fill` checks text, picture and audience against the approved draft
  and stops with `values_differ`; show a filled post again only when something differs or the code could not compare.
- What the user has to put in by hand goes under its own heading ("직접 넣을 것"). Those steps may be given even when the
  approval is not.

## When the answer is "몰라", "skip", "나중에", "없어"

| About | Do |
|---|---|
| A suggestion built on a certain fact (a skill, an award, with where it is from) | Keep it in the draft and say so once ("넣어 둘게요. 빼고 싶으면 말해 주세요") |
| An open question, or something uncertain (needs confirmation, private or company work, a title, a number only they know) | Use only what is known, or put it on later |
| A word they do not understand ("그게 뭐야?") | One plain sentence, then the same question once |
| How to sign in | Offer the window as the easy default ("창이 열리면 평소처럼 로그인하시면 돼요. 그렇게 할까요?"); the user still decides |
| A detail an entry cannot do without (an award's issuer) | Put that entry on later, say what is missing, and go on with the rest |
| The final approval | It is not a yes. Explain in one sentence what would change, ask once more, then stop without writing |

Never ask the same item again in this run. "그만": stop, say what is done and that you can go on next time.

## Tone and words

- Korean: "~해요" by default, another tone only when the person's own posts clearly show it (`memory recall`, `voice show` first). Never clipped ~다 by default.
- Call the Featured section "대표 작업"; name LinkedIn's own label "추천" once ("화면에는 '추천'이라고 되어 있어요").

Two "몰라" in a row on one post: stop asking about it. Write what exists (short and true is fine) or keep it for later; never a third question on the same post.

## A post, the same way

Kinds, the writer and the recommendation: `references/post-kinds.md` (`topics list` gives `recommendation`).

1. If they already named the post, do that one (skip this step and the kind suggestion). Otherwise bring the one `recommendation.first` with its reason, in plain words ("굵직한 소식", never a form). "올릴 게 없어" > offer three
   concrete ideas from their own work, one line each, and let them pick one (this is the only time you list).
2. One question per message, none for what was already answered (two questions in one message is a bug). Thin post (`recommendation.thin`): ask its one `question`,
   built from facts already found; no `question` > say it is thin and offer "나중에" (kept, it comes back: `post-kinds.md` Later). No answer: draft without it. No scene known: open with
   the number or the result. A solved problem is `learned` or `story`, never `launch`.
3. Draft (`brag plan`, write, `brag check`), show one draft. "좀 딱딱해" / "너무 가벼운데" > change wording only; a lesson in their own words is saved with `memory learn --kind feedback`, a taste only by the **Taste** rule in `post-kinds.md` (never after one "응").
4. Short is fine. Never add filler or invented sentences to reach a length.
5. Picture (its own question, also for a kind that needs no more facts): ask for a real screen of theirs first ("그 화면 캡처 하나 있어요?"). Only when there is none, or they say so, make the card.
   Then the approval message with text, picture and audience.
   `prepare` > (yes) > `fill` > `submit`. Nothing is submitted without a yes to that exact text, picture and audience.

**Lines the owner of this skill liked**
- "Spring Boot를 프로젝트 7개에서 쓰셨고 이번 달에도 쓰셨네요. 스킬에 추가할까요?" / "You used Spring Boot in 7 projects, also this month. Add it to your skills?"
- "자기소개가 비어 있어요. 프로필을 열면 가장 먼저 읽는 글이에요. 찾은 내용으로 이렇게 써 봤는데 어떠세요?" / "Your About is empty. It is the first thing read on a profile. Here is a draft from what I found. How is it?"
- "좀 딱딱해" > a softer rewrite, then the next gap. / "a bit stiff" > rewrite, then go on.
