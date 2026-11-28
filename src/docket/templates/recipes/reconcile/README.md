# reconcile

## What it is for

Compare two exports of the same things (two lists of lines, each with an identifier and an amount)
and say, line by line, where they disagree and why. The work delegated is the reading of each
file into a set, the explanation of each difference by reading the two lines, and a report. The
comparison itself is not delegated: a query finds every difference, so no number in the result
comes from a model. It is for a `routine` pod (`docket init --blueprint routine`), a pod that works
in a folder.

## What it adds

- `records/side_a.yaml`, `records/side_b.yaml`: one set per export, with `ref` (the key: the
  identifier as the file writes it), `amount` (an integer in the smallest unit, so sums and
  comparisons are exact), `as_written` (the amount cell as the file writes it) and `label`. The
  names are `side_a` and `side_b` and not `left` and `right`, which are join keywords in SQL and
  would need quoting in every query.
- `records/differences.yaml`: one row per difference, with `ref` (the key), `kind` (`only_a`,
  `only_b` or `amount_differs`, as the query returns it: a column is a string, the set format has no
  closed values, so the check below holds the three), `amount_a`, `amount_b` and `explanation`.
- All three sets have scope `task`: a ref is unique within a task, so the next period's exports can
  carry the same refs. The two checks read the rows of the task they run in (`:task`); the queries
  the Analyst and the Writer run read the newest task that wrote `side_a` (the CTE `cur`), since
  only a check step can name its own task.
- `pipelines/reconcile.yaml`, five steps:
  1. `load` (Analyst): reads the two files the task names, one row per data line, into `side_a` and
     `side_b`, the text of each line copied as written. The task says how each file writes its
     amounts. An amount with two decimals becomes the integer without the point (`12.50` is `1250`);
     an amount already in the smallest unit is copied.
  2. `loaded` (a check, no model): a row that is returned is a line whose `amount` does not follow
     its `as_written` text, or a set with no row from this task. It sends the task back to `load`
     once.
  3. `match` (Analyst): runs the difference query below with `rec__query`, adds one `differences`
     row per result with the kind and amounts the query returned, and explains each by reading the
     two lines in the files. It does no arithmetic and never decides that a difference is fine. It
     runs the query again until it returns no row, so a result cut at the tool's row or character
     bound does not hide a difference: the next run returns the rest.
  4. `explained` (a check, no model): the completeness query below. It sends the task back to
     `match` once, naming the refs, and a second failure fails the task.
  5. `report` (Writer): exports `differences` into `differences.md` and the totals query into
     `report.md`, both with `rec__export`, so no row and no number passes through the model. The
     Writer holds no `rec__query` (its role denies `fetch`, and the records query is a read tool, so
     the denial takes it too), which is why it quotes nothing: it exports.
- No member and no role: the `routine` blueprint has the Analyst and the Writer.

## The check with no model

The difference query (what `match` runs; it returns the differences not yet recorded):

```sql
WITH cur AS (SELECT _task AS id FROM side_a ORDER BY _id DESC LIMIT 1), a AS (SELECT ref, amount FROM side_a WHERE _task = (SELECT id FROM cur)), b AS (SELECT ref, amount FROM side_b WHERE _task = (SELECT id FROM cur)), d AS (SELECT a.ref AS ref, 'only_a' AS kind, a.amount AS amount_a, NULL AS amount_b FROM a LEFT JOIN b ON b.ref = a.ref WHERE b.ref IS NULL UNION ALL SELECT b.ref, 'only_b', NULL, b.amount FROM b LEFT JOIN a ON a.ref = b.ref WHERE a.ref IS NULL UNION ALL SELECT a.ref, 'amount_differs', a.amount, b.amount FROM a JOIN b ON b.ref = a.ref WHERE a.amount <> b.amount), k AS (SELECT ref, kind, amount_a, amount_b, explanation FROM differences WHERE _task = (SELECT id FROM cur)) SELECT ref, kind, amount_a, amount_b FROM d WHERE ref NOT IN (SELECT ref FROM k) ORDER BY ref
```

It is a full comparison by two `LEFT JOIN`s and a `JOIN`, joined with `UNION ALL`: a ref only in
`side_a`, a ref only in `side_b`, and a ref in both with different amounts.

The completeness query (the `explained` step; one row is a failure):

```sql
WITH cur AS (SELECT :task AS id), a AS (SELECT ref, amount FROM side_a WHERE _task = (SELECT id FROM cur)), b AS (SELECT ref, amount FROM side_b WHERE _task = (SELECT id FROM cur)), d AS (SELECT a.ref AS ref, 'only_a' AS kind, a.amount AS amount_a, NULL AS amount_b FROM a LEFT JOIN b ON b.ref = a.ref WHERE b.ref IS NULL UNION ALL SELECT b.ref, 'only_b', NULL, b.amount FROM b LEFT JOIN a ON a.ref = b.ref WHERE a.ref IS NULL UNION ALL SELECT a.ref, 'amount_differs', a.amount, b.amount FROM a JOIN b ON b.ref = a.ref WHERE a.amount <> b.amount), k AS (SELECT ref, kind, amount_a, amount_b, explanation FROM differences WHERE _task = (SELECT id FROM cur)) SELECT ref, 'missing from differences' AS problem FROM d WHERE ref NOT IN (SELECT ref FROM k) UNION ALL SELECT ref, 'not a difference the query finds' FROM k WHERE ref NOT IN (SELECT ref FROM d) UNION ALL SELECT k.ref, 'kind or amounts differ from the query' FROM k JOIN d ON d.ref = k.ref WHERE k.kind IS NOT d.kind OR k.amount_a IS NOT d.amount_a OR k.amount_b IS NOT d.amount_b UNION ALL SELECT ref, 'no explanation' FROM k WHERE explanation IS NULL OR trim(explanation) = '' ORDER BY ref
```

What they catch: a difference the query finds that `differences` lacks (a difference left out), a
`differences` row the query does not find (an invented one), a row whose kind or amounts were
copied wrongly, and a row with no explanation. What they cannot catch: whether an explanation is
true, or sensible (any non-empty text passes), and whether the load step copied the files faithfully.

The load check (the `loaded` step):

```sql
WITH cur AS (SELECT :task AS id) SELECT 'side_a' AS side, ref, 'amount does not follow as_written' AS problem FROM side_a WHERE _task = (SELECT id FROM cur) AND CAST(replace(as_written, '.', '') AS INTEGER) IS NOT amount UNION ALL SELECT 'side_b', ref, 'amount does not follow as_written' FROM side_b WHERE _task = (SELECT id FROM cur) AND CAST(replace(as_written, '.', '') AS INTEGER) IS NOT amount UNION ALL SELECT 'side_a', '', 'no row from this task' WHERE NOT EXISTS (SELECT 1 FROM side_a WHERE _task = (SELECT id FROM cur)) UNION ALL SELECT 'side_b', '', 'no row from this task' WHERE NOT EXISTS (SELECT 1 FROM side_b WHERE _task = (SELECT id FROM cur)) ORDER BY side, ref
```

It catches an amount that was converted wrongly relative to the text the load step itself wrote in
`as_written`, and an empty set. It cannot compare a row with the file: nothing in docket reads a file
without a model, so what the recipe guarantees about loading is that every row it wrote is internally
consistent, not that every line of the file is there. Count them yourself: the number of rows
`docket pod records side_a` shows against the lines of the file.

The totals query (exported as `report.md`; the gap is subtracted by the query):

```sql
WITH cur AS (SELECT _task AS id FROM side_a ORDER BY _id DESC LIMIT 1), a AS (SELECT ref, amount FROM side_a WHERE _task = (SELECT id FROM cur)), b AS (SELECT ref, amount FROM side_b WHERE _task = (SELECT id FROM cur)), d AS (SELECT a.ref AS ref, 'only_a' AS kind, a.amount AS amount_a, NULL AS amount_b FROM a LEFT JOIN b ON b.ref = a.ref WHERE b.ref IS NULL UNION ALL SELECT b.ref, 'only_b', NULL, b.amount FROM b LEFT JOIN a ON a.ref = b.ref WHERE a.ref IS NULL UNION ALL SELECT a.ref, 'amount_differs', a.amount, b.amount FROM a JOIN b ON b.ref = a.ref WHERE a.amount <> b.amount), k AS (SELECT ref, kind, amount_a, amount_b, explanation FROM differences WHERE _task = (SELECT id FROM cur)) SELECT (SELECT COUNT(*) FROM a) AS lines_a, (SELECT SUM(amount) FROM a) AS total_a, (SELECT COUNT(*) FROM b) AS lines_b, (SELECT SUM(amount) FROM b) AS total_b, (SELECT SUM(amount) FROM a) - (SELECT SUM(amount) FROM b) AS gap, (SELECT COUNT(*) FROM d) AS differences
```

The export query (the rows of `differences.md`):

```sql
WITH cur AS (SELECT _task AS id FROM side_a ORDER BY _id DESC LIMIT 1) SELECT ref, kind, amount_a, amount_b, explanation FROM differences WHERE _task = (SELECT id FROM cur) ORDER BY ref
```

## How to use it

Put the two exports in the pod's folder (CSV or any text with one line per record), then:

```bash
docket init --blueprint routine --recipe reconcile     # a new pod on the current directory
docket pod update reconcile                            # onto an existing routine pod
docket task add "Reconcile first.csv (side_a, amounts in whole units with two decimals) against second.csv (side_b, amounts in the smallest unit)" --pipeline reconcile
docket run
docket pod records differences                         # each difference and its explanation
docket pod records side_a --sql "SELECT COUNT(*) FROM side_a"   # compare with the file's lines
```

`differences.md` and `report.md` are written in the folder. `docket pod update` checks every
document before it writes anything and is safe to run again; `--dry-run` shows the plan.

What you provide: the two exports, and in the task text which file is `side_a`, which is `side_b` and
how each writes its amounts. What you edit: the columns of the sets and the three queries
together (a different key, a date to match on, a tolerance) in `records/` and in
`pipelines/reconcile.yaml`; a query that no longer agrees with a column fails the step when it runs.

## Limits

- A ref must be written the same way in both files; `INV-001` and `inv-1` are two refs.
- Amounts are integers in the smallest unit; the load check understands an integer or exactly two
  decimals (`12.50`), nothing else. A thousands separator, a currency sign or another number of
  decimals fails `loaded`.
- A ref repeated inside one file keeps its first line: the add answers `created false`, the load
  step reports it, and nothing else does.
- `rec__query` returns at most 200 rows (default 50), and the characters of its answer are bound by
  the turn's tool-output cap (a few thousand on a small local model). `match` reads the query until it
  returns no row, which makes the bound a cost and not a loss; the check reads at most five rows and
  fails on any.
- There is no delete: a `differences` row the model invented stays, fails `explained` until the
  second try and fails the task. Queue a new task: its rows are its own.
- A task whose `load` wrote nothing fails `loaded`. One comparison at a time: the queries the
  Analyst and the Writer run read the newest task that wrote `side_a`.

## What it does not do

- It does not correct either side, post an entry, file anything or send a message. It reads two files
  and writes two files.
- It does not decide that a difference is acceptable, and it does not match a line to a line with a
  different ref (a payment split in two, a date shifted by a day): both show as differences.
- It does not check an explanation against the files.

## The work it mirrors

- Bank lines against invoices: `side_a` the statement, `side_b` the open invoices; a difference is a
  payment with no invoice, an invoice with no payment, or a payment of another amount.
- E-invoices against a ledger: `side_a` the invoices received, `side_b` the entries booked; a
  difference is an invoice not booked, an entry with no invoice, or a booked amount that is not the
  invoiced one.
- Stock against orders: `side_a` the counted quantities, `side_b` the quantities the orders imply; a
  difference is an item counted and not ordered, ordered and not counted, or counted in another quantity.

## What is not taken

- A live bank feed: it needs an OAuth consent and a second identity; a file export gives the same
  lines with neither.
- Filing the result with an authority (a return, a declaration): the person who signs it carries the
  liability, and no check here makes it the pod's.
