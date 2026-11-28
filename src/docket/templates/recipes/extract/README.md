# extract

## What it is for

Turn the documents in a folder into rows, and know with no model whether the rows are whole and
add up. The work delegated is reading each document and recording what it holds: one row per item
and one row per document, with the total the document itself states. Two queries judge the rows,
and the report is the rows exported to files without passing back through a model.

It is for a `routine` pod (a pod that works in a folder). The pipeline has four steps:

1. `capture`: the Analyst reads the folder with `glob`, `read` and `grep`, and records the rows
   with `rec__documents__add` and `rec__items__add`, each item with its `source`. It holds no
   shell.
2. `complete`: a query that must return no row (a check step, no model, no tokens). A row it
   returns sends the task back to `capture` once, with its message.
3. `tie`: a second query of the same kind: the items of each document add up to the total that
   document states. It also sends the task back once.
4. `report`: the Writer exports the rows with `rec__export` into `items.csv` and `totals.csv` in the
   working directory. It holds no shell and no tool to add a row, and the rows never pass through
   the model.

## The checks that judge it, with no model

The first query, `complete`, returns one row for each of these, and the task passes the step when
it returns none:

- nothing is captured (the `documents` set is empty);
- an item names a document that no `documents` row stands for (a mistyped source);
- a document has no item;
- a document states no total;
- an item has no amount;
- an item's `ref` does not begin with its `source`.

```sql
SELECT 'nothing captured' AS problem, NULL AS source, NULL AS ref
WHERE NOT EXISTS (SELECT 1 FROM documents)
UNION ALL SELECT 'item names a document that was not captured', source, ref
FROM items WHERE source NOT IN (SELECT source FROM documents)
UNION ALL SELECT 'document has no item', source, NULL
FROM documents WHERE source NOT IN (SELECT source FROM items)
UNION ALL SELECT 'document states no total', source, NULL
FROM documents WHERE stated_total IS NULL
UNION ALL SELECT 'item has no amount', source, ref
FROM items WHERE amount IS NULL
UNION ALL SELECT 'ref does not begin with its source', source, ref
FROM items WHERE substr(ref, 1, length(source) + 1) <> source || ':'
```

The second query, `tie`, returns the documents whose items do not add up to the total the document
states, with both figures. It catches a line missed, a line counted twice, a subtotal recorded as an
item, and a figure misread:

```sql
SELECT d.source, d.stated_total, COALESCE(SUM(i.amount), 0) AS items_sum
FROM documents d LEFT JOIN items i ON i.source = d.source
GROUP BY d.source, d.stated_total
HAVING COALESCE(SUM(i.amount), 0) IS NOT d.stated_total
```

When a query returns rows, the Analyst's next hop is given the step's message and the first five
rows, in a `--- GATE FAILED: <step> ---` section. A step that sends the task back more than once
fails the task, so a task that ends `failed` at `complete` or `tie` names the rows still wrong.

A query that the store refuses (a column that does not exist, say) fails the task with the store's
message and routes nowhere.

## Amounts are whole numbers

`amount` and `stated_total` are integers in the smallest unit: cents, grams, minutes. A total of
12.50 is `1250`; a discount is a negative amount. SQLite adds decimal numbers as binary floating
point, where 0.1 + 0.2 is not 0.3, so a `tie` over decimals can fail on documents that are right, or
pass on ones that are not. Whole numbers add exactly. If your documents hold something that is not a
number (a count with a unit, a range), store it as text and compare it exactly in a query of your
own; do not add it.

## What it adds

- `records/items.yaml`: the set `items`, key `ref`: `ref`, `source`, `page` (empty when the document
  has no pages), `label` and `amount`. `ref` is the file name, a colon and the item's own number or
  line (`notes-1.txt:3`), so two documents never share a key and a second add of the same item
  returns the row that exists.
- `records/documents.yaml`: the set `documents`, key `source`: `source` and `stated_total`.
- `pipeline.yaml`, bound as the pod's pipeline, with the four steps above.
- `pod.yaml` names the members `analyst` and `writer`, each added only if the pod has none: the
  `routine` blueprint has both. Its Lead and Reviewer are not used. Both are starter or built-in
  roles, so the recipe ships no role file.

`amount` and `stated_total` are not `required` on purpose. A required column makes the add tool
refuse a row, and an item the model cannot read disappears, which `tie` then reports as a sum that
does not match. A row with the figure empty is recorded, and `complete` names it.

## How to use it

```bash
docket init <name> <folder> --blueprint routine --recipe extract   # a new pod on the folder
docket pod update extract                                          # onto an existing routine pod
docket task add "Extract the items and totals of every document in this folder"
docket run
docket pod records items                                           # the rows
```

`docket pod update` checks every document and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing. `docket pod plan` lists the four steps; the
two checks read `checks records: ...` with `gate: no row`. The files `items.csv` and `totals.csv`
are written in the folder.

## What the operator edits

The sets and the two queries are one piece of work: edit them together.

- **The set's columns.** The shipped columns are a worked example. Change `records/items.yaml` and
  `records/documents.yaml` in the recipe directory (or in the pod's own `records/` folder) to what
  your documents hold, then run `docket pod update`. An update only adds a column; it never removes,
  renames or retypes one, so a column you do not want stays unused.
- **The two queries.** `complete` and `tie` are written against the shipped column names. Rename a
  column and the query that names it fails the task with SQLite's message. Add a column that a
  document must always have, and add an arm to `complete` for it (`UNION ALL SELECT 'item has no
  <column>', source, ref FROM items WHERE <column> IS NULL`). Put the totals your documents state
  (a net, a tax, a gross) in `documents` as columns and add a `tie` query for each.
- **The instruction of `capture`**, which says what a document's items and its stated total are in
  your work, and the two `rec__export` statements of `report`.

## Limits

- The checks read both sets whole, not one task's rows, and the report exports them whole. A second
  task over another folder adds to the same sets. Use one pod for one batch, or filter the export
  by `_task` or `source`.
- `complete` cannot see an item the Analyst never recorded in a document that has other items; only
  `tie` can, and only when the document states a total. A document with no stated total cannot be
  tied: it is reported by `complete`.
- A row that already exists is returned, not replaced. When a later task finds the document changed,
  the Analyst corrects the row with `rec__items__update`.
- `read` opens text. A scanned page or a photograph is not read.
- The checks prove the rows agree with each other and with the totals the documents state. They do
  not prove the Analyst read a figure right when a wrong figure and a wrong total are consistent.
- Nothing here samples rows for a person to look at. Open `items.csv` against a few documents before
  you rely on a batch.

## The work it mirrors

Each is a pod on a folder, one row per item and a total to tie.

- Invoices and receipts: one item per line, the invoice's stated total; the tie is the invoice's
  own arithmetic.
- Leases and contracts: one row per payment or term, the amount the document states for the period.
- Forms: one row per answer, a count the form states; the tie is the number of answers.
- Survey answers: one row per respondent's answer, the number of respondents a summary page states.
- Catalogue rows: one row per product line in a supplier's sheet, the page's stated count or sum.

## What is not taken, and why

- Medical coding, and a decision on a claim or on coverage: a person signs these, and the liability
  does not transfer to a pipeline that agrees with itself.
- Anything filed with an authority (a tax return, a customs declaration, a court filing): the rows
  would be a draft for a person to check and sign, not a result.

## What it does not do

- It does not send the rows anywhere. They stay in the pod's `records.sqlite` and the two files.
- It does not read a document a second time to confirm a figure: the check is arithmetic over what
  the Analyst recorded.
- Rows cannot be deleted. A wrong row is corrected with an update; to start clean, use a new pod.

To undo:

```bash
docket pod unset pipeline
```

The rows are the pod's own data and stay in its `records.sqlite`.
