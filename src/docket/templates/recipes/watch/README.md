# watch

## What it is for

Watch public sources on a schedule and keep what they publish as rows. The work delegated is
reading each source the pod declares, recording what is new as one row per item (its address, the
day the source dates it and a summary of two or three sentences), and reporting on the week. It
runs on the `routine` blueprint (`docket init --blueprint routine`): Lead, Analyst, Writer and
Reviewer on a working directory. The Analyst reads and records, the Writer writes the two report
files, and the Reviewer reads and cannot write.

Two sources ship, one trade each, to show that the recipe is not one source under another name:

- `hn`: the front page of Hacker News, a stand-in for mentions and for what a market is talking
  about. A story is summarised from its title and its comments.
- `govuk`: the pages a tax authority has published or changed most recently, on the United
  Kingdom government's public search, a stand-in for a compliance watch on regulatory pages. A
  page is summarised from its title and its description.

## The check that judges it, with no model

A `complete` step runs between the capture and the review. It is one query over the pod's rows
that must return no row; a row it returns names what that row lacks, and the task goes back to
the capture step once with that list:

```
SELECT id, source, trim(CASE WHEN url IS NULL OR url = '' THEN 'url ' ELSE '' END ||
CASE WHEN captured IS NULL OR date(captured) IS NULL THEN 'captured ' ELSE '' END ||
CASE WHEN summary IS NULL OR trim(summary) = '' THEN 'summary' ELSE '' END) AS lacks FROM
items WHERE url IS NULL OR url = '' OR captured IS NULL OR date(captured) IS NULL OR
summary IS NULL OR trim(summary) = ''
```

It catches a row with no address, no day (or a day that is not a date) or no summary, whichever
source it came from. A second failure fails the task: it does not pass a row it could not mend.

It cannot tell whether a summary is true to its page: a summary that is fluent, present and wrong
passes. It does not open the address, so it cannot tell that the address is real, or that it
belongs to the item. It does not know whether the item is new, or whether the source returned
everything it should have. The Reviewer step reads the summaries after it, and it is a model's
verdict: it cannot open the pages either.

## What it adds

- `services/hn.yaml`: the service `hn`, the public Hacker News search API (no key, host
  `hn.algolia.com`). Two read operations: `search` (the front page) and `comments` (the comments
  of one story).
- `services/govuk.yaml`: the service `govuk`, the United Kingdom government's public search API
  (no key, host `www.gov.uk`). One read operation, `search`, whose answer is cut to four fields:
  `title`, `link`, `public_timestamp` and `description`.
- `records/items.yaml`: the set `items`, keyed by `id`, with `source`, `title`, `url`, `captured`
  and `summary`. An id is the service's name, a colon and the source's own identifier
  (`hn:9001`, `govuk:/guidance/some-page`), so two sources whose own identifiers look alike cannot
  collide, and an item already in the set is returned, not added again. `captured` is the day the
  source dates the item; the row's `_at` says when docket captured it. The columns only one
  source has (a story's points and comment count) are not in the set: a summary says what they
  meant. A column an operator needs is one more line in this document.
- `pipelines/digest.yaml`: `capture` (the Analyst), `complete` (the check above) and `review`
  (the Reviewer, one rework). The pipeline names no source. The Analyst is told to read each
  service the pod declares as its operations' descriptions say, and the source-specific guidance
  (which parameters to pass, which items to take, how an id, an address and a day are made) is
  the `description` of each operation.
- `routines/daily-digest.yaml`: every day at 06:00 UTC the service queues a task on the `digest`
  pipeline.
- `routines/weekly-report.yaml`: on Mondays at 08:00 UTC it queues a task on the blueprint's own
  pipeline (compile, draft, review). The Analyst compiles with `rec__query`; the Writer exports
  the items captured in the last seven days into `report.md` with `rec__export`, newest first,
  with each item's source, address and summary, and writes `analysis.md` over everything the set
  holds.
- No member and no role: the blueprint has them.

## How to use it

```bash
docket init --blueprint routine --recipe watch    # a new pod on the current directory
docket pod update watch                           # onto an existing routine pod
docket task add "Digest the sources" --pipeline digest   # one digest now, instead of waiting
docket run
docket pod records items                          # the rows
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing. The routines fire only while the service is running
(`docket start`).

### One source or both

The pod reads every service it declares, so a source is chosen by which service documents the
pod holds. To watch one, delete the other's file from `~/.docket/config/pods/<project>/services/`
(`hn.yaml` or `govuk.yaml`). Nothing in the pipeline changes. The rows the other source already
produced stay in the set.

To watch something else with a source that ships, change what its operation's description says to
pass: for `govuk`, the two `filter_` values name the body and the kind of page, and a `q` of search
words narrows it. Edit the document in the pod's `services/` directory and run `docket pod update`.

### The routines

Both are documents in the pod's `routines/` directory. Change a schedule by editing its `schedule`
(a five-field cron expression) and `tz` (a zone name, for another time zone) and running
`docket pod update`; set `enabled: false` to stop one. A routine does not fire for a slot the
service missed while it was not running, and it does not fire while its previous task is still
running.

### Adding a source of your own

A source is one service document, `services/<name>.yaml`. Nothing else changes. It must give:

- a base address and the host it answers on, with no key in the document (a source that needs a
  key is not taken here, and one behind OAuth is not taken at all);
- read operations only (`GET`), each with its parameters declared. A document cannot fix a query
  value, so every parameter is optional and the operation's `description` names the exact values
  to pass; a parameter name must be a plain identifier, so a source that filters with bracketed
  names cannot be declared;
- a list of items, each with a stable identifier, a title, a date and an address (or a way to
  build one), and a short text to summarise. Cut the answer with `response` to the fields the
  summary needs: a small model reads little;
- a `description` on each operation that says which items to take, and how an `id` (the service's
  name, a colon, the source's identifier), `title`, `url` and `captured` are made from them.

Read the source's terms first. A page whose terms forbid storing it, or building a database from
it, is not a source: docket keeps every tool result in the task's session and trace, and the rows
are a store. Check also that the source is meant to be read by a program and that its rate limit
fits a call a day.

## What it does not do

- It does not open the page an item points to. A summary rests on what the service returns: a
  story's title and four comments, a page's title and description.
- It does not decide whether an item is new except by its id: an item the source changed keeps
  its row and its first summary.
- The services are reached by docket's own process, not from the jail, and only on their own
  hosts.
- The sources are public and rate limited; a digest makes one call for each source and one more
  for each story it summarises.
- Nothing here has run on a schedule for a week: the daily and weekly routines are exercised by
  hand in the tests, not on the clock.
- It sends nothing anywhere: the report is two files in the working directory.

## The work it mirrors

A row is the same shape whatever is watched. What changes is the service:

- competitor prices: one row per product page, with the price in the summary and the day it was
  seen;
- public tenders and grants: one row per notice, with the body, the deadline and what is asked;
- regulatory pages: one row per notice or changed guidance page, with what changed;
- mentions: one row per post or article that names a subject, with what it says.

## What is not taken, and why

- A source behind OAuth: it needs a second identity and a consent a person must give, and an
  unattended pod has neither.
- A page whose terms forbid storing it: the rows are a store, and the task's trace keeps the
  result.
- A source that has to be searched in real time, or that is a feed pushed to the pod: the pod
  reads on a clock and does not listen.
- A page that is only a web page with no interface for programs: reading it is scraping, which
  this recipe does not do.
- Outbound messages about what was found: a watch records and reports; telling someone is a
  different job with its own limits.
