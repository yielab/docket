# review

## What it is for

Judge every item of a batch against every criterion of a checklist, and put what the judgment
rests on in front of a person. The work delegated is one verdict per item and criterion
(`meets`, `fails` or `unclear`), each with a reason and the exact words of the item it rests on;
the Writer then reports the findings. The pod is a `routine` pod: it works in a folder that holds
the items and the checklist file.

The jobs this mirrors, in neutral terms: a contract against a playbook, a document against a
policy, a change against a security checklist.

## The checks

Two checks judge the work, and only one of them is a query. The other is a person.

**The coverage check, with no model.** The `covered` step runs one `SELECT` over the pod's own
records, no agent turn and no token. It passes when the query returns no row, and a row names what
is wrong:

| Row | What it catches |
| --- | --- |
| `no criterion was loaded`, `no item was recorded` | a judge that wrote no checklist or opened no item |
| `no finding for this cell`, with the item and the criterion | an item with no row for a criterion |
| `verdict is not meets, fails or unclear` | a verdict written another way (`Pass`, `ok`) or left empty |
| `no quote for a meets` or `no quote for a fails` | a verdict with no words under it; `unclear` needs none |

A failing check sends the task back to `judge` once, and the judge's next turn is told the
message and the first five rows (`--- GATE FAILED: covered ---`). A second failure fails the task.
The query, as it is in `pipeline.yaml`:

```sql
WITH cur AS (SELECT _task AS t FROM (SELECT _task, _at FROM criteria UNION ALL
  SELECT _task, _at FROM items UNION ALL SELECT _task, _at FROM findings)
  ORDER BY _at DESC LIMIT 1)
SELECT 'no criterion was loaded' AS problem, '' AS item, '' AS criterion
  WHERE NOT EXISTS (SELECT 1 FROM criteria WHERE _task = (SELECT t FROM cur))
UNION ALL SELECT 'no item was recorded', '', ''
  WHERE NOT EXISTS (SELECT 1 FROM items WHERE _task = (SELECT t FROM cur))
UNION ALL SELECT 'no finding for this cell', i.item, c.criterion
  FROM items i JOIN criteria c ON c._task = i._task
  WHERE i._task = (SELECT t FROM cur)
  AND NOT EXISTS (SELECT 1 FROM findings f
    WHERE f._task = i._task AND f.item = i.item AND f.criterion = c.criterion)
UNION ALL SELECT 'verdict is not meets, fails or unclear', item, criterion
  FROM findings
  WHERE _task = (SELECT t FROM cur) AND coalesce(verdict, '') NOT IN ('meets', 'fails', 'unclear')
UNION ALL SELECT 'no quote for a ' || verdict, item, criterion
  FROM findings
  WHERE _task = (SELECT t FROM cur) AND verdict IN ('meets', 'fails')
  AND trim(coalesce(quote, '')) = ''
```

It looks at the newest task's rows: `criteria`, `items` and `findings` are sets with scope `task`
(one task's rows do not meet another's, and a checklist that changed between two reviews is read
again by the second), and the query has no task id, so it takes the task of the newest row of the
three sets.

**The sample, a person.** A verdict against a norm has no total that ties: there is no sum a
query can compare with what the item says, so a query can show that a cell was judged but not
that it was judged well. This job therefore always asks a person, on every task. The `sample`
step parks the task (`waiting_input`) with the question below; the person prints the rows, opens
the items, and answers `ok` or one line per row to change. The rows are every `fails` and
`unclear` row plus one `meets` row in five, picked by the row's own `_id` modulo 5, a rule a
person can run again and get the same rows:

```sql
SELECT cell, verdict, reason, quote FROM findings WHERE _task = (SELECT _task FROM findings ORDER BY _id DESC LIMIT 1) AND (verdict IN ('fails', 'unclear') OR (verdict = 'meets' AND _id % 5 = 0)) ORDER BY cell
```

Print it with `docket pod records findings --sql "<the query>"`. Check the criteria against the
checklist file too (`docket pod records criteria`): the judge loaded them, and a criterion it
left out of the set is a criterion nobody judged and no query can see.

A correction is a line `<item>/<criterion>: <meets|fails|unclear> | <reason> | <exact words>`.
The `apply` step is the Lead's, because an operator's answer reaches only the Lead's message: it
changes the named rows with `rec__findings__update`, sets `corrected` to true, and touches nothing
else. **A model applies the correction.** It copies the person's words, but a person does not
change a row directly, and a mistaken copy is not caught by a query (the verdict set and the quote
are, because `covered` ran before; a row changed here is not checked again). Answering `ok`
changes nothing; declining the question fails the task.

The task needs a person at the question, so it runs at autonomy level `L3`, the default of an attended pod. A task at `L4` or `L5` (a
lights-out profile's default is `L4`) is refused before any hop, because nobody could answer.

## What it adds

- `records/criteria.yaml`, `records/items.yaml`, `records/findings.yaml`: three sets, each with
  scope `task`.
  - `criteria`: `criterion` (the key, the checklist's own identifier), `text`.
  - `items`: `item` (the key, the file name), `source` (its path).
  - `findings`: `cell` (the key: the item, a slash and the criterion), `item`, `criterion`,
    `verdict` (`meets`, `fails` or `unclear`), `reason`, `quote`, `corrected`. The set format has
    no enumeration, so `verdict` is text and the `covered` query holds the three values.
  - The quote rule: a `meets` and a `fails` carry the exact words of the item they rest on; an
    `unclear` carries none when the item is silent, and the reason says so. The query checks that
    a quote is there, not that it is the item's words (a query cannot open a file): a person
    checks that in the sample.
- `pipeline.yaml`, bound as the pod's pipeline, five steps:
  1. `judge`: the Analyst on a `strong` model. It loads the checklist file into `criteria`, adds
     one `items` row as it opens each item, then one `findings` row per item and criterion.
  2. `covered`: the coverage query above, back to `judge` once.
  3. `sample`: an `input` step. The answer goes to `apply`; a decline fails the task.
  4. `apply`: the Lead writes the person's corrections into the rows.
  5. `report`: the Writer exports the findings into `findings.md` with `rec__export` (the rows do
     not pass through the model) and writes `report.md`: the counts by verdict, the `fails` rows,
     how many rows a person corrected, and a line saying every verdict is a model's.
- `skills/judge-against-a-checklist/SKILL.md`: how to judge one cell (the quote first, the verdict
  second, `unclear` rather than a guess, never infer what the item does not say), not the
  criteria. It is listed in the agents' prompt and read on demand with the `skill` tool.
- `pod.yaml`: members `analyst` and `writer`, for a `routine` pod.

Why five steps and not four: an operator's answer reaches the Lead's message and no other role's,
so the step that writes a correction into a row has to be the Lead's, and the Writer follows it.
Why the Analyst judges and not the Reviewer: the Reviewer's step ends in an `APPROVE` or
`REQUEST-CHANGES` verdict gate that a judging step has no use for, and a Reviewer holds no
`write`, which a `routine` pod's Analyst (the role that fills records) does. Both can add rows
(`rec__<set>__add` is a `record` tool; only `rec__export` needs `write`). The judge runs on a
`strong` model class, because judging against a norm is where a cheaper model is wrongest.

## How to use it

```bash
docket init <name> <folder> --blueprint routine --recipe review    # a new pod on the folder
docket pod update review                                           # onto an existing routine pod
```

Put the items and the checklist in the folder: one file per item, and `checklist.md` with one
criterion per line, each with its own identifier (`C1. ...`). Then queue one batch per task, and
answer the sample when the task asks:

```bash
docket task add "Judge every file in items/ against checklist.md" --pod <name>
docket run --pod <name>                  # parks at the sample
docket inbox                             # the question, with the sample query
docket pod records findings --sql "<the sample query>" --pod <name>
docket task answer <task> ok             # or the correction lines
docket run --pod <name>                  # applies, reports, ends done
docket pod records findings --pod <name> # the rows; findings.md and report.md are in the folder
```

There is no command that loads rows by hand: `docket pod records` only reads. That is why the
criteria are read from a checklist file by the judge, and why the file is the thing an operator
edits.

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan. To undo, `docket pod unset pipeline` and remove the skill from
`~/.docket/config/pods/<project>/skills/`; the rows are the pod's own data and stay in its
`records.sqlite`.

## What the operator edits

- The criteria: the checklist file, one criterion per line. A change takes effect on the next
  task; a finished task keeps the rows it was judged with.
- The sample rule: the `sample` step's message holds the query. Change the share of `meets` rows
  (`_id % 5`), or add a criterion that must always be sampled, and keep the query's two parts: the
  rows a model was unsure of and a spread of those it was sure of.
- The verdict values, in the `covered` query and the skill, together.

## What it does not do

- The coverage check proves a row exists for every item the judge opened and every criterion it
  loaded. It does not prove the judge opened every item the task named, or loaded every criterion
  of the file; the sample and the criteria list are where a person sees that.
- It does not prove a quote is in the item, or that a verdict is right. A `meets` with a real
  quote can still be wrong; the sample is the only judge of that, and it reads a fraction of the
  rows.
- A task whose judge wrote no row at all is not seen by the query, which looks at the newest
  task's rows: the older task's complete rows would pass it.
- A correction is applied by a model and is not checked again.
- Nothing in it knows what the checklist means: the criteria are text, and a criterion that two
  readers take differently makes `unclear` rows, not a verdict.
- One batch is one task. Items the task did not name are not seen, and there is no memory of an
  earlier batch's verdicts.
- Pointing the recipe at an item that is not text docket's `read` opens (a scan with no text
  layer) gives `unclear` rows or no rows, not a finding.

## What it is not for

The recipe judges documents against a checklist. A decision about a person is not that:

- **Screening people for a job** (a resume against a profile, a candidate against a score).
- **A final grade** (an exam, an essay, a thesis).
- **A decision on a claim or on coverage** (an insurance claim, a benefit, a loan).

A decision about a person stays with a person, and a model's verdict, even one a person sampled,
is not that person's decision. Do not point this recipe at them: the sample reads a fraction of the
rows, and a person who was never shown the rest has not decided anything about them.
