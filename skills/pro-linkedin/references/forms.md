# Entering something on the profile (`form`)

The open window keeps LinkedIn's form between calls. Every answer holds the fields and buttons as text, so judge from that;
`attach` is for the user's chat, do not read the picture yourself.

## The banner

1. `banner render --input - --out FILE.png`, show it, get the yes.
2. `form open banner --file FILE.png` puts it into LinkedIn's editor and answers `confirm_code`. Nothing is saved.
3. `form save --confirm CODE` saves it and looks at the profile again. `proof` says what was seen: tell the user that.
4. Take it back: `form undo` puts the kept old picture into the editor; after a new yes, `form save --confirm CODE`.

## Featured: all cards with one yes

1. `form plan featured --values FILE` with `{"cards": [{"title", "description", "link", "picture"}]}` in the order the visitor
   sees (first = leftmost; `picture` is a file, leave it out to keep the page's own). It answers the whole list and `confirm_code`.
2. Show every card, one yes for the list. `form run featured --confirm CODE`, in the background: it enters, saves and reads back
   card by card. After a stop the same command goes on; nothing goes in twice. `entries` and `is_in_order` say what is there.
3. A card out again: `form remove featured --entry "EXACT TITLE"` answers a code; after a yes the same command with `--confirm CODE`.

`fields_unclear`: give the field yourself, `--names '{"title": "LABEL FROM fields"}'`, and run again.

## When a step stops

| Answer | Do |
|---|---|
| `form_not_open_yet`, `file_problem`, `button_not_found` | Choose from `buttons`: `form press "NAME"`, and `form press "NAME" --file FILE` for the one that takes a picture. Then `form fill --values -` with `{}` gives the code |
| `save_button` is null | `form fill --values - --button "NAME"` with `{}` |
| `needs_yes` | That button may save: go through `form fill` and `form save` |
| `not_saved_yet` | LinkedIn refused; read `complaints`, fix, fill again |
| `another_window` | One more window of LinkedIn: finish it the same way |
| `result_unknown` | Never save again: `form open` the same section shows what is there now |
| `page_changed`, `no_open_form` | `form open` again |
| `too_soon` | Wait `wait_seconds`, then the same `form save`; prepare the next thing meanwhile |

`form look` reads the open form again. Only the account saved for writing is accepted, and a value changed after the yes is not saved.
