# Writing a 자랑하기 post

Read before writing a post: `writing.md` and `writing-posts.md` (how to write). Which kind: `post-kinds.md`. Flow: `conversation.md`; examples: `post-examples.md`.

`brag plan` gives the checked facts; **you write the post** in the user's own voice (`memory recall`, their earlier posts, what they typed). Then `brag check` (add `"said"`: their earlier posts and what they typed, so their own habits pass), then `brag preview`. Nothing is published before the user's yes.

- No fixed structure. Tell what happened and stop when the facts end. A one-sentence post is fine.
- Every number, date, name and link comes from the facts. Never add a detail the user did not give (a scene, a time of day, a count, a cause, a feeling, a lesson, thanks); `brag check` catches many, **you** keep the rest honest.
- "그래서", "그 뒤로", "~때문에", "이후" only when they said that link themselves. thought and belief: the own words exactly as said.
- Tag nobody the user did not name. At most 6 emoji, and only when the person uses them, no boasting words, no sales tone. One question per message for what is missing; unanswered ones are left out.

Card and preview: `brag card --input - --out card.png` makes the own 1200x627 card (type chip, large result line, project, date, photo or screenshot, on the same ground as the banner); `brag preview --input - --out page` writes one Korean page (`.html` and `.png`): the post with the card, the profile entry with Korean field names, what "예" does and how to undo it. Show that page, not the JSON.

## Input shapes (JSON on stdin, `--input -`)

- `brag plan`: `{"type":"launch","language":"ko","facts":{"what","how","hard","solved","learned","date","link"},"card":{"headline","project"}}`; `brag check`: `{"text","facts"}` (every number and date in the text must also be written in `facts`; use the same facts as in `brag plan`, because `brag preview` reads the plan's); `brag card`: `{"card":{...}}` as in the plan's answer (the whole `card` object with its chip, not only headline and project); `brag preview`: the plan's answer plus `"text"`
- Needed facts per `brag` type: award, certificate, job `what` + `organizer`; launch, talk, learned, small `what`; story `what` + `moment`; thought, belief `what` + `own_words` (the user's words, as said). A link in the post must be in `facts.link` at `brag plan`. Post length 10-1200 characters, short and true is fine (Korean). Dates as `2026-11`.
- `brag plan` `facts.what` becomes the award or certificate title in the profile entry (a separate `title` fact is dropped); put the exact name there. `brag_plan` and `entries` may be in the same plan file; `entries` come after the brag post and section entry.
- `facts.team` (team size) is accepted. Any other key outside these shapes is not used and comes back named in `warnings`.
- The user asked for a post only: add `"is_post_only": true` to the `brag preview` input, so no profile entry is shown or added.
