# produce

## What it is for

Draft a deliverable from a brief, with every requirement of the brief answered from a library of
sources. What is delegated is the drafting: the Analyst reads the brief and lists its requirements,
the Writer writes the deliverable and, for each requirement, the answer and the library entry it
rests on, and the Reviewer opens those entries. What stays a person's is accepting the result.

The pod is a `routine` pod on a folder that holds the brief and the library. The recipe adds
`analyst`, `writer` and `reviewer` to a pod that has none of them.

## The pipeline

1. `list` (Analyst): one row in the `requirements` set for each requirement of the brief, numbered
   as the brief numbers them. It invents none, merges none and splits none.
2. `draft` (Writer): `deliverable.md`, one section per requirement, and for each row its `answer`
   and its `source`. A requirement the library holds nothing for gets the source `none` and an
   answer that says what is missing; the Writer is told not to answer it from its own knowledge.
3. `covered` (a check with no model, described below). A requirement left without an answer or a
   source sends the task back to `draft` once, with the message and the refs.
4. `review` (Reviewer): `APPROVE` or `REQUEST-CHANGES`, with one rework back to `draft`. It opens
   every source a row names and checks that the answer says what the entry says.
5. `accept` (a question to a person): the task parks until someone answers. An answer accepts the
   deliverable and ends the task `done`. A decline sends the task back to `draft` once.

## The check with no model

`covered` runs this query on the pod's records, with no agent turn and no token, and passes when it
returns no row:

```sql
SELECT '(no requirement was listed)' AS ref WHERE NOT EXISTS (SELECT 1 FROM requirements WHERE _task = :task) UNION ALL SELECT ref FROM requirements WHERE _task = :task AND (trim(coalesce(answer, '')) = '' OR trim(coalesce(source, '')) = '')
```

It reads the rows of the task the step runs in (`:task`), so a brief left half answered by an earlier
task does not hold up the next one, and a task whose `list` step wrote no row fails the check. A returned row is a requirement with no answer or no source; the
Writer's next hop is shown the message and the first five.

What it catches: a requirement the Analyst listed and the Writer never answered, an answer with no
source, a source left blank. What it cannot: it knows that a source is named, not that the file
exists, and not that the answer is true to it. The word `none` is a source as far as the query is
concerned. Those two judgements are the Reviewer's step, and then the person's. The check also
cannot tell a listing that missed a requirement from a complete one; the Reviewer is told to count
the brief's requirements against the rows.

## What the operator provides

- **The brief**, `brief.md` in the pod's folder, with its requirements numbered. Name another file in
  the task's text if you like.
- **The library**, a folder of short documents the answers may rest on, `library/` by default; name
  another folder in the task's text. Headings and line numbers make a source easy to open. When two
  documents disagree, mark which is newer or final in the document itself: the Writer follows the one
  the library marks.
- **The task**, for example `docket task add "Draft the answer sheet from brief.md and the library
  folder"`. The last step asks a person, so the task needs level L3 (a pod's attended default); under a
  lights-out profile the task is refused until you add `--autonomy L3`.

The operator edits: the `instructions` of `list` and `draft` for the deliverable's form (a letter, a
table, a translation), the columns of `records/requirements.yaml` (an update only ever adds a
column), and the `accept` message.

```bash
docket init --blueprint routine --recipe produce   # a new pod on the current folder
docket pod update produce                          # onto an existing routine pod
docket task add "Draft the answer sheet from brief.md and the library folder"
docket run
docket pod records requirements                    # each requirement, its answer and its source
docket task answer <task> "Accepted"               # accept; add --decline to send it back
```

To send the deliverable back with changes, write them into `feedback.md` beside the brief and decline:
a decline carries no text of its own, and the Writer reads `feedback.md` when it exists.

## Limits

- The Reviewer's verdict is a model's. It opens the sources it is told to open, and a model can still
  approve an answer that stretches its source.
- A decline is allowed once; a second decline fails the task.
- The rows of a task belong to that task (`scope: task`): a second brief with the same numbers adds
  its own rows.
- One brief at a time: the queries the Reviewer and the report run read the task that wrote the
  newest row (only a check step can name its own task).

## What it does not do

- It sends nothing and files nothing. The deliverable is `deliverable.md` in the folder; submitting
  it, signing it and sending it are a person's, after the `accept` step.
- It does not check an answer against its source without a model, and it does not check a source
  file exists.
- It does not fetch anything: the Writer holds no web access, so the library is what is in the
  folder.

## The work it mirrors

- A proposal or a grant draft from an answer library: a requirement is a question of the call, a
  source is the passage of an earlier approved answer.
- Catalogue descriptions from a product sheet: a requirement is a field the listing needs, a source
  is the line of the sheet that states it.
- A translation checked against a glossary: a requirement is a passage to render or a term to use, a
  source is the glossary entry that fixes it.

## What is not taken, and why

- Text written in volume to rank in a search engine: the check proves every point is sourced, not
  that the text is worth reading, and there is no person accepting each piece.
- A court filing: a filing is signed by someone who answers for each line, and a model's review is
  not that.
- An application whose funder refuses generated text: that is the funder's rule, and the recipe
  cannot make a draft acceptable to it.

To undo:

```bash
docket pod unset pipeline
docket pod remove <project>-analyst   # only the members this recipe added
```
