# hacker-news

## What it is for

A team that watches Hacker News: it records the most commented stories with a summary and the
discussion of each, and reports on the last week and on everything it has recorded. It runs on
the `routine` blueprint (`docket init --blueprint routine`): Lead, Analyst, Writer and Reviewer on a
working directory. The Analyst collects and summarises, the Writer writes the two report files,
and the Reviewer checks and cannot write.

## What it adds

- `services/hn.yaml`: the service `hn`, the public Hacker News search API at
  `https://hn.algolia.com/api/v1` (no key, host `hn.algolia.com`). Two `GET` operations, both
  read: `svc__hn__search` (the front page, or the stories since a date) and `svc__hn__comments`
  (the comments of one story). A service document cannot fix a query value, so every parameter is
  optional and the pipeline's instructions name the exact values; `attributesToHighlight=none` and
  `attributesToRetrieve` keep a response to a few kilobytes, which a small local model needs.
- `records/stories.yaml`: the set `stories`, keyed by the story's `id`, with `title`, `url`,
  `points`, `comments`, `captured` (the day the story was posted), `summary` and `discussion`. A
  story already in the set is returned, not added again, so a second digest of the same page
  leaves one row per story. The row's `_at` says when docket captured it.
- `pipelines/digest.yaml`: a named pipeline. The Analyst reads the front page and adds the five
  most commented stories, then reads each story's comments and fills `summary` and `discussion`
  (what people agree on, dispute, and the notable objections). The Reviewer lists the newest rows
  with `rec__query` and answers `APPROVE` or `REQUEST-CHANGES`, with one rework.
- `routines/weekly-report.yaml`: on Mondays at 08:00 UTC (set `tz` for another time zone) the
  service queues a task on the blueprint's own pipeline (compile -> draft -> review). The Analyst
  compiles with `rec__query`; the Writer exports the stories captured in the last seven days into
  `report.md` with `rec__export`, most commented first, with each story's summary and discussion,
  and writes `analysis.md` over everything the set holds.
- No member and no role: the blueprint has them.

## How to use it

```bash
docket init --blueprint routine                          # a new pod on the current directory
docket pod update hacker-news                            # adds the service, the set, the pipeline and the routine
docket task add "Digest the front page" --pipeline digest
docket run
docket pod records stories                               # the rows
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing. The routine fires only while the service is running
(`docket start`); the same report can be run once by hand with `docket task add`.

To undo, delete `routines/weekly-report.yaml`, `pipelines/digest.yaml` and `services/hn.yaml`
from `~/.docket/config/pods/<project>/`. The rows stay in the pod's `records.sqlite`.

## What it does not do

- It does not open the linked article: a summary rests on the title and on the comments the API
  returns (four per story).
- The service is reached by docket's own process, not from the jail, and only on
  `hn.algolia.com`.
- The search API is public and rate limited; a digest makes about six calls (one search, and one
  comments call per story).
