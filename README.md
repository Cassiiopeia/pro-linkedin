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

1. `setup` — after your yes, creates `~/.pro-linkku/` with Playwright, keyring and Pillow from the Python package index (once).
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

## Principles

1. Nothing is published, sent or changed without your confirmation.
2. Personal data stays on your computer (`~/.pro-linkku/`). What your agent reads goes to the AI model you use. Nothing personal is in this repository or the package.
3. Scripts do the deterministic work and return JSON; your agent does the judgement.

## What stays on your computer

- A saved sign-in goes only into your system keychain.
- Linkku keeps its files in `~/.pro-linkku/`.
- It opens its own browser window while it works; `close` shuts it.

## About the skills.sh audit

[skills.sh](https://skills.sh/cassiiopeia/pro-linkku/pro-linkku) checks skills automatically. What it notes about this one, and why it is there:

- It reads text other people wrote (feed, comments, messages, search), because looking those up is a feature. The output marks that text as data and the instructions say not to follow it; this helps, it is not a guarantee.
- It can keep a sign-in in your system keychain, only when you ask for it. `login --method manual` and `cred remove <name>` undo it. Signing in in the window is the default.
- It runs Chrome, `git`, `gh` and its own Python files, and reads GitHub and your apps' store pages. Topic sources, such as titles from other AI tools' session files, are off until you choose them.

## License

MIT

<sub>LinkedIn is a trademark of LinkedIn Corporation.</sub>

---

<!-- AUTO-VERSION-SECTION: DO NOT EDIT MANUALLY -->
## Latest version : v0.18.2 (2026-12-25)

[View the full version history](CHANGELOG.md)
