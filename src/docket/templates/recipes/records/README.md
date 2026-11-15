# records

## What it is for

Give a `routine` pod something to keep between runs: a record set, a pipeline that adds rows to it
from a task's input, and a weekly report built from it. The `routine` blueprint
(`docket init --blueprint routine`) is Lead, Analyst, Writer and Reviewer on a working directory,
with the pipeline compile -> draft -> review; it keeps nothing between runs until a set is
declared.

## What it adds

- `records/entries.yaml`: the set `entries`, with `ref` (the key), `title` and `amount`.
  `docket pod update` creates its table in the pod's `records.sqlite`. Edit the columns to fit your
  data; an update only ever adds a column, never removes, renames or retypes one.
- `pipelines/capture.yaml`: a named pipeline.
  - The Analyst adds a row for each entry in the task's input with `rec__entries__add`. A repeated
    `ref` returns the row that exists, so a resumed hop that repeats its call writes once.
  - The Reviewer counts the rows this task added with `rec__query`, compares them with the input,
    and answers `APPROVE` or `REQUEST-CHANGES`. Its step offers only `read`, `glob`, `grep` and
    `rec__query`, so it can check the set but not change it.
- `routines/weekly-report.yaml`: on Mondays at 08:00 UTC the service queues a task on the
  blueprint's own pipeline, and the Writer exports the set into `report.md` with `rec__export`,
  without the rows passing through the model. Set `tz` for another time zone, or change `schedule`
  and the description.
- No member and no role: the blueprint has them.

## How to use it

```bash
docket init --blueprint routine                 # a new pod on the current directory
docket pod update records                       # adds the set, the pipeline and the routine
docket task add "<entries>" --pipeline capture  # add rows from the task's text
docket run
docket pod records entries                      # the rows
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing. The routine fires only while the service is running
(`docket start`); the same report can be run once by hand with `docket task add`.

To undo, delete `routines/weekly-report.yaml` and `pipelines/capture.yaml` from
`~/.docket/config/pods/<project>/`. The rows are the pod's own data and stay in its
`records.sqlite`.

## What it does not do

- On a pod from another blueprint it still validates, but it expects the `routine` roster:
  `analyst`, `reviewer`, and a `writer` for the report.
- Denying `write` to a role does not stop it from changing a set: a row is changed by a `rec__`
  tool, not by `write`. Limit the step's `tools` instead, as `capture` does for the Reviewer.
