<img src="site/img/mark.svg" width="64" height="64" alt="pro-linkku logo">

# Linkku

![Before and after: a made-up test profile](site/img/linkku-before-after.en.jpg)

**Your work deserves a better profile. Linkku builds it with you, by conversation.**

Tell your AI agent what you made or won. Linkku reads your profile, suggests a banner, headline, About, featured work and
experience, and shows before and after side by side. You say yes, and it goes up.

- **Decorate your profile**: banner, headline, About, featured, experience, and a post to announce what you are proud of
- **Write in your voice**: posts, comments and replies drafted from your own projects and the way you talk
- **See what landed**: views, reactions, comments, and who visited your profile
- **Just ask**: your feed, a company's notices, someone's profile, a search for people, posts or jobs, read one page at a time
- **You decide**: every change is shown first, and only what you approve is published

Renamed from `pro-linkedin` on 2026-12-24. Settings and sign-in on your computer carry over.

[한국어](README.ko.md) · [Website](https://cassiiopeia.github.io/pro-linkku/) · [Milestones](https://github.com/Cassiiopeia/pro-linkku/milestones)

## Install

One command, for any agent (Claude Code, Codex, Cursor, Copilot, Antigravity and more):

```bash
npx skills add Cassiiopeia/pro-linkku -g
```

Then say one sentence to your agent. It sets up the rest and tells you the one thing only you can do: sign in.

> Decorate my LinkedIn profile.

<details>
<summary><b>Install with your agent's own command, and how to update</b></summary>

Every way installs the same `skills/pro-linkku`. Installed with the command above? Update with `npx skills update -g`.

| Agent | Install | Update |
|---|---|---|
| Claude Code | `claude plugin marketplace add Cassiiopeia/pro-linkku`<br>`claude plugin install pro-linkku@pro-linkku-marketplace --scope user` | `claude plugin marketplace update pro-linkku-marketplace`<br>`claude plugin update pro-linkku@pro-linkku-marketplace`, or turn on auto-update for the marketplace in `/plugin` |
| Codex CLI | `codex plugin marketplace add Cassiiopeia/pro-linkku`<br>`codex plugin add pro-linkku@pro-linkku-marketplace` | `codex plugin marketplace upgrade pro-linkku-marketplace` |
| omp (oh-my-pi) | `omp plugin marketplace add Cassiiopeia/pro-linkku`<br>`omp plugin install pro-linkku@pro-linkku-marketplace` | `omp plugin marketplace update pro-linkku-marketplace`<br>`omp plugin upgrade pro-linkku@pro-linkku-marketplace`, or `omp config set marketplace.autoUpdate auto` once |
| pi | `pi install git:github.com/Cassiiopeia/pro-linkku` | `pi update --extensions` |
| Qwen Code | `qwen extensions install Cassiiopeia/pro-linkku:pro-linkku` | `qwen extensions update pro-linkku` |
| Gemini CLI | `gemini extensions install https://github.com/Cassiiopeia/pro-linkku` | `gemini extensions update pro-linkku` |
| Antigravity | `npx skills add Cassiiopeia/pro-linkku -g -a antigravity` | `npx skills update -g` |
| Cursor, GitHub Copilot and others | `npx skills add Cassiiopeia/pro-linkku -g -a cursor` (or `-a github-copilot`, ...) | `npx skills update -g` |
| Claude app (account plugins) | Customize > Plugins > Add > Add marketplace, enter `Cassiiopeia/pro-linkku`, add `pro-linkku` | Check for updates, or turn on Sync automatically |

</details>

<details>
<summary><b>Set it up by hand, or install only the command</b></summary>

Linkku drives Chrome on your computer, so it runs in an agent on your computer. In the Claude app it is added to your account and synced to Claude Code; chat alone cannot open LinkedIn.

Only the command, without a skill: `npm install -g pro-linkku` (needs Node 18+ and Python 3.9+); update with `npm install -g pro-linkku@latest`.

Your settings and sign-in live in `~/.pro-linkku/`, outside the skill folder, so an update keeps them.

Your agent runs these steps for you. By hand (the skill folder is under your agent's skills directory; every command prints the exact `cli` command to paste):

1. `setup` — creates `~/.pro-linkku/` with Playwright and the keychain library (once).
2. `doctor` — says exactly what is missing (Chrome, a package, a stored credential) and the command to fix it.
3. `login` — opens LinkedIn's sign-in window. Sign in the way you always do: Google, Microsoft, Apple or email. You stay signed in.

Want later sign-ins to run by themselves? `login --ask` offers to keep a Google or LinkedIn password in your system keychain.

</details>

Requirements: Python 3.9+, Chrome (or Edge/Chromium), macOS, Windows or Linux.

Site: <https://cassiiopeia.github.io/pro-linkku/> · Help: [SUPPORT.md](SUPPORT.md)

## What it is for

- Post, comment, reply, and keep awards and certifications up to date
- See who viewed your profile and how your posts did
- Look anything up, read only: feed, company pages, profiles, search, invitations, saved items ([what it can read](skills/pro-linkku/references/viewing.md))
- Turn your projects and recent work into a backlog of posts, grouped into series, drafted in your voice
- Learn from your edits and feedback on drafts, kept on your computer, so the next draft needs fewer changes

## Measured

| What | Result |
|---|---|
| The check for text that sounds like AI, on Korean posts written by people | flags 3 of 50 by mistake |
| The same check on posts written by AI models | catches 40 of 48 by Claude, 27 of 32 by Gemini, 12 of 32 by GPT |
| Publish an approved post and get its address | about 20 seconds (95 before) |
| Save an approved edit and compare the whole public text | 6.3 seconds |

Measured on 2026-12-24. How the texts were chosen and where the check is weak: [docs/voice-study.md](docs/voice-study.md).

## Principles

1. Nothing is published, sent or changed without your confirmation.
2. Personal data stays on your computer (`~/.pro-linkku/`). Nothing personal is in this repository or the package.
3. Scripts do the deterministic work and return JSON; your agent does the judgement.

## Where it has been run

On a real LinkedIn account, December 2026:

- Posts with text, one picture or several pictures, and changing the text of a post that is out
- Comments and replies on your own post, deleting your own posts and comments
- Views, reactions and notifications
- Adding and deleting an award and a certification, adding education (LinkedIn in Korean)

On the test site so far:

- Headline, About, banner, experience, skills and featured in one go (`profile set`)
- Posts, awards, certificates and education in one go (`profile apply`), with resume and undo
- Editing awards and certifications, and the profile photo

It does not attach videos or documents, and does not read who reacted to a post.

## About the installer's security rating

`npx skills add` shows the ratings of skills.sh before installing and may mark this skill **Critical**. In your own
terminal it asks before going on: read the findings, then answer `y` (Enter cancels). Run by an AI agent or without a
terminal it stops with `SKILLS_AUDIT_BLOCKED`; run the command yourself, or use your agent's own install command above.

The ratings are on [skills.sh](https://skills.sh/Cassiiopeia/pro-linkku). What the findings are about, and what is true:

- **Credentials (W007).** You may store a sign-in (Google or LinkedIn password). You type it yourself in your terminal
  with hidden input, it goes into your system keychain, and the assistant never sees it. If you would rather store
  nothing, sign in by hand in the window.
- **Text written by others (W011).** The assistant reads comments, notifications and numbers on your own posts. Someone
  could write text there that tries to steer it. The skill treats that text as data only and writes nothing without your
  yes, but an AI model can still be fooled: read every preview before you say yes.
- **Changes on your computer (W013).** It writes to your keychain (only if you store a sign-in), keeps files under
  `~/.pro-linkku/`, and opens its own browser window with a local debugging port. While that window is open, other
  programs running on your computer could control it. `close` shuts it.

## License

MIT

<sub>LinkedIn is a trademark of LinkedIn Corporation. Linkku is an independent project.</sub>

---

<!-- AUTO-VERSION-SECTION: DO NOT EDIT MANUALLY -->
## Latest version : v0.14.1 (2026-12-24)

[View the full version history](CHANGELOG.md)
