# web-research

## What it is for

Answer a question from the web and the repository at once. The Lead splits the question into
sub-questions; three Researchers on the cheap model class work them in parallel, two on the web and
one in the repository; the Analyst draws conclusions from their replies and the Writer drafts the
answer.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `lead` (Lead) -> `research` (a parallel group of
  `web-a`, `web-b` and `repo`, all Researchers on `model: cheap`) -> `analyst` -> `writer`.
  - Each web Researcher searches with the pod's `svc__search__search` operation, then reads the
    pages it picks with `fetch`. A PDF among them is read by docket's own interpreter inside the
    jail.
  - The repository Researcher uses `grep` and `read` only.
  - The pages stay in each Researcher's own session; only its reply reaches the Analyst.
- `services/search.yaml`: the service `search`, one `GET /search` operation (`q`, `format=json`),
  access `read`, on a local SearXNG at `http://127.0.0.1:8888`. Applied into the pod.
- `searxng/settings.yml`: the settings the SearXNG container reads. Not applied:
  `docket setup search searxng` copies it under the home with a random `secret_key`.
- `brave/services/search.yaml`: the same service for the Brave Search API (`q`, `count`; access
  `read`). Not applied: `docket setup search brave` copies it into the pod.
- Three members, `researcher`, `analyst` and `writer`, each added if the pod has none.
- `needs: [fetch-hosts, search-host, isolation]` in `pod.yaml`: `docket init --recipe` and
  `docket pod update` print which of these are still missing, each with the command that fixes it.

## How to use it

```bash
docket init --recipe web-research    # a new pod for the current repository
docket pod update web-research       # onto an existing pod
```

`docket pod update` checks the roster, `services/search.yaml` and the pipeline before it writes
anything and is safe to run again; `--dry-run` shows the plan without writing.

The recipe needs three things the operator sets up. A team that works in a folder (the `respond`
blueprint) needs only the third: under the jail its `fetch` reads any public host with no list. A
team on a repository needs all three.

1. The hosts whose pages the Researchers may read, for a team on a repository or one whose jail
   does not run. `fetchDomains` replaces the pod's list, so give the whole list:

   ```bash
   docket pod set fetchDomains '*.wikipedia.org,docs.python.org'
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

To undo (remove a member only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-researcher
docket pod remove <project>-analyst
docket pod remove <project>-writer
docker rm -f docket-searxng           # the container, if you started it
docket setup secret remove brave-search   # the Brave key, if you stored one
```

## What it does not do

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
