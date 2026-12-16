# The profile

Read when building or changing the profile. Flow and wording: `conversation.md`.

## Flow

1. **Sign in once.** `setup` > `doctor` > `login` (First run in SKILL.md). Never ask again while `login` says signed in.
2. **Look.** Gather what the user gave and what can be read. Level (beginner, junior, senior): ask only if the profile does not show it; never invent facts.
3. **Plan.** `profile check --input -` (score and gaps by level) > `profile text-plan` (headline, About facts) >
   `profile entries` (featured, projects, skills, experience) > `banner check` > `brag plan` for the 자랑하기 post.
4. **Show before and after.** Write the texts yourself, run `profile text-check`, `brag check`, `banner render`, `brag card`,
   `brag preview`; show old and new side by side, in Korean when the profile is Korean.
5. **Apply after one yes.** One summary of every change, one clear yes for that exact preview, then
   `profile apply --plan <file>` (prints the preview and a `confirm_code`) > `profile apply --confirm <code>` (no `--plan` there: with it the command only previews again).
   If it stops halfway: `profile apply --resume`, or `--resolve N:done|retry` for the step that stopped. Do not press
   anything in the browser by hand.
6. **Hand over the rest** (below), one item at a time.

`profile apply` needs `setup` > `doctor` > `login` done first. Everything before step 5 works on data you pass in and
changes nothing on LinkedIn.

## What the tool applies, and what is not proven

**What `profile apply` does now (proven only on the local test site):** post, award, certificate, education and featured
entries in one run, with a read-back per section and undo data per entry. **Refused on the real site until a learning run
proves them:** featured (labels not learned yet). **Not applied at all, tell the user to do these by hand:** headline,
About, banner upload, skills, experience edits and bullets (experience is not learned yet), recommendations.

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
| Headline, About, banner, skills, experience | No: the real edit forms have not been looked at yet |

Say which change the tool cannot do when that section comes up, and once in the approval message. Give the steps for one item, wait, then the next.
These steps are for the desktop site in English; labels and places may differ (not proven by this tool), so say so and let the
user tell you what they see. The user presses; you never do.

| Item | Steps |
|---|---|
| Headline | Me (top bar) > View Profile > pencil icon on the top card > **Headline** field > paste > Save |
| About | View Profile > pencil on the About card (no card yet: **Add profile section** > About) > paste > Save |
| Banner | View Profile > pencil or camera icon on the top picture > **Change photo** > pick the file you made (1584x396) > Save |
| Featured (대표 작업) | View Profile > **Add profile section** > Recommended > Add featured > Add a link (or post, media) > paste > Save |
| Projects | View Profile > **Add profile section** > Additional > Add projects > fill name, description, link > Save |
| Skills | View Profile > **Add profile section** > Skills > type one, pick it from the list, Save; repeat |

Give the text in its own block so it can be copied as is, and the full path of a picture file. After they say done, read the
profile again (`profile check`) instead of assuming.

## `profile apply`

One plan file (entries `{action, values}`, a `brag plan` result with `post_text`, or a `profile entries` plan). `profile apply --plan FILE` prints the preview and a code and sends nothing. After the user's one yes: `profile apply --confirm CODE` runs the entries one by one through the same guarded prepare, fill and submit (account check before every write), reads each section back once, and returns undo data per entry, seconds and page loads. A stop (check, limit, unknown result) saves the plan: `profile apply --resume` goes on with the entries left; an entry whose result is unknown is never sent again (`--resolve N:done|retry` after looking at the site). Entries without a proven recipe (`featured-add` so far) are refused on the real site until a learning run proves them.

**Undo one entry:** each finished entry has `undo` `{action, values}`; run exactly that with `prepare` > `fill` > `show` the user > `submit --confirm`, one yes for that entry. `profile apply` itself does not undo. Featured cannot be undone by the tool (no `featured-delete` action yet): the user removes it by hand. A post that announces an award is a separate entry: ask whether it goes too (`post-delete`). `read featured` is not available; featured is checked by the apply read-back only.

## Input shapes (JSON on stdin, `--input -`)

Facts, plan and level are always JSON you build from what the user said; copy the shape, never add facts.
- `profile text-plan`: `{"level":"junior","facts":{"role","company","skills":[...],"project","proof":["result with number"]}}`
- `profile text-check`: the same plus `"kind":"headline"|"about"`, `"variants":[...3 texts...]`, optional `"banner_text"`
- `profile entries`: `{"level","wanted":{"featured":[{"title","description","source"}],"experience":[...]},"current":{section:[...]},"remove":{section:[...]}}`; `wanted`, `current`, `remove` are objects keyed by section (featured, projects, skills, experience); fields per item: featured `title, url, description`; projects `name, description, url, start_date, end_date`; skills `name` (or plain text); experience `title, company, start_date, end_date, bullets` (list); every item also needs `source` (the user's own words); other fields are refused. The skill certificate goes through the `cert-add` page action, not here
- `brag plan`, `brag check`, `brag card`, `brag preview` shapes: `posts.md`
- Plan file for `profile apply`: `{"entries":[{"action":"post","values":{"text","image":"<card png path, optional>"}},{"action":"award-add","values":{"title","issuer","month":"11","year":"2026","description","image"}},{"action":"cert-add","values":{"name","organization","month","year"}},{"action":"education-add","values":{"school","degree","start_year","end_year"}},{"action":"featured-add","values":{"title","url","description"}}]}`, or `{"brag_plan":<brag plan answer>,"post_text":"..."}` (gives the post and its award or certificate entry; `issue_date` becomes month and year). A `profile entries` plan is accepted, but only its add rows for these sections run.
- `profile text-check`: the 3 variants must start with different words and may not add a title or number the user did not give (`리드`/lead counts as a title) (`variants_too_alike`, unknown title).
- `profile check`: `{"headline","about","experience":[{"title","company","lines":[...]}],"featured_count":0,"skills":[...],"awards":[{"title"}],"certification_count":0,"education_count":0,"post_count":0,"recommendation_count":0,"has_custom_photo":true,"has_custom_banner":false,"years_of_work":8}`; pass `--level` when the user said it (without it the level is guessed).
- In `profile entries`, every number in an item's `description` or `bullets` must be in that item's own `source`.
- `banner check|render`: `{"template":"topic","text":"at most 5 words","ground":null}`
- If a command answers `bad_input`, read its `next`; do not read the source.

## Writing the headline and About

`profile text-plan` gives the level's limits and structure and what to ask when proof is missing; **you write 3 variants** (angles: result first, who first, what next) in the user's voice, then `profile text-check` tests them. Show the one you recommend; another only when asked or after two dislikes; the user picks; nothing changes on the profile without the yes.

- Facts only: every number, title (senior, lead, staff ...), school and company comes from the user. A level never earns a bigger title; beginners show a project, not a role they do not have.
- Headline: 25-220 characters (the upper number is a third-party value). Role, tools, one proof; the banner line must not repeat it word for word (`banner_text` in the check).
- About: the point in a short first sentence (only the first lines show before "see more"; length limits are level-based and third-party), short paragraphs, no "passionate", no boasting words, no list of every job (senior).
- Examples per level, 3 variants each, tested: `profile-text-examples.md`.
