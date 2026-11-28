# research

## What it is for

Answer a question from the web and the repository, and hand over a written report. The Researcher
searches with the pod's search service, reads pages with `fetch` and the repository with `grep` and
`read`, and writes the report itself, citing only what it opened. The Reviewer must approve it.

The check that judges the report is the Reviewer step, said plainly: it is a model's verdict
(`APPROVE` or `REQUEST-CHANGES`), not a mechanical check, with one rework: a `REQUEST-CHANGES` sends
the task back to the Researcher once. Nothing in docket opens a cited page to confirm it says what
the report claims.

## Why two steps

The pipeline is the shortest one that none of the longer ones beat detectably, measured on three small
research tasks of the eval suite `capability`, three trials each, with one hosted model:

| Pipeline | Done and passing | Ended waiting for a person | Counted tokens per trial |
| --- | --- | --- | --- |
| Lead, Researcher, Analyst, Writer, Reviewer | 5 of 9 | 3 | 332,101 |
| Lead, Researcher, Writer, Reviewer | 6 of 9 | 2 | 338,139 |
| Researcher, Reviewer (this recipe) | 9 of 9 | 0 | 265,934 |

Paired by task, no pipeline differs detectably from another (this one against the longest: +33.3
points, 95% interval -32.0 to +98.7), so the shortest ships. In the longer pipelines the hops that
stopped to ask a person were Writer hops: a Writer holds no `fetch` and cannot settle a doubt about
a source itself. Limits: three small closed questions, one model, nine trials per pipeline; nothing
here measures a broad question that needs many pages.

## A broader question

A question that needs a scoping step or a separate writing step is an operator's pipeline: write it
in the pod's `.docket/` (see the pipeline section of `docs/AGENT-TEAMS.md`). The starter roles
`analyst` and `writer` exist for it.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `researcher` (searches with `svc__search__search`,
  reads the pages it picks with `fetch` and the repository with `grep` and `read`, and writes the
  report) -> `reviewer`.
  - The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it
    back to the Researcher once.
  - A PDF among the pages is read by docket's own interpreter inside the jail.
- `services/search.yaml`: the service `search`, one `GET /search` operation (`q`, `format=json`),
  access `read`, on a local SearXNG at `http://127.0.0.1:8888`. Applied into the pod.
- `searxng/settings.yml`: the settings the SearXNG container reads. Not applied:
  `docket setup search searxng` copies it under the home with a random `secret_key`.
- `brave/services/search.yaml`: the same service for the Brave Search API (`q`, `count`; access
  `read`). Not applied: `docket setup search brave` copies it into the pod.
- Two members, `researcher` and `reviewer`, each added if the pod has none. `researcher` is a
  starter archetype and `reviewer` is built in (`docket pod roles`), so the recipe ships no role
  file.
- `needs: [fetch-hosts, search-host, isolation]` in `pod.yaml`: `docket init --recipe` and
  `docket pod update` print which of these are still missing, each with the command that fixes it.

## How to use it

The recipe is measured on a pod that works in a folder (a `routine` or `respond` pod). On a `build`
pod the Lead and the Implementer stay in the roster and the pipeline does not use them: the task
runs the Researcher and the Reviewer only.

```bash
docket init --recipe research    # a new pod for the current repository
docket pod update research       # onto an existing pod
```

`docket pod update` checks the roster, `services/search.yaml` and the pipeline before it writes
anything and is safe to run again; `--dry-run` shows the plan without writing.

The recipe needs three things the operator sets up. A team that works in a folder (the `respond`
blueprint) needs only the second: under the jail its `fetch` reads any public host with no list. A
team on a repository needs all three.

1. The hosts whose pages the Researcher may read, for a team on a repository or one whose jail
   does not run. `fetchDomains` replaces the pod's list, so give the whole list:

   ```bash
   docket pod set fetchDomains '*.wikipedia.org,www.rfc-editor.org'
   ```

   `*.wikipedia.org` covers every subdomain but not the apex. The search service is reached by
   docket's own process, not by `fetch`, so its host is not listed here.

2. A search service that answers (see "Search" below). `search-host` is met when the service
   named `search` is declared and a `GET` of its base URL answers within two seconds. It never
   blocks an update, and pages the agent already knows still read without it.

3. Isolation on, because docket reads PDFs in the jail:

   ```bash
   docket setup sandbox on
   ```

### Search

docket has no search tool of its own, and a search site is not a search API: tried directly,
DuckDuckGo answered with a challenge page and Bing with links unrelated to the query. A pod
searches through a service it declares, named `search`. There are two ways to have one:

| | SearXNG (the default) | Brave Search API |
| --- | --- | --- |
| Cost | free | an API key |
| Runs | in Docker on this machine, `127.0.0.1:8888` | at the provider |
| Set up | `docket setup search searxng` | `docket setup search brave` (the key from a hidden prompt or `--stdin`) |

The recipe already declares the SearXNG service in the pod. One command writes the settings the
container needs and prints the line that starts it:

```bash
docket setup search searxng            # for the pod of the current directory; --pod NAME for another
docker run -d --name docket-searxng ...   # the line the command printed, with the real settings path
docket pod show                        # needs search-host: ready once the container answers
```

The command is safe to run again: it keeps the settings (and the key in them), leaves a matching
service document as it is and prints the line again. docket never starts or supervises the
container. The settings turn JSON output on and SearXNG's limiter off, because the instance
listens on the loopback only. There is one service named `search` per pod: another provider
replaces `services/search.yaml`, and the pipeline does not change.

For Brave:

```bash
printf '%s' "$BRAVE_KEY" | docket setup search brave --stdin   # for the pod of the current directory; --pod NAME for another
docket pod show                        # needs search-host: ready (brave)
```

The command reads the key from a hidden prompt on a terminal or from `--stdin`, never from an
argument, stores it as the secret `brave-search`, and writes `brave/services/search.yaml` as the
pod's `services/search.yaml`, replacing the SearXNG one. The header `X-Subscription-Token` carries
`${secret:brave-search}`; the document holds the reference, never the key. The key never travels
over docket's HTTP API: a plan of record sees the provider in the pod report (`search`) and
switches it by applying a directory whose `services/search.yaml` is the one it wants; for Brave
the report's `fix` is the command to run on the machine (`docket setup secret set brave-search
--stdin`). `search-host` counts Brave as ready when that secret is stored; docket makes no call to
Brave to find out, because a probe would spend the key's quota. Switch back with
`docket setup search searxng`, which keeps the stored key.

## From a report to items for a plan of record

A report is prose. A plan of record accepts items, so the pod keeps them as rows:

1. The pod declares a record set: a `records/<set>.yaml` document (`kind: records`, a `key` column
   and the columns of one proposed item) in a directory applied with `docket pod update <dir>`.
   See the `extract` recipe for two worked sets.
2. The last working step, the Researcher, is told in its pipeline `instructions` to add one row per
   proposed item with the set's `rec__<set>__add` tool. A repeated key returns the row that exists,
   so a resumed hop writes it once. The recipe's own pipeline does not do this: it declares no
   set, so the instruction is the operator's to add to a copy of the pipeline.
3. The plan of record reads the rows with `GET /pods/<pod>/records/<set>` (or
   `docket pod records <set>` on the machine), and decides which become its items.

To undo (remove a member only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-researcher
docket pod remove <project>-reviewer
docker rm -f docket-searxng           # the container, if you started it
docket setup secret remove brave-search   # the Brave key, if you stored one
```

## What it does not do

- It does not check a claim against its page: the Reviewer's verdict is a model's, and a model can
  approve a report that cites a page it did not read or states what no page says.
- It sends nothing outside the machine; for that, see the `respond` blueprint and the `outward`
  recipe.
- It does not start or supervise SearXNG. SearXNG forwards each query to public engines, which can
  throttle heavy use; a burst of queries or a week of use has not been measured.
- It does not decide whether Brave's terms allow your use. As read on 2026-11-05 (the API terms
  are headed "Last updated: 1 Sep, 2026"):
  - Section 3(b)(i) forbids storing, caching or building a database of Search Results "other than
    transient storage"; section 3(b)(xiii) forbids using them to create, train, evaluate or
    benchmark AI models or services; section 13(c)(ii) requires destroying them on termination
    unless an Order Form says otherwise.
  - brave.com/search/api says results may be stored "with a plan that includes storage rights". Which
    plans include them, and the exact wording of the transient-storage allowance, were not
    confirmed; read brave.com/search/api and the terms before you subscribe.
  - docket keeps a tool result after the turn that made it: it stays in the Researcher's session
    for the next turns, and in the task's trace until trace retention removes it (and in an
    exporter you enabled at a privacy level that carries tool output). Under the terms as read,
    that is storage beyond a single turn unless your plan or an Order Form allows it. docket does
    not train or evaluate a model on results. SearXNG involves no Brave term; the public engines
    it queries have their own.
