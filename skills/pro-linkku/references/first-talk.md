# The first talk about a profile

Run `start` before anything: it says what is saved (no page load), the next step, and this file. Every text follows `writing.md`.
A profile copy from today is used as it is; "다시 읽어" or a change the person made by hand means `profile read` again.
The copy is for talking. Before a write, the current value is checked on LinkedIn.

**You recommend, the person decides.** They only talk: never ask them to paste, run or press anything.
They may be on a phone: short messages, the full text in the chat, pictures sent into the chat, one-word answers work.

1. No copy: ask once ("프로필부터 읽어 볼까요?"), then `profile read` (no `--out`). For their own work `github connect` (say its `ask_user`), `projects scan`, `projects rank` (no `--out`).
2. `recommend --input PATH [--facts projects.json] --lang ko|en` gives the opening and up to 3 cards. Nothing is written.
   - Show each card (what, why or say, now > new, basis, answer_with); record their own words: `recommend decide --id ID --answer "네"` ("고칠래" needs `--value`).
   - `to_write` is not shown: write it from its facts, `recommend draft --id ID --value TEXT` (headline and About may repeat `--value` for a second angle; `--source` for a claim without a number; `--said` for their words carrying a number), then `recommend more`.
   - A job wish in a draft is refused: ask first, after a yes add `--wish-public`. A company number: show the text without it, then ask.
3. Start with what you read, never with a warning: what stood out, what to fix first and why, one question. No score.
4. A "no", "나중에" or another choice is a note, not a ban: it may come back when something new speaks for it. Only "다시 권하지 마" (`never`) closes it; "다시 보여 줘" opens it.
5. Everything they chose: `recommend final`, then one picture of it (`featured preview` for cards, banner, headline, About; see `profile.md`), one question, one yes.
6. Headline and About: `profile apply --approved` > `profile apply --confirm CODE`; read back, say what was checked, offer undo.

Details only when needed: tone and samples `conversation.md`; several entries, plans, undo, limits `profile.md`; the banner `forms.md`.
