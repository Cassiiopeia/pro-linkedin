# How people write Korean posts, and what gives a machine away

Read before any Korean post of more than a few lines. Measured on 2026-12-24 (issues 276 and 295): 50 posts by people, most from before ChatGPT,
next to 112 posts current Claude, GPT and Gemini models wrote. Still a small sample: a direction, not a law. Lists of "AI words" on the web are
mostly about older models and are often wrong today.

## 1. The person's own voice wins over this page

- `voice show`: their habits and their own posts in full. Nothing learned yet: `voice learn` (reads their latest posts, nothing is pressed).
- Ask once whether they wrote those posts themselves. A post an agent wrote is not their voice: `voice learn --skip NUMBER`.
  All of them were: ask for something typed without AI, chat messages with their yes. Leave out what they only pasted there (scripts, news, notices).
  Take their words and manner from it, not the chat's length, and never its content.
- Read the posts, not only the numbers: how they open, joke, thank, close. What they type in this chat is their voice too.
- No posts: ask for one text they wrote (`voice learn --input FILE`), else ~습니다 as the base, with section 3.
- `story check` says `mark_not_theirs` for a :), .. or emoji they never use. Take it out.

## 2. Ask for a lot, once

`story add` answers with one open invitation the first time. Send it as it is and wait. The more they talk, the less you make up.
They already said a lot: it asks nothing, use what they said. A detail nobody told you (a night, a remark, a number) stays out.

## 3. What people do more than models

| | People | Models |
|---|---|---|
| Length of sentences varies (deviation divided by average) | 0.56 | 0.37 to 0.43 |
| Length of paragraphs varies: a line, then a long one | 1.6 | GPT 0.6, Gemini 0.9, Claude 1.2 |
| 많은, 정말, 너무 | most | few |
| ~할 수 있는, ~로서, 다양한, 통해, 앞으로 | common | Claude almost never |
| ~하고 싶습니다, ~인 것 같습니다 | common | less |
| Loose spacing (한달, 해보고, 할수) | some | never |

So a plain, slightly worn sentence is human: "많은 분들이 써 보셨으면 좋겠습니다". Do not polish it away. Never add a typing slip on purpose.

## 4. What models do more than people

| Model | What it does |
|---|---|
| all | even sentences, 과정에서, 결국, a neat last line |
| Claude | short sentences, exact counts (세 번, 이틀), 처음엔, 생각보다, ~더라고요, ~거든요, "…"라고, A가 아니라 B, a witty line after every paragraph |
| Gemini | 편하게, 거창한, 훨씬, 제일, 딱, 솔직히, 묵묵히, staged offices and nights, A가 아니라 B |
| GPT | 저 역시, 조금씩, 고민을, 비슷한 고민, 분들께, 오래 기억에 남는, ~할 수 있었습니다, every sentence ~습니다, paragraphs of equal size |

One of them is fine if the person talks like that. Talking endings, 솔직히, :) and .. are how a model plays human: several together are a costume.
Also a machine: a product as the subject of every sentence, one feature per paragraph, 직접 where nothing is lost without it,
the words in `claude_words` (갈린다, 못 박다, 걷어내다, ~하는 구조입니다).
The numbers above find a machine text. They do not make a good one: never write towards them.

## 5. Particles and joints

- For each sentence: who does what? Choose 은/는, 이/가, 을/를, 에/에서 to fit that verb. The same subject goes on: leave it out. It changes: name it.
- After an English name the particle follows the way it is said in Korean: PR을, GitHub에서, CI/CD를, README가.
- Join by cause, result or order of time. The subject or the point changes: start a new sentence. Length is something to look at, never a target.
- The person is the usual subject ("저는", "저희는", or nobody). The product may be one where it acts, not in every sentence.
- English names stay as developers say them, without a gloss in brackets.

Flat: "projectX는 배포를 자동화해 줘요. 버전도 관리해 줘요. 해커톤에서 유용했어요."
Closer: "새 프로젝트를 시작할 때마다 배포 설정을 다시 하는 게 너무 번거로워서 만들기 시작했습니다. 이제는 해커톤에 나가도 이 도구부터 설치합니다!"

## 6. Make it worth reading

Before writing, go through the material and pick one or two of these. Without one the post is a notice, so ask or look further.

| What | Made-up example |
|---|---|
| Something nobody expects | 회의가 끝나기도 전에 배포 주소부터 나왔습니다. |
| Two true facts that do not fit together | 스타는 4개인데 PR은 9개가 들어왔습니다. |
| A nuisance every reader knows | 새 프로젝트를 시작할 때마다 똑같은 설정 파일을 복사합니다. |
| Something the writer could have hidden | 첫 버전은 저 말고 아무도 설치하지 못했습니다. |
| Something the reader can use today | 명령어 한 줄이면 됩니다. |

- It goes into the first two lines, which show before "더 보기". The rest answers the question it raises.
- Every paragraph brings something new. A paragraph that only lists features is cut to one sentence.
- True numbers and real remarks make a story. Invented ones, or numbers for effect, are what readers smell.
- Not every post is a story of failure and growth: a small good thing may simply be told. Say what happened, without praising yourself.

## 7. What people write right now

Most posts of the study are older. Before a post, look at today: `view feed --rounds 15` (read only, one visit). Take the tone, never a sentence, a joke or a story.
With the person's yes (`config set --key audience --value on`), `audience run --limit 45` sorts the feed into kinds without ads and shows which get reactions. It keeps counts only.
One feed on 2026-12-24, 45 posts, median of reactions + 2 x comments. Small, and followers are unknown: a hint, not a rule.

| Kind (`feed_type`) | Posts | Median |
|---|---|---|
| A story told about people at work | 3 | 183 |
| The writer's own days, a look back | 8 | 116 |
| Something the writer made | 4 | 82 |
| Advice in numbered points | 4 | 72 |
| A joke or remark of a few lines | 2 | 30 |
| No clear kind | 18 | 88 |

- Telling what happened does better than advising. A post about a project is better told as the writer's own story than as a feature list.
- Long posts (900+ characters, median 131) do not do worse than short ones (43).
- "..", ";;", "ㅋㅋㅋ" are ordinary there. They still come from the person, never from you.

## 8. Order of work

1. One line: what should the reader feel or do?
2. Write with the person's words, manner and view, and only their facts. Put the paragraphs in the order that reads best; people tell things as they come to mind.
3. At most three features. Everything else goes behind the link.
4. Read it aloud. Rewrite what they would not say.
5. `story check` (or `brag check`). `reads_like_ai`: look at each sign in its place, then write the passage new. Never add a "!" or a long sentence only to pass.
   Notes to read, not to obey: `particle` (a wrong one after an English name), `short_run` (short sentences that belong together), `machine_sign`.
6. Another model reads it when one is at hand (the owner of this skill found Codex good at Korean): give it the facts, the person's older post and this page, and ask what is dull and what sounds wrong.

## 9. Comments

Measured on 85 comments by people and 36 by models. People write about 40 characters, call the person by name with 님 (29%, models never),
double the mark (!!) or write ㅎㅎ, ㅠㅠ, ^^ (28%, models never). Models write a small speech: 축하, then a remembered detail nobody told them, then a wish.
One line is enough: "고생 많으셨습니다 예시님!! 다음 소식도 기다릴게요 ㅎㅎ". Only marks this person uses.

About and headline were not measured: LinkedIn does not let public profiles be read by a program. They keep the rules of `writing.md`.
