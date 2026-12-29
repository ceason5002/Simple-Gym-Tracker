# Playbook: exercises, programs, and research citations

Files: `tracker/workout_library.py`, `tracker/evidence.py`. Tests in `LibraryTests` already check
that these stay consistent, so run them after every edit.

## Add an exercise

In `EXERCISES`, use the `_ex(...)` helper:

```python
"seated_cable_row": _ex("Seated Cable Row", "back", ("biceps",), "cable",
                        ("cable row", "seated row", "low row")),
```

- Key: lowercase snake_case, stable forever (saved plans store it as `library_id`).
- Primary group must exist in `GROUPS`. Secondary groups too.
- Aliases: the names people actually type, including abbreviations ("rdl", "bss", "cgbp").
  Check that `match_exercise()` doesn't now map a different exercise to this one.
- `lower=True` for big lower-body lifts (affects progression step size in `coach.py`).
- Add a `match_exercise` test case if the alias is tricky.

## Add or change a program

In `PROGRAMS`: `name`, `blurb`, `level`, `days_per_week`, and `days`, each day with
`id`, `name`, `focus` (group keys) and `exercises` as `(exercise_id, sets, reps)` tuples.
`test_programs_reference_real_exercises` must still pass.

New programs start in `DRAFT_PROGRAMS`, and new studies for the education page in `evidence.DRAFT_STUDIES`. They stay off
the live site until Chris sets that section to `True` in `drafts.py`.
`test_next_day_rotates_through_every_day` checks that "up next" reaches every day of a program.

## Add a research citation

This is the one place accuracy matters most. Follow the rule at the top of `evidence.py`:
every entry is checked against its abstract or PubMed record.

1. Find the primary source (PubMed, DOI, or the publisher's page). Prefer meta-analyses and
   reviews for general claims; single trials only for exercise-specific claims.
2. Add to `STUDIES` with `cite` (authors, year, journal), `kind` (design, size, population,
   measurement), `finding` (one or two plain sentences, no stronger than what was measured),
   and `url` (https).
3. Link it to exercises in `EXERCISE_EVIDENCE` as `(study_key, how_it_applies)`.
4. Small trials in untrained people should be worded as such. Don't generalize to everyone.
5. If you cannot open and verify the source, do not add it. Tell Chris and give him the link to check.

`test_evidence_links_are_complete` checks keys and URLs. It does not check accuracy. That part is on you.

## Changing the global targets

`WEEKLY_SET_TARGET` and `WEEKLY_FREQ_TARGET` come from the volume and frequency meta-analyses.
Only change them alongside a new or updated `STUDIES` entry that supports the new number.
