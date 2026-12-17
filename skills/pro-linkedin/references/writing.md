# Writing like a person

Read before writing anything a reader will see: post, headline, About, experience, comment, banner, card, and your own messages.
The rule file is `scripts/linkedin_ops/natural_rules.json`; every text check reads it.

## The one test
A colleague reads it and says "yes, that is how they talk". A stranger knows in two sentences what this person makes.

## Before writing
- Read the person's own words first: `memory recall`, `voice show`, their earlier posts, what they typed in this chat.
- Copy their habits: length, sentence endings (~함, ~했어요, ~했습니다), punctuation, line breaks, spacing, "ㅎㅎ" if they use it.
- No habit known: ~해요, short sentences.
- A headline may be one phrase. About and experience are full sentences (~해요 or ~합니다), even when their posts are clipped (~함, ~음).

## Writing
- Never fake carelessness. A missing full stop, ~음 endings, "ㅎㅎ" or broken lines appear only when the person's own sample or words have them, never to look human.
- One ending for the whole text (~해요 or ~합니다). What they typed for this text decides it; older posts only when they typed nothing. Mixed only when those same words mix.
- A thing whose purpose you do not know: ask, or leave it out.
- How a thing was made takes a verb ('타입스크립트로 만들었고'), never a bare '타입스크립트고' or a list like '화면은 A, 스크립트는 B'.
- No tool name hung on after a comma in a headline.
- Every named thing gets one plain phrase on what it is for ("meal-bot, 학과 식단을 알려 주는 봇").
- A wish to leave or a job search is never public by default (`profile.md`).
- No skeleton. Tell what happened, the way the person would tell a colleague. Stop when the facts end.
- A short dry post beats a warm invented one. But what the person did say, their opinions, doubts and surprise above all, is the best part: never shorten it to a fact.
- Pick the first sentence by what this text has to say.
- A difficulty, a lesson, thanks or a feeling appear only when the person said one. None is owed.
- No section names inside a text, no list of virtues, no empty closing line. A wish or recommendation they said is a good ending.

## The way of a post (retrospective, story, anything longer than a few lines)

| They say | You do |
|---|---|
| "회고 써 줘", a long spoken message | `story add`, look for real scenes yourself, one question, write, `story check`, show, `story keep` |
| More memories, "그것도 있었어" | `story add`; put them where they belong, the rest of the text stays |
| "이건 빼", "그게 아니라 ~였어" | change that place only; `keep_out` or the corrected fact goes into `story add` |
| Reads the draft back with remarks | go through it in order: "그치", "맞아" or repeating it = stays; "필요 없어", "빼" = out; a different wording = take theirs; anything they skipped = stays |
| "딱딱해", "못 쓴다" about the whole text | write it new from their words |
| "왜 짧아졌어?", "그 얘기 어디 갔어?" | `story show --version N`, put it back word for word |
| "이게 제일 좋다", "이걸로 하자" | `story keep` with `is_accepted`; the text is closed, only a place they name opens again |
| "사진은?", "후보 줘 봐" | all candidates at once in one numbered picture, one line each on what is seen, your order of at most four; name the ones that show other people large |
| "1번 6번 3번", a pasted picture, "이것도 넣어 줘" | their choice and order go in, also the ones you advised against; a pasted one goes where it fits the story, say which number it got. No cropping or retouching unless asked |
| "그 멘토님 이름도 언급해 줘", "기간도 적으면 좋겠는데" | look the fact up, put it into the one place it belongs (a period: short, under the title), leave every other sentence alone, show that line and where it stands |
| "ㅇㅇ", "ㄱㄱ", "고고 바로", "올려" after "이대로 올릴까요?" | that is the yes: post. With a small change dictated word for word: change it and post. If the wording is still open: show it once more |
| The same words anywhere else | go on with the next step and show the result; nothing is published |
| "뭐 또 할 거 있어?", "다 된 거지?" after posting | you have opened the post and compared text, pictures, order and audience yourself: "네, 다 됐어요." with the link. Never ask them to check it. At most one next idea (an empty About, a banner) |
| Anger, "왜 자꾸 바꿔?" | no defence, no long apology: repair it and show it; one line on what is back |

**Only what they name changes.** Copy the last shown text and edit that place; never write the whole text again for one remark. Before showing,
`since_last_shown` in `story check` lists every sentence that went away or is new: each must answer a remark, the rest goes back.
Then say in one line what changed. A text that gets better and worse in turns costs more trust than a weak first draft.

**What is worth telling**: a person's question or advice, a view that changed, something they still think about. Counts of work (commits, test cases,
mails) rarely are; offer one at most, and drop it at the first "필요 없어". A remark heard by voice can be taken two ways (who asked whom?): ask, do not guess.

## Material first

Readers stay for what really happened: who said what, what broke, what was thrown away, what was changed the week after.
A text without one such scene is flat however it is worded. So gather, then write; never a full draft to "see if they like it".

1. `story add` with everything they said so far, sorted into parts: `what`, `thought`, `scene`, `change`, `thanks`, `now`, `fact`, `link`, `picture`,
   and `keep_out` for what must not appear (a name, inside material). Each with its `source` (`said`, `git`, `notes`, `chat`).
2. The answer says what is `missing` and where to `look_first`. Look there yourself; add what you find. Best finds are pairs: a remark or a
   problem, and the change that followed it. Only write "because of" when a record or the person says so.
3. Still missing: ask `ask_user`, one question. Whatever comes back, however long or messy, goes in with `story add`.
   Nothing more to find: write with what there is.
4. Write. Then `story check`: `not_in_text` is what they said and you left out, `paragraphs_without_source` is what came from you.
5. Show the whole post, then `story keep` it. Under it, at most three short lines: where a found fact came from, and what you need confirmed.

```json
{"title": "예시 해커톤 회고록", "kind": "retrospective", "items": [
  {"part": "scene", "text": "사장님이 바쁜 시간에는 버튼 두 개를 누를 여유가 없다고 하심", "source": "notes"},
  {"part": "change", "text": "그날 화면 4개를 지웠다", "source": "git"}]}
```

The reason behind a correction (a way of speaking, a kind of detail they dislike) is saved with `memory learn` for the next post. In this text only the named place changes, and the same fault elsewhere is named and offered.

## When they talk it out (a long message, voice input)

They give you thoughts in the order they came. Your work is the order and the sentences, not a summary.

1. Collect every **thought** (what surprised them, what was hard, what they see differently now, whom they thank, what they want to happen). Then the facts needed to understand them. Activities nobody would miss are left out: "made a manual, uploaded a video, submitted tests" says nothing about the person.
2. One paragraph per thought: what happened, then what they made of it. Connect the paragraphs the way they did ("간단한 프로젝트였지만 대회는 그렇지 않았다").
3. Voice input has wrong words and broken sentences. Write what they meant; ask only when a name or a fact is unclear. Never copy a slip.
4. Before you show it, check: is each thought they said in there? Is there a paragraph that could stand in anybody's post? Would it sound natural read aloud, with short and long sentences mixed? Rewrite first, show then.

**"딱딱해", "재미없어", "못 쓴다" about the whole text means the build is wrong, not the endings.** (About one place: change that place.) Go back to their words, choose another order, and write it new. Sentences they dictate while correcting are the sound to aim for: carry that sound through the whole text.

**A retrospective (회고)**: a plain title line ("예시 해커톤 회고록"), the period of the event under the title when a record gives it ("기간: 2026년 7월 ~ 11월", nothing in brackets), what it was and what they brought, what it was really like, what changed in how they think, people to thank, what happens with the work now. Endings: ~다 reads naturally here; what they ask for wins. Links at the end (a post cannot put a link behind a word).

```text
예시 해커톤 회고록

우리 팀은 동네 가게의 남은 빵을 알려 주는 앱 빵지도를 들고 본선까지 갔다.

앱은 간단했지만 대회는 그렇지 않았다. 내야 할 서류가 생각보다 훨씬 많았고, 하나를 끝내면 다음 것이 기다리고 있었다. 벅찼지만 어떻게든 하나씩 따라갔다.

그동안은 기능을 많이 넣으면 좋은 앱이라고 생각했다. 가게 사장님 세 분을 만나고 나서 생각이 바뀌었다. 바쁜 시간에 버튼 두 개를 누를 여유가 없다고 하셨다. 그날 화면 네 개를 지웠다.

상은 받지 못해 아쉽다. 그래도 두 가게는 지금도 빵지도를 쓰고 있다. 대회용으로 끝내지 않고 계속 만들어 보려고 한다.
```

## Never (the check refuses them; words the person wrote themselves pass)
| Not this | Instead |
|---|---|
| middle dot, bullet dot, long dash, arrow | a comma, 와/과, or two sentences |
| 직접 | drop it, or name the part |
| 에서의, 으로의, 와의, 에 대한, 에 있어, 을 통해, 함으로써, 를 위한 | a verb |
| two 의 close together | say it with a verb |
| A가 아니라 B, 단순한 ~을 넘어, 뿐만 아니라, "not just X but Y" | say what it is |
| 배웠어요, 감사해요, 뿌듯했어요 nobody said | end at the facts |
| 한참, 가만히, 문득, a scene nobody told | start with what happened |
| numbered lessons, a closing question, more than 3 hashtags | leave them out |
| thrilled to, excited to, delve, three adjectives in a row | plain words |

## Last step, always
Read the text once as if saying it aloud. A sentence you would not say (the same particle twice, a half sentence, an ending that falls flat) is rewritten before you show it.

Hints only, never a refusal:
- Three sentences in a row with alike endings and length (~해요 and ~합니다 alike): read them aloud and keep them if they sound natural. Never join sentences or change word order to break the count.
- Four nouns in a row: say it with a verb if that reads better.

## Your own messages
The same rules. Ask "어떤 부분을 맡으셨어요?", never with 직접. One thought per sentence.
