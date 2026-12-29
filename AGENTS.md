# For agents that change this repo

- `skills/` holds the instructions. `scripts/` holds the code. `scripts/run` starts a script with the packages it needs.
- `scripts/mv.py` is the only place that reads `clip.json`, `lyrics.txt` and `shots.txt`. Do not read them in another script.
- A time becomes a frame number with `round(time * fps)`. A length is the difference of two frame numbers.
- Only `scripts/paid.py` may start paid jobs. It must write the record before the job starts, save the job ID before waiting, and never start a job without `--max-credits`.
- Run `tests/run` after every change. Name a group to run only that one, for example `tests/run Paid`.
- Run `claude plugin validate .` after a change of a manifest or of the first lines of a skill.
- Keep each `SKILL.md` under 100 lines. Write details of one service only in `references/`, and only if somebody ran it.
- Write simple English with full sentences. A comment in the code is one short line that says why.
- Change the version in both `plugin.json` files together.
