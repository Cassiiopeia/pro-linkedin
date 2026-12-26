# Entering something on the profile (`profile set`, `form`)

## Everything the user approved, with one command

1. `featured preview --input set.json` makes one picture of the set (`profile.md`), or `profile set --plan FILE` takes
   `{"entries": [{"section": "banner", "values": {"image"}}, {"section": "featured", "values": {"title", "description", "url", "image"}}]}`
   (first card = leftmost), plus skills (`name`), languages (`name, proficiency`), experience (`title, company, start_date "2024-03", end_date, location, employment_type,
   description`), projects (`name, description, start_date, end_date`), education (`school, degree, field_of_study, start_year, end_year,
   grade, activities, description`), certificates (`name, organization, month, year, expiry_month, expiry_year, credential_id, url`),
   awards (`title, issuer, month, year, description`), headline and About (`{"section": "headline", "values": {"headline"}, "before": {"headline": the text it
   holds now}}`, the same with `about`, or the `headline` and `about` keys of the `featured preview` input, which takes `before` from the
   last `recommend`). Show `before` next to the new text; without it a box that holds text is not written over. Without an end date the entry stands as current. Both answer the code of the whole set. Show everything, one yes.
2. `profile set --confirm CODE`, in the background, once. It enters every item in one window, tries a failed one again by itself,
   goes on with the rest and reads each section back. No command between the items.
3. The answer: `done`, `not_done` with the reason, `is_in_order`. Tell the user that, in one message. Fields in `not_read_back` were typed
   and saved but not read from the profile again: do not call them checked. `already_run`: this yes was used; nothing was looked at, so
   claim nothing and show the set again (`profile set --plan FILE`) to check or enter it.
4. `not_done`: follow `next`. `profile set --resume` enters only what is left; nothing goes in twice. A field was not recognised:
   `--names '{"featured": {"title": "LABEL FROM labels"}}'`. `status` `unknown`: look first, then `--retry N` only when it is not there.
   Headline or About: the box is found by its label, else by the old text in the plan (`before`). When neither tells, `not_done` has `boxes` (label, kind, text): pick the one holding the headline or About, `--names '{"headline": {"headline": "its label"}}'`. Without `before`, a box that holds text is not written over (`old_text_needed`): put its `shown_value` in as `before` and show the set again.

An entry that is there already, new values only: `{"section": "featured", "change": "EXACT PRESENT TITLE", "values": {"title", "description", "image"}}`,
any number of them in the same file, also next to new cards, through `profile set --plan FILE`. What is not named stays; a card whose link
is wrong comes out and goes in again. `profile set --undo` answers the code that puts the old texts back (not a picture).

Something changed after the yes: make the preview again. Only the newest set is entered.
A card out again: `form remove featured --entry "EXACT TITLE"` answers a code; after a yes the same command with `--confirm CODE`.
The old banner back: `form undo`; after a new yes, `form save --confirm CODE`.

## One form by itself

The open window keeps LinkedIn's form between calls; the answers hold its fields and buttons as text, so judge from that.
`form open SECTION [--file PICTURE]` > `form fill --values -` > show `preview`, one yes > `form save --confirm CODE`. `proof` says what was seen.
A picture comes only when a step needs a look; it is for the user's chat. It holds only the form, dialog or own entry,
so an answer may have none. `--entry` takes the id or the exact name of one entry, never part of a name.

## When a step stops

| Answer | Do |
|---|---|
| `form_not_open_yet`, `file_problem`, `button_not_found` | Choose from `buttons`: `form press "NAME"`, and `form press "NAME" --file FILE` for the one that takes a picture. Then `form fill --values -` with `{}` gives the code |
| `not_pressed` | No form is open (only the section's opening buttons are pressed) or the button deletes or reaches people: `form open` the section again, or the user does it in the window |
| `save_button` is null | `form fill --values - --button "NAME"` with `{}` |
| `needs_yes` | That button may save: go through `form fill` and `form save` |
| `not_saved_yet` | LinkedIn refused; read `complaints`, fix, fill again |
| `another_window` | One more window of LinkedIn: finish it the same way |
| `result_unknown` | Never save again: `form open` the same section shows what is there now |
| `page_changed`, `no_open_form` | `form open` again |
| `too_soon` | Wait `wait_seconds`, then the same `form save`; prepare the next thing meanwhile |

`form look` reads the open form again. Only the account saved for writing is accepted, and a value changed after the yes is not saved.
