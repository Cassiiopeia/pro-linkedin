# All actions

| Task | Commands |
|---|---|
| What can be done | `actions`, `show <page action>` (post, cert-add ...; not for `profile` or `brag`) |
| Publish or change | `prepare <action> --input -` (JSON on stdin) → show preview, one yes → `fill <draft>` (checks the form against it) → `submit <draft> --confirm <code>` |
| Read | `read honors` · `read certifications` · `read comments --url <post>` |
| Look anything up (feed, profiles, companies, search, messages) | `view <target>`; see `viewing.md` |
| Own account | `read posts` · `read post-stats [--url <post>]` (latest post without it) · `read viewers` · `read notifications [--limit 20]` |
| Who sees a new post | `post` fields `visibility` (anyone, connections) and `comments` (anyone, connections, off; a connections-only post takes connections only); defaults from `config set --key post_visibility` / `post_comments` (both `connections`) |
| Change the text of a post that is out | `post-edit` {activity, `replace`: [{old, new}]} or {activity, text}; the preview shows only the changed paragraphs; pictures stay (LinkedIn does not let them be changed) |
| Delete your own | `post-delete` {activity, quote} (ids from `read posts`) · `comment-delete` {url, author, quote} |
| What was confirmed on the real site, section by section | `actions` (`sections`: command and date, or `not proven`; the source is `linkedin_ops/proof.json`) |
| See or change a limit | `limit show` (value, until when, what comes back, range, used) · `config set --key daily_limit --value 30 --until today --said "THEIR WORDS"` (`--until today`, `YYYY-MM-DD` or `"YYYY-MM-DD HH:MM"`; without it the value stays). Stored in `config.json` under `limits`; editing the file by hand works too |
| How long things took | `history --times` (per command: median and longest seconds, output size) · `history` (changes in the last 24 hours against `daily_limit`, `page_loads_left`) |
| Did the site change | `doctor --site` (looks for the first control and opens each form that has an address; presses nothing; `not_checked` names the sections that open only by a button) |
| How the network writes (off by default) | `config set --key audience --value on` → `audience run --limit 80` (kinds of post, topics, length; ads left out) |
| Sources and backlog | `writing set --key sources --value github,sessions` → `topics refresh` → `topics list` |
| Tell a fact | `topics add --title "..." --category milestone` |
| Series and calendar | `series add --name "..." --ids a,b` → `series calendar` |
| Voice | `voice set --key tone --value "..."`, `voice set --key rules --value "..."` |
| Announce what the user is proud of (자랑하기) | `brag plan --input -` (facts, structure, profile entry) > you write the post > `brag check --input -` > `brag card` / `brag preview` (see Writing a 자랑하기 post); nothing is published |
| Headline and About, 1 or 2 versions | `profile text-plan --input -` (level, facts) > you write 1 or 2 versions > `profile text-check --input -` (`kind` headline\|about; see Writing the headline and About) |
| Plan featured, projects, skills, experience entries | `profile entries --input -` (JSON: `level`, `wanted`, `current`, `remove`; gives add / edit / reorder / delete entries with undo data, what the level left out, what was refused, questions for a thin section; every entry says it is not yet proven on the real site) |
| Make a profile banner (1584x396) | `banner check --input -` / `banner render --input - --out file.png` (spec: `template` proof (needs `proof_image`; without a screenshot use person or topic) \|person\|topic, `text` of at most 5 words (broken into 2 lines by meaning; or give `lines`), optional `ground` picture, `proof_image` = the user's own screenshot; checks the text against the photo zone and the 375 px phone crop; the words of plain `render` can sit under the photo in a narrow browser window, those of `directions` stay clear of it) |
| Offer three banner directions to choose from | `banner directions --input - --out folder` (`text` of at most 5 words, `line` optional short proof line for A, `proof_image` = their own screenshot for C, `proof_focus` = `{x, y, width, height}` in its pixels: look at the screenshot and point at the one or two rows or the app title that say the most, `height` ending at a row edge so no row is cut in half; default is its top); say `why_suggested` in one line and every `left_out` reason (text shrinks from 92 to 48 px to fit; below that the direction is refused), show each `preview`, the person picks; nothing is saved before the pick and a yes |
| Make Featured tiles (1200x627) from their own screens | `banner tiles --input - --out folder` (`{"color":"#rrggbb","tiles":[{"screens":[1 or 2 files],"title"?:at most 4 words}]}`; one tall screen, height 1.7 x width or more, with a title: title left in up to 2 lines, screen right); look at each screen for names, mail addresses, chats or other people's data, say what you see and ask before going on (nothing is blurred or changed); show `sheet` (each tile also at card size); each `tile-N.png` is the `picture` of its card in `featured preview` |
| Score the profile against its own level | `profile check --input - [--level beginner\|junior\|senior] [--lang ko\|en]` (JSON snapshot in; level, score of 100, gaps in plain words, questions out) |
| Check a draft or a comment before showing it | `check --input - [--said "their own words"]` (its `learned` lists the lessons from memory; `ad_check` says if it sounds like an ad: DM bait, comment bait, selling, vague claims, with a reason per hit) |
| Lessons from the user's edits | `memory recall` · `memory learn` · `memory forget --id` · `memory tidy` (see Writing memory) |

## A post with several pictures

`post` takes `images`: a list of picture files in the order they show (`image` is the short form for one). The preview lists them
by number; `fill` puts all in at once and reads the order back; `submit` answers how many show and the post's address.

The user picks from photos: `photos FILE...` makes one numbered sheet (`picture`, attach it) and `list` (number > file). They say
the numbers in order; put `"pick": "3,1,5"` in the `post` input instead of `images`. No script of your own for this.
Attach the sheet to the chat, not only as a window on the computer. With it: one line per number on what is seen, a recommended
order of at most 4, and which ones show other people's faces or names large (better left out; the user decides).

Up to 20 pictures, JPG, PNG, GIF, WEBP or HEIC. `prepare` makes the copy LinkedIn takes: HEIC becomes JPG, anything over 5 MB or
36 megapixels is made smaller, a picture that fits is left byte for byte. `note:` lines in the preview say so, and say when the feed
shows only the middle (outside 3:1 to 4:5) or a picture is small. Exchange or add one after filling: `fill <draft> --pick "..."` (or `--images FILE...`) refills the whole
set as a new draft and drops the old one; show the new preview. The original file goes in: never crop or retouch unless the
person asks. When they pick one you advised against, use it, without a second remark.

One video: `"video": "FILE"` instead of `image`/`images` (MP4, MOV, WEBM or MKV, up to 100 MB; not together with pictures).
`prepare` reads length and size and returns `first_frame`: attach that picture with the preview, plus file name, length and size.
LinkedIn uploads it only after the press, so `submit` can take minutes for a large file: say so before it, run it in the background
and leave the window open (it stays while a command runs). Without a command the window closes by itself after 10 minutes
(30 while a sign-in or check is showing); a filled form that was not submitted is then gone: `fill` again. LinkedIn does not state a length limit; when it refuses the file, `fill` returns its own words.

After `submit`, `post_check` is the post's own page against the draft: tell the user `post_url` and what was checked
(text, number of pictures, order, audience; for a video whether it is there). `differs` or `not_checked`: say which, do not ask them to check what is `same`.

## A post with a link

A link card (the picture and title under the text) is made by LinkedIn, not by this tool. `fill` answers `link_card` for a post
with a link (also a domain without `http`) and no picture or video: `attached`, `not_seen`, or `not_checked`. On `attached` it also answers `link_card_text`, the words on the card: show them with the preview, since the linked page wrote them; `submit` stops with `page_changed` when they differ. Say a card is there only on `attached`, and nothing about the card of a published post: it is not read back.

## Audience and deletion

The preview lists `visibility` and `comments`; both are set on every post and read back before the button. LinkedIn
remembers the last choice, so the user's next hand-made post starts with it — say so when it differs from `anyone`.
Deletion cannot be undone: show the preview, and get a yes for that exact post or comment.

## Not yet verified on the real site

A text post to connections and its deletion were run once on the real site (2026-12-15, English interface), an image
post on 2026-12-22 (#42), a comment on an own post and its deletion on 2026-12-24, a 5-second video post and its deletion on 2026-12-24. Not yet run (reply does not open, #305): reply, the profile actions, the media window after upload, large videos, document
attachments, and the Korean interface. Who reacted to a post is not read yet.
Treat the first real use of an action as a trial.

## Comments and replies
Write them as `writing.md` says, run `check` on the text (pass `--said` with the person's words), show it, then `prepare`.
