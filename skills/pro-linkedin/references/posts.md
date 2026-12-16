# Writing a 자랑하기 post

Read before writing a post. Which kind to write: `post-kinds.md`. Flow and wording: `conversation.md`; per type examples: `post-examples.md`.

`brag plan` gives the checked facts and the structure; **you write the post**, in the user's own voice when `memory recall` knows it (tone, endings, words they use). Then `brag check`, then `brag preview`. Nothing is published before the user's yes.

Rules for every type:
- First line: one concrete moment (a scene, not the news); no scene known: the number or the result. Short: it is all LinkedIn shows before "see more".
- Short paragraphs, one blank line between. Plain sentences, never "label: value" lines.
- One honest difficulty, told once (not in the first line and again later), with how it was solved, then what was learned. Thanks only to people the user named; tag nobody else.
- Every number, date, name and link comes from the facts. Never add a detail the user did not give (a time of day, a count, a feeling they did not say); `brag check` catches digits, names and links, **you** keep the rest honest.
- Add nothing the person did not say: no cause, no time order. "그래서", "그 뒤로", "~때문에", "이후" only when they said that link themselves. thought and belief: episode and own words stand as two plain sentences side by side, the own words exactly as said.
- No emoji pile (at most 2), no boasting words (최고, 대박, 엄청난 ...), no sales tone. One question per message for what is missing (`ask_for_better_post`); unanswered ones are left out, never invented.

Card and preview: `brag card --input - --out card.png` makes the own 1200x627 card (type chip, large result line, project, date, photo or screenshot, on the same ground as the banner); `brag preview --input - --out page` writes one Korean page (`.html` and `.png`): the post with the card, the profile entry with Korean field names, what "예" does and how to undo it. Show that page, not the JSON.

## Input shapes (JSON on stdin, `--input -`)

- `brag plan`: `{"type":"launch","language":"ko","facts":{"what","how","hard","solved","learned","date","link"},"card":{"headline","project"}}`; `brag check`: `{"text","facts"}` (every number and date in the text must also be written in `facts`; use the same facts as in `brag plan`, because `brag preview` reads the plan's); `brag card`: `{"card":{...}}` as in the plan's answer (the whole `card` object with its chip, not only headline and project); `brag preview`: the plan's answer plus `"text"`
- Needed facts per `brag` type: award, certificate, job `what` + `organizer`; launch, talk, learned, small `what`; story `what` + `moment`; thought, belief `what` + `own_words` (the user's words, as said). A link in the post must be in `facts.link` at `brag plan`. Post length 10-1200 characters, short and true is fine (Korean). Dates as `2026-11`.
- `brag plan` `facts.what` becomes the award or certificate title in the profile entry (a separate `title` fact is dropped); put the exact name there. `brag_plan` and `entries` may be in the same plan file; `entries` come after the brag post and section entry.
- `facts.team` (team size) is accepted. Any other key outside these shapes is not used and comes back named in `warnings`.
- The user asked for a post only: add `"is_post_only": true` to the `brag preview` input, so no profile entry is shown or added.
