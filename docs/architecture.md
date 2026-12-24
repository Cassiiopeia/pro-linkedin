# Architecture and data formats

pro-linkedin is an agent skill plus a small npm launcher. The agent does the judgement; Python scripts do the
deterministic work and answer in JSON.

```
agent (SKILL.md, references/)
  > linkedin_cli.py <command>              JSON: ok, code, summary, next
    > linkedin_ops/ commands               one module per subject
      > chrome.py                          one Chrome window, own profile, debugging port
        > page_*.py                        run on the open page (browser.py joins them into one script)
```

## Layers

| Layer | Files | Does |
|---|---|---|
| Skill | `skills/pro-linkedin/SKILL.md`, `references/` | what to say and which command to run |
| Command | `linkedin_cli.py`, `commands.py`, `*_commands.py` | parse arguments, return one payload |
| Rules (no browser, no model) | `brag*`, `profile_check`, `profile_text`, `natural`, `story`, `recommend*`, `writing`, `memory`, `backlog` | checks and plans from data files (`*.json`) |
| Consent | `confirm_code.py`, `drafts.py`, `approvals.py`, `set_plan.py`, `profile_apply_approved.py`, `history.py`, `load_guard.py` | confirm codes, approved list, pacing and page load limits |
| Page | `page_*.py`, `form_*.py`, `recipes.py` | find fields, fill, save, read back |
| Outside | `chrome.py`, `github_api.py`, `creds.py`, `signin*.py` | browser, GitHub reads, OS keychain |

## The rule for anything public

`prepare` or a plan (preview, confirm code) > the person says yes > `fill`/`submit`, `profile apply` or `profile set`
with that code > read back. A changed text, picture or order needs a new code.

## Data on this computer

Everything lives in `~/.pro-linkedin/` (`PRO_LINKEDIN_HOME` changes it). Nothing personal is in the repository or
the package.

| Path | Holds |
|---|---|
| `config/config.json` | settings; sign-in secrets are not here, they are in the OS keychain |
| `venv/` | Playwright and the keychain library |
| `work/browser/` | the skill's own Chrome profile and the open window's port |
| `work/drafts/`, `work/prepared/` | changes waiting for a yes, with their confirm codes |
| `work/apply/` | plans, progress for resume, old values for undo |
| `work/profile/<time>/profile.json` | the last profile read (for talking; never used to overwrite) |
| `work/projects/` | GitHub project facts and ranking |
| `work/audience/` | counts and features from the feed, only when switched on; no text, no names |
| `work/memory.json` | lessons from the person's own edits |
| `work/submits.json`, `work/page-loads.json`, `work/paused-until.json` | pacing |
| `work/worked.json`, `work/overrides.json` | what last worked on this computer, local label fixes |

## Trying it without LinkedIn

`PRO_LINKEDIN_BASE_URL` points the skill at a local test site (only `127.0.0.1` and `localhost` are accepted
besides LinkedIn). Presses on a local site are not counted against the daily limit.
