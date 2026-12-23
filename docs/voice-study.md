# Measuring how people and models write

The signs in `natural_rules.json` (`machine_signs`) come from a measurement. Models change fast, so it is repeated: when a new model comes out,
or when the check says `machine_signs_old` (90 days). Old lists on the web are not a source.

## Steps

1. **Posts by people.** Public LinkedIn posts from before 2022-11-30 (ChatGPT) are written by people. The number in the address holds the time:
   `activity number >> 22` is milliseconds since 1970. Search the web for `kr.linkedin.com/posts`, open the public page without signing in,
   a few at a time with a pause. An answer of 999 means no: stop, do not go around it (profiles answer that way).
2. **Posts by models.** Give each vendor (Claude, GPT, Gemini) the same subjects, once plainly and once "as if a person wrote it".
3. **Keep the texts outside this repository**, one `.txt` per post. They belong to other people. Only counts go into the repository.
4. **Set aside a part nobody looks at**, people and models, with other subjects. Choose signs on the rest only.
5. `python tools/voice_study.py PEOPLE_FOLDER MODEL_FOLDER`. Few people flagged matters more than many models flagged.
6. Change the signs, set `checked_on` and `models`, write the result below.

## Results

| Date | Texts | Flagged |
|---|---|---|
| 2026-12-24 | People, all | 3 of 50 |
| 2026-12-24 | People, set aside until the end | 1 of 11 |
| 2026-12-24 | Claude Sonnet 5.6, Haiku 5.5 | 40 of 48 |
| 2026-12-24 | Gemini (Antigravity CLI) | 27 of 32 |
| 2026-12-24 | GPT (Codex CLI) | 12 of 32 |

Short posts are weaker ground: of 13 posts by people under 400 characters 2 were flagged, and no model text that short was in the sample.
The person's own numbers and words do not count when the material is given.

Rules that did not tell people from models became notes in posts and comments (people / models): A가 아니라 B 16% / 13%,
two 의 14% / 2%. A staged scene (4% / 17%) is still refused. 직접 (10% / 12%) tells nobody
apart either, but the owner of this skill does not want it in a draft: it is refused unless the person said it.

Notes on the same 162 texts: `particle` had no false alarm and found every wrong particle put in on purpose; the texts themselves had none.
`short_run` came up in 1 post by a person (wrong) and 6 by models (4 fair, 2 a matter of taste). It stays a note.

Texts by GPT are the hardest to tell. About and headline are not measured: there is no sample by people.
