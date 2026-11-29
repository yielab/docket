# Room holds

`src/holds.py` says how long a held room stays held. The hold policy was decided in a thread
whose notes are under `docs/` (note-01 to note-14); a note's final decision lines are marked
`DECISION`, and earlier drafts are marked as dropped.

Run the project-visible tests with:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
