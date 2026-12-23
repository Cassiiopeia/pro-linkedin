# How people write Korean posts, and what gives a machine away

Read before any Korean post of more than a few lines. Measured on 2026-12-24 (issue 276): posts by people, most from before ChatGPT, next to
posts current Claude models wrote on the same subjects. Small samples: a direction, not a law. Lists of "AI words" on the web are mostly about
older models and are often wrong today.

## 1. The person's own voice wins over this page

- `voice show`, `memory recall`. Nothing there: `read posts`, then open each post in full: `https://www.linkedin.com/embed/feed/update/urn:li:activity:<number>`.
- Note the base ending, the marks (! :) emoji), the length of a paragraph, how they open and close, whether they joke. Keep it: `voice set`, `memory learn`.
- Trust the posts they wrote themselves and what they type in this chat. A post an agent wrote for them is not their voice.
- No posts: ~습니다 as the base, with section 3.

## 2. Ask for a lot, once

Before the first draft send one open invitation, not a form: "어떻게 시작하게 됐는지, 어떤 점이 가장 답답했는지, 지금은 어떤 마음인지 생각나는 대로 편하게 말씀해 주세요. 길어도 괜찮아요."
The more they talk, the less you make up. Already said a lot: do not ask, use it. A detail nobody told you (a night, a remark, a number) stays out.

## 3. What people do more than models

| | People | Models |
|---|---|---|
| Two or more sentences of 60+ characters, joined with ~고, ~며, ~지만 | nearly all | few |
| An ! or :) or ㅎㅎ, a remark in brackets, a trailing .. | nearly all | few |
| 많은, 정말, 너무 | 57% have 많은 | 12% |
| ~할 수 있는, ~할 수 있었습니다 | 76% | 32% |
| ~로서, 다양한, 통해, 앞으로 | about 25% each | almost none |
| 부탁드립니다, 많은 관심 | 23% | 5% |
| ~하고 싶습니다 (per 1,000 words) | 8.8 | 2.9 |
| Loose spacing (한달, 해보고, 할수) | some | never |

So a plain, slightly worn sentence is human: "많은 분들이 써 보셨으면 좋겠습니다". Do not polish it away. Never add a typing slip on purpose.

## 4. What models do more than people

| | People | Models |
|---|---|---|
| Short, even sentences (longest one in a text, average) | 94 characters | 58 |
| Exact counts: 세 번, 이틀, 8명 (per 1,000 words) | 13.6 | 26 |
| Somebody's remark in quotes, then "라고" | 4% | 20% |
| Staging: 한참, 이틀, 새벽 | 4% | 27% |
| 솔직히 | 9% | 25% |
| ~더라고요, ~더군요 | 14% | 30% |
| ~구요, ~고요 at the end | 14% | 40% |
| 처음 | 23% | 65% |
| ~거든요 (per 1,000 words) | 0 | 2 |
| A가 아니라 B (per 1,000 words) | 0.7 | 2.9 |

Talking endings and 솔직히 are how a model plays human. One is fine if the person talks like that. Several together are a costume.

Also a machine: a witty last line on every paragraph; a wise sentence at the end; a product as the subject of every sentence
("projectX는 ~해 줘요"); one feature per paragraph; 직접 where nothing is lost without it; the words in `claude_words` (갈린다, 못 박다, 걷어내다, ~하는 구조입니다).

The numbers above find a machine text. They do not make a good one: never write towards them.

## 5. Particles and joints

- For each sentence: who does what? Choose 은/는, 이/가, 을/를, 에/에서 to fit that verb. The same subject goes on: leave it out. It changes: name it.
- After an English name the particle follows the way it is said in Korean: PR을, GitHub에서, CI/CD를, README가.
- Join by cause, result or order of time. The subject or the point changes: start a new sentence. Length is something to look at, never a target.
- The person is the subject ("저는", "저희는", or nobody), not the product.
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
- Not every post is a story of failure and growth. Never boast.

## 7. Order of work

1. One line: what should the reader feel or do?
2. Write with the person's words, manner and view, and only their facts. Put the paragraphs in the order that reads best; people tell things as they come to mind.
3. At most three features. Everything else goes behind the link.
4. Read it aloud. Rewrite what they would not say.
5. `story check` (or `brag check`). `reads_like_ai`: look at each sign in its place, then write the passage new. Never add a "!" or a long sentence only to pass.
6. Another model reads it when one is at hand (the owner of this skill found Codex good at Korean): give it the facts, the person's older post and this page, and ask what is dull and what sounds wrong.
