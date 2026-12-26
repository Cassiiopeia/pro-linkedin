<img src="site/img/mark.svg" width="64" height="64" alt="pro-linkku logo">

# Linkku

![Before and after: a made-up test profile](site/img/linkku-before-after.en.jpg)

**Your work deserves a better profile. Linkku builds it with you, by conversation.**

Tell your AI agent what you made or won. Linkku reads your profile, suggests a banner, headline, About, featured work and
experience, and shows before and after side by side. You say yes, and it goes up.

- **Decorate your profile**: banner (three to choose from), headline ideas for your kind of work, About, featured with card pictures from your own app screens, experience, and a post to announce what you are proud of
- **Write in your voice**: posts, comments and replies drafted from your own projects and the way you talk
- **See what landed**: views, reactions, comments, and who visited your profile
- **Just ask**: your feed, a company's notices, someone's profile, a search for people, posts or jobs, read one page at a time
- **You decide**: every change is shown first, and only what you approve is published

Renamed from `pro-linkedin` on 2026-12-24. Settings and sign-in on your computer carry over.

[한국어](README.ko.md) · [Website](https://cassiiopeia.github.io/pro-linkku/) · [Milestones](https://github.com/Cassiiopeia/pro-linkku/milestones)

## Install

Claude Code:

```bash
claude plugin marketplace add Cassiiopeia/pro-linkku
claude plugin install pro-linkku@pro-linkku-marketplace --scope user
```

Codex CLI:

```bash
codex plugin marketplace add Cassiiopeia/pro-linkku
codex plugin add pro-linkku@pro-linkku-marketplace
```

Any other agent (Cursor, Copilot, Antigravity and more):

```bash
npx skills add Cassiiopeia/pro-linkku -g
```

Then say one sentence to your agent. It sets up the rest and tells you the one thing only you can do: sign in.

> Decorate my LinkedIn profile.

<details>
<summary><b>Install with your agent's own command, and how to update</b></summary>

Every way installs the same `skills/pro-linkku`. Installed with `npx skills`? Update with `npx skills update -g`.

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

## All features

<!-- features:start -->
✅ links to a recorded run on that system. An empty cell has no such record yet.

| Feature | Say this | macOS | Windows |
|---|---|---|---|
| My posts and their numbers | How did my last post do? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Who viewed you | Who viewed my profile? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Notifications | Anything new on LinkedIn? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Read your profile | What is on my profile now? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Feed | What is in my feed? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Company pages | Show me that company's news | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| A person's profile | Show me their profile | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| Search | Find backend jobs | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
| Invitations and connections | Any invitations? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| Saved posts and lists | Show my saved posts | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| Message list | Show my messages | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) |  |
| Publish a post | Post about this project | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/42) |  |
| Post a video | Post it with this video | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/324) |  |
| Edit a post | Fix the second line of that post | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/323) |  |
| Delete a post | Delete that post | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/324) |  |
| Comments and replies | Reply thanks to that comment | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) |  |
| Awards and certifications | Add this award | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/69) |  |
| Education | Add my school | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/69) |  |
| What to fix next | What should I fix first? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| Headline ideas and About | Suggest a headline for me |  |  |
| Banner, three to choose from | Make me a banner |  |  |
| Profile photo | Change my photo |  |  |
| Featured with card pictures | Feature this project |  |  |
| Experience, projects, skills, languages | Add Spring to my skills |  |  |
| Find your projects | What of mine is worth posting? | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/112) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| Ideas and schedule | Plan my next posts | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| Learns your voice | Write it the way I do | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/291) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/394) |
| Brag posts and cards | Write a post about my award | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/388) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/343) |
| Connect and check | Connect my LinkedIn | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/234) | [✅](https://github.com/Cassiiopeia/pro-linkku/issues/304) |
<!-- features:end -->

## Settings by asking

<!-- settings:start -->
| Setting | Say this |
|---|---|
| Tone | Keep it short and polite |
| Language | Write in English |
| Writing rules | No emoji |
| Words to leave out | Never say 'game changer' |
| Time between changes | Take it slower |
| Who sees your posts | Make my posts public from now on |
| Who can comment | Only connections can comment |
| How to sign in | Sign in with Google |
| Browser profile | Use my work profile |
| Show the window | Hide the window |
| Which account | Work only on this account |
| Learn from your network | Look at what my network reacts to |
| Changes in 24 hours | Change things five times a day |
| Page loads in 24 hours | Open at most 100 pages a day |
| Extra changes one yes can open | Two more changes when I say yes |
| Extra page loads one yes can open | Twenty more pages when I say yes |
| Minutes an extra allowance lasts | My yes lasts 30 minutes |
| Rows one read returns at most | Read 50 rows at a time |
| Scroll rounds of one view at most | Scroll five times at most |
| Page load budget of one profile read | Read my profile within 8 pages |
<!-- settings:end -->

## Principles

1. Nothing is published, sent or changed without your confirmation.
2. Personal data stays on your computer (`~/.pro-linkku/`). What your agent reads goes to the AI model you use. Nothing personal is in this repository or the package.
3. Scripts do the deterministic work and return JSON; your agent does the judgement.

## What stays on your computer

- A saved sign-in goes only into your system keychain.
- Linkku keeps its files in `~/.pro-linkku/`.
- It opens its own browser window while it works; `close` shuts it.

## License

MIT

<sub>LinkedIn is a trademark of LinkedIn Corporation.</sub>

---

<!-- AUTO-VERSION-SECTION: DO NOT EDIT MANUALLY -->
## Latest version : v0.21.1 (2026-12-26)

[View the full version history](CHANGELOG.md)
