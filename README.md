# pro-linkedin · 링꾸

![Before and after: a made-up test profile](site/img/linkku-before-after.en.jpg)

**Your work deserves a better profile. 링꾸 (Linkku) builds it with you, by conversation.**

Tell your AI agent what you made or won. Linkku reads your profile, suggests a banner, headline, About, featured work and
experience, and shows before and after side by side. You say yes, and it goes up.

- **Decorate your profile**: banner, headline, About, featured, experience, and a post to announce what you are proud of
- **Write in your voice**: posts, comments and replies drafted from your own projects and the way you talk
- **See what landed**: views, reactions, comments, and who visited your profile
- **You decide**: every change is shown first, and only what you approve is published

[한국어](README.ko.md) · [Website](https://cassiiopeia.github.io/pro-linkedin/) · [Milestones](https://github.com/Cassiiopeia/pro-linkedin/milestones)

## Install

```bash
npx skills add Cassiiopeia/pro-linkedin -g -a claude-code    # or -a codex; adds the skill to your agent
```

Or install the command from npm: `npm install -g pro-linkedin` (needs Node 18+ and Python 3.9+).

Then ask your agent to use pro-linkedin; it runs the steps below and tells you the one thing only you can do.
By hand (the skill folder is under your agent's skills directory; every command prints the exact `cli` command to paste):

1. `setup` — creates `~/.pro-linkedin/` with Playwright and the keychain library (once).
2. `doctor` — says exactly what is missing (Chrome, a package, a stored credential) and the command to fix it.
3. `login` — asks which account and how (Google, LinkedIn password, or by hand in the window), then
   `login --method google|password --account <name>` or `login --method manual` saves your answer.
4. For google/password: `cred set <name>` in your own terminal first (the password is typed hidden, never an argument).
5. If your phone or the LinkedIn app must approve, `login` says so and waits (`--wait 0` to not wait).

Requirements: Python 3.9+, Chrome (or Edge/Chromium), macOS, Windows or Linux.

Known limits (early release): `pro-linkedin --version` is not supported yet ([#34](https://github.com/Cassiiopeia/pro-linkedin/issues/34)); the skill's browser does not work when `HOME` is redirected to an empty folder ([#31](https://github.com/Cassiiopeia/pro-linkedin/issues/31)), so run it with your real `HOME`.

Site: <https://cassiiopeia.github.io/pro-linkedin/> · Help: [SUPPORT.md](SUPPORT.md)

### Why an installer may show "High Risk"

`npx skills add` shows the ratings of [skills.sh](https://skills.sh/Cassiiopeia/pro-linkedin). Snyk rates this skill
High. What its three findings are about, and what is true:

- **Credentials (W007).** You may store a sign-in (Google or LinkedIn password). You type it yourself in your terminal
  with hidden input, it goes into your system keychain, and the assistant never sees it. If you would rather store
  nothing, sign in by hand in the window.
- **Text written by others (W011).** The assistant reads comments, notifications and numbers on your own posts. Someone
  could write text there that tries to steer it. The skill treats that text as data only and writes nothing without your
  yes, but an AI model can still be fooled: read every preview before you say yes.
- **Changes on your computer (W013).** It writes to your keychain (only if you store a sign-in), keeps files under
  `~/.pro-linkedin/`, and opens its own browser window with a local debugging port. While that window is open, other
  programs running on your computer could control it. `close` shuts it.

## What it is for

- Post, comment, reply, and keep awards and certifications up to date
- See who viewed your profile and how your posts did
- Turn your projects and recent work into a backlog of posts, grouped into series, drafted in your voice
- Learn from your edits and feedback on drafts, kept on your computer, so the next draft needs fewer changes

## Principles

1. Nothing is published, sent or changed without your confirmation.
2. Personal data stays on your computer (`~/.pro-linkedin/`). Nothing personal is in this repository or the package.
3. Scripts do the deterministic work and return JSON; your agent does the judgement.

## What works today

| Item | State |
|---|---|
| Text posts, deleting your own posts, reading views, reactions and notifications | Run on real LinkedIn |
| Posts, awards, certificates and education in one go (`profile apply`), with resume and undo data | Run on the test site |
| Image posts, comments, replies, profile photo | Run on the test site |
| Headline, About, banner, experience, skills, featured | Linkku writes the text and draws the banner; you paste them in |

## License

MIT

<sub>LinkedIn is a trademark of LinkedIn Corporation. Linkku is an independent project. LinkedIn's [User Agreement](https://www.linkedin.com/legal/user-agreement) limits automation and applies to your account.</sub>
