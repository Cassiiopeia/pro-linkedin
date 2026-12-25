# When something fails

| `code` | Next step |
|---|---|
| `setup_needed` · `chrome_not_found` | `setup` (it names what it downloads; `setup --yes` after the user's yes), or ask the user to install Chrome |
| `sign_in_yourself` | Say `ask_user`, then `login --wait 100` until they are in; if they are not at the computer, send `browser shot` |
| `needs_phone_approval` · `needs_linkedin_app_approval` · `needs_verification` | Say `ask_user` at once, then `login --wait 100` (repeat): it waits on the open step, notices an approval the window missed, and has the prompt sent again after a minute. Also when the user says they approved. No `status`, no captures, no new login meanwhile |
| `account_not_chosen` | Ask the user with `ask_user`; run the chosen command from `choices` |
| `credential_not_chosen` · `credential_missing` | Ask the user which account and method; they run the printed `cred set` command in their terminal; then `login` |
| `stats_incomplete` | Discovery numbers did not load in time; read again later |
| `choice_mismatch` | The audience label and the checked option disagree; nothing was sent. Look at the window |
| `signin_failed` · `signin_screen_changed` | Say `ask_user`: the person finishes in the open window, `login --wait 100` goes on. Never click through the window with your own script |
| `account_not_saved` | Ask the user the `ask_user` question; after a yes run the printed `config set --key expected_account --value <name>` |
| `unsupported_language` | Nothing was entered or pressed. Ask the user to set LinkedIn's display language to English or Korean, then run the same command again |
| `korean_font_missing` | No picture was made: this computer draws Korean as empty boxes. The user installs a Korean font, then render again |
| `wrong_account` · `account_unreadable` | Nothing was done. Tell the user which member is signed in; never write until it is the saved one |
| `protection_check` | LinkedIn is checking the browser. Stop, tell the user in plain words, do not retry. When LinkedIn lifts it is unknown: say so. The tool stays off the site for about a day |
| `security_check_hold` | A security check was seen and no signed-in page has been read since. Nothing is written. After the person answered it and the day pause is over, run `status`; write only on `signed_in` |
| `chrome_path_invalid` | `PRO_LINKKU_CHROME` points nowhere: fix the path or unset it |
| `selector_drift` | A label changed: take it from `candidates`, `override <action> --step <id> --names "..."`, fill again |
| `not_found` | The element the step needs is not on that page; open it and check |
| `post_not_found` · `quote_mismatch` | Run `read posts`; use its number and words from that post |
| `option_not_found` with `offered` | The list has no such value; ask for one of `offered` or leave the field out |
| `option_not_found` · `choice_not_set` | The audience control differs; fill again after checking the window |
| `needs_premium` | LinkedIn shows that only to Premium members; say so. `premium_limited: true` means a partial list |
| `comment_not_unique` · `comment_not_found` | Ask which comment; use the exact author name and words |
| `text_changed` | The post is not what it was at `prepare`: prepare `post-edit` again and show the new preview |
| `has_mentions` | The post tags someone; saving through here would drop the tag. The user edits this one by hand |
| `image_not_shown` | LinkedIn did not take the picture; `LinkedIn says` is its own message: tell the user, try another file once |
| `needs_yes` on `config` | The setting protects the account: ask `ask_user`, then the same command with `--said "THEIR WORDS"` |
| `page_changed` · `values_differ` | Fill the draft again |
| `too_soon` | Wait `wait_seconds`; do not change the setting |
| `daily_limit_reached` | This tool's own limit, not LinkedIn's. Ask `ask_user`. After their yes `limit allow --said "THEIR WORDS"` opens one more change (`--count` up to 5 when they named more) for an hour, then run the command again. Never without their yes, never by raising the setting |
| `protection_check` · `paused_after_check` | LinkedIn showed a security check: stop, attach `browser shot`, the user answers it in the LinkedIn app or at the computer (never you); the tool stays off the site for a day, then `profile apply --resume` goes on |
| `page_load_ceiling` | The `daily_page_loads` limit (150 unless changed): this tool's own limit. Ask `ask_user`; after their yes `limit allow --pages N --said "THEIR WORDS"` (one hour, at most 50), else resume tomorrow. `history` shows `page_loads_left` |
| `result_unknown` | Do not press again. Look yourself what is there: `form open` the same section, `read`, or `read photo-current` after a photo |
| `form_not_open_yet` · `button_not_found` · `button_not_unique` · `no_file_field` · `needs_yes` · `not_saved_yet` · `another_window` | `forms.md`: the answer holds the buttons and fields to go on with |
| `memory_full` | `memory tidy`, show the user its `similar` and `stale` lessons, `memory forget --id` what they drop |
