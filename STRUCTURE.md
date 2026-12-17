# Structure

Norwegian national law: the acts (lover) in `lover/` and the central regulations (sentrale forskrifter) in
`forskrifter/<year>/`, as Lovdata divides them (`/NL/lov/...` and `/SF/forskrift/...`). Arbeidsmiljøloven is
`lover/arbeidsmiljoloven/`; the regulation FOR-2013-08-19-1000 is `forskrifter/2013/for-2013-08-19-1000/`.

## Top-level folders

- `lover/`: one folder per act (705), named by its short title (`arbeidsmiljoloven/`, `straffeloven/`), or by its
  Lovtidend id when it has none. Grunnloven is `lover/grunnloven/` (Bokmål) and `lover/grunnlova/` (Nynorsk), with
  the Constitution as signed at Eidsvoll in 1814 beside them in `lover/grunnloven-1814/`.
- `forskrifter/`: one folder per regulation (3,388), in a folder for the year of its FOR- number
  (`forskrifter/1896/` to `forskrifter/2026/`, 89 years, at most 243 in one year).
- `data/`: tables the tools read (`versions.json`: every act with its Lovdata link and versions; `laws.csv`,
  `commits.csv`, `parts.json`, `repo.json`; `paths.json`: each act's id and its folder) and the completeness chart.
- `tools/`: the build, append, check and reading scripts (`gjeldende.py` and `on.py` read an act on a given day;
  `constitution/` holds the scripts that added Grunnloven's 2026 amendments and the 1814 text).
- `vulnerabilities/` and `visualisations/`: placeholders, each with a `README.md`.

Path patterns: `lover/<act>/<file>.md` and `forskrifter/<year>/<act>/<file>.md`. An act's id (`arbeidsmiljoloven`,
`for-2013-08-19-1000`) is its folder name; `data/paths.json` gives its folder.

Until 2026-12-17 every act folder was at the top of the repository (`arbeidsmiljoloven/`, `for-2013-08-19-1000/`).
The commit `Layout: Acts in lover/, regulations in forskrifter/<year>/` moved them, file for file, with no change to
any text, and added `data/paths.json`. Commits and tags before it, and the branches `fremtidig` (changes adopted but
not yet in force) and `wip`, hold the old paths. `tools/on.py` (and `gjeldende.py`, which calls it) takes an act by
its id or its folder and reads both layouts, on `main` and on `fremtidig`; `git log --follow
lover/arbeidsmiljoloven/paragraf-14-009.md` follows a file across the move. The build, append and check scripts work
on act ids; Lexifina's publishers read `data/paths.json` and translate between ids and folders.

## Inside an act folder

- `README.md`: the act's provisions, how often each changed and when.
- `paragraf-001.md`, `paragraf-14-009.md`, `paragraf-012-a.md`, ...: one file per paragraph (§), the numbers padded.
- `kapittel-01.md`, `kapittel-01-avsnitt-1.md`, `overskrift-1.md`, ...: one file per chapter, part or heading.
- `lover/grunnloven-1814/` holds `structure.md` and `closing.md` beside its paragraphs.

## Top-level files

- `README.md` (Norwegian) and `README.en.md` (English): what the repository is, the commands, how changes are
  credited.
- `corpus.json` and `jurisdiction.json`: describe the corpus for tools that read several Lexifina law repositories.
- `REPRODUCE.md`: how the history was built, act by act.
- `LICENSE`.

## How commits are dated

Each commit carries the day its change took effect in an `In-force:` trailer; git cannot store dates before 1970, so
the trailer, not the commit date, is the source of truth. Read one act with
`git log -- lover/arbeidsmiljoloven arbeidsmiljoloven` (both paths, for the commits before the move) or
`python tools/gjeldende.py <date> <act> [paragraph]`.
