# Contributing to docket

This guide takes you from a fresh clone to a first change that can be merged: set up, find where
the code lives, make the change in the order the project requires, run the right checks, and write
the commit. Participation is covered by the [Code of Conduct](CODE_OF_CONDUCT.md); report a
vulnerability privately through [SECURITY.md](SECURITY.md), never in a public issue.

## Reporting bugs and proposing changes

Search the existing issues first. A bug report uses the
[bug report template](.github/ISSUE_TEMPLATE/bug_report.yml) and includes the steps to reproduce,
what you expected, what happened, `docket --version`, your OS and Python version, and the relevant
output. A proposal states the problem and the use case before any implementation idea.

## Setup

docket is a Python 3.11+ CLI (Typer, Rich, Pydantic) managed with
[`uv`](https://github.com/astral-sh/uv).

```bash
git clone https://github.com/YOUR-USERNAME/docket.git
cd docket
uv sync --all-extras --dev          # the package, the [mcp] extra and the dev tools
git checkout -b feature/your-change develop
```

Install every extra: without the `[mcp]` extra, `mypy src` reports three `anyio` errors in
`agent/tools/mcp_client.py` that are not real.

**Branches.** `develop` is the integration branch: branch from it and open the pull request against
it. `main` moves only by a fast-forward when a release is cut, so a pull request never targets
`main`.

## Where things are

All code is in `src/docket/`: `kernel/`, eleven layered contexts, `interfaces/` and one
`bootstrap.py` ([ADR 0030](docs/adr/0030-organize-by-context-and-refactor-by-tool.md)). The
contexts, bottom to top:

`platform` < `governance` < `agent` < `models` < `observability` < `pipeline` < `teams` <
`sandbox` < `operator` < `tasks` < `hops`

A context has at most two levels inside it: `domain/`, `application/` and `adapters/` where it needs
them, flat otherwise.

| What | Where |
| --- | --- |
| The tool chokepoint (`dispatch_tool`) | `agent/tools/registry.py` |
| The turn loop | `agent/loop.py`, `agent/loop_*.py` |
| Hop composition, gates, the dispatch driver | `hops/` |
| A task's status, the queue and claims | `tasks/` |
| Policies, approvals, the command classifier, the audit log | `governance/` |
| Pods, roles, the `.docket-meta.json` model (`teams/models.py`) | `teams/` |
| Providers and the model wire (`openai-chat`, `anthropic-messages`) | `models/` |
| The jail (Landlock + seccomp, Seatbelt, Docker) | `sandbox/` |
| The JSON store, git, processes, `fetch` | `platform/store.py`, `platform/git.py`, `platform/process.py`, `platform/fetch.py` |
| Every path under `DOCKET_HOME` | `kernel/home.py` |
| CLI commands and their Rich output | `interfaces/cli/commands/`, `interfaces/cli/render/` |
| The HTTP control plane | `interfaces/http/` |
| The Telegram bot | `interfaces/telegram/` |
| The only module that names a concrete adapter | `bootstrap.py` |

Specs are in `specs/`, tests in `tests/`, agent evals in `evals/`, guides in `docs/`.

### The import rules

`tests/architecture/` enforces these; they are not conventions.

| From | May import |
| --- | --- |
| `kernel` | nothing in `docket` |
| `<context>/domain` | `kernel`, its own `domain` |
| `<context>/application` | `kernel`, its own `domain` and `ports`, any module of a context below it in the layer order |
| `<context>/adapters`, `platform`, `sandbox` | `kernel`, `platform`'s `__init__`, the ports and domain types they implement |
| `agent` | `kernel`, `platform`'s `__init__`, its own modules |
| `interfaces` | `kernel`, `bootstrap`, any context |
| `bootstrap` | everything |

- A context imports only contexts below it. The known violations are a committed baseline that
  only shrinks.
- No function-local `docket.*` import: it hides a cycle.
- A module over **1,000 lines is a defect** (`tests/architecture/test_module_size.py`). Split it by
  what it does before it crosses, never to make the number agree.
- Only `interfaces/` prints. Status output goes through `interfaces/cli/render/ui.py`, and a command
  aborts by raising `typer.Exit`.
- Every `git` and `docker` shell-out and every jailed launch goes through `platform/git.py`,
  `platform/process.py` or `sandbox/launch.py`, so no other module knows those binaries.

### The two invariants

1. **Every tool call passes `dispatch_tool`** (`agent/tools/registry.py`). The policy engine, the
   approvals, the command classifier and the audit log mean something only if a tool can run from
   exactly one place. `tests/guards/test_dispatch_chokepoint_scan.py` fails any second path.
2. **docket-owned JSON is written only by `platform/store.py`** (atomic write, file lock, `.bak`
   rotation, mode 0600). The one exemption is the append-only JSONL of the trace
   (`observability/trace.py`) and the audit log (`governance/audit.py`).

Workspace directories are created `700` and files `600`.

## Making a change

Every behaviour change follows the same order (see [AGENTS.md](AGENTS.md), "Change contract"):

1. **Amend the spec.** Find the owning spec in `specs/` and change the requirement, its version and
   its Status line. Commands and flags are in `specs/api/cli-interface.spec.md`; `--json` shapes in
   `specs/data/cli-json-shapes.spec.md`.
2. **Write a test that fails** against the current code, in the file its lane and module name call
   for (see "Where a test goes").
3. **Make the smallest change** that turns it green.

A pure move or rename adds no test: `uv run pytest --co -q` and `uv run pytest tests/architecture`
are its check.

**Delete what you replace.** docket keeps no compatibility shim, alias or deprecated path inside the
tree; a change that supersedes something removes it in the same work. Public deprecations follow
[SUPPORT.md](SUPPORT.md).

**A change to what the agent sees or may do is measured.** A prompt, a context rule, a role, a
pipeline, a guardrail or the default model names its eval suite, its threshold and its base commit
before it starts, and adds the eval task first when none captures the defect (`specs/test-framework.md`,
"Agent evals"; [evals/README.md](evals/README.md)). Nothing in CI sees a model's output, so a green
build says nothing about the agent's work.

### Adding a command or a verb

The CLI has ten top-level commands (`init status inbox task run pod log setup start stop`); new
work is almost always a verb or a flag under one of them.

1. Specify it in `specs/api/cli-interface.spec.md` (and its `--json` shape in
   `specs/data/cli-json-shapes.spec.md`).
2. Write the Typer function in `src/docket/interfaces/cli/commands/<group>.py`; the tree is
   registered in `interfaces/cli/app/__init__.py`. Its help is its docstring and ends with an
   `Example:` line, which the invocation guard runs against the live tree. A new top-level
   command also takes its place in a help panel in `interfaces/cli/render/help.py`.
3. Put the logic in the owning context and any I/O behind that context's `adapters/` or in
   `platform/`.
4. Test it in the unit file for the module, and add a golden case under `tests/golden/` when the
   output is frozen.
5. Regenerate the reference: `uv run python scripts/gen_cli_docs.py`.

## Where a test goes

`specs/test-framework.md`, "Lanes and placement", is the contract.

| Lane | Holds | Runs |
| --- | --- | --- |
| `tests/unit/` | one file per `src/docket/` module, declaring `SUBJECT = "docket.<context>.<module>"`; no subprocess, socket or sleep | default suite |
| `tests/integration/<context>/` | several modules, or a real process or socket | default suite |
| `tests/guards/` | AST and layout invariants, with shrink-only baselines | default suite |
| `tests/architecture/` | the import contracts and the module-size limit | default suite |
| `tests/contracts/` | wire contracts | default suite |
| `tests/e2e/` | whole journeys as `docket` subprocesses against a fake model | CI job `e2e` |
| `tests/agent/` | anything that reads prose or builds an artifact; each file declares `LANE`, `REASON`, `RETIRE_WHEN` | CI job `agent-lane` |
| `tests/golden/` | byte-for-byte CLI output | CI job `golden` |
| `evals/` | tasks a real model runs, with hidden checks | by hand, never in CI |

The default suite is `testpaths` in `pyproject.toml`. Every test runs inside a throwaway docket home
(`tests/conftest.py` enters `use_home`), so no test touches your real `~/.docket`.

## Checks

Run what the step needs, not everything every time. Measured costs are in
`.agents/skills/docket-spec-work/references/validation.md`.

**Every commit** (about 4 s warm):

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest --co -q
```

**While working:** only the test file of the module you changed, by path:
`timeout 120 uv run pytest tests/unit/<context>/test_<module>.py`.

**Before opening a pull request:**

```bash
uv run pytest -n auto --dist loadfile -q                # the default suite (about 85 s)
bash tests/golden/run.sh verify-all                     # when CLI output can change
bash scripts/validate-specs.sh                          # when a spec changed
uv run python scripts/gen_cli_docs.py --check           # when a command or its help changed
uv run python scripts/maint/comment_lint.py --check <touched files>
uv run pytest tests/e2e -n auto -q                      # when a tool's output, the wire, the home layout or the HTTP API changed
```

`./tests/run-all-tests.sh` runs the default suite and the golden suite together.

**CI runs the rest** on every push (`.github/workflows/ci.yml`): the agent lane
(`uv run pytest tests/agent`, about five minutes), the e2e lane, the suite on a host with no
sandbox backend (`scripts/maint/pytest-without-sandbox.sh -q`), the evaluator's tests
(`uv run pytest evals/tests -q`) and reference solutions
(`uv run python -m evals.evaluator.run check-solutions`), the dependency floor, ShellCheck, the
generated-docs drift checks, the strict docs build and the artifact-installed release journey
(`uv run python scripts/release_journey.py`). Run one of these locally when your change touches its
subject. The generated files and their checks:

| Generated file | Regenerate with (add `--check` to verify) |
| --- | --- |
| `docs/commands.md` | `uv run python scripts/gen_cli_docs.py` |
| `docs/recipes.md` | `uv run python scripts/gen_recipe_docs.py` |
| `docs/contracts/config-v1/` | `uv run python scripts/gen_config_schemas.py` |
| `docs/contracts/operator-v1.1/`, `operator-v2/` | `uv run python scripts/gen_operator_schemas.py` |
| `docs/contracts/evidence-v1.1/` | `uv run python scripts/gen_evidence_schema.py` |
| `docs/assets/*.png`, `*.gif` | `uv run python scripts/render-doc-assets.py` |

**The stop rule.** A check that fails again after one fix is a finding: report it with the failing
line and your hypothesis instead of iterating until it is green.

## Rules that have cost this project time

Each rule is written down because breaking it cost real work here.

1. **A guard is not evidence until you have seen it fail.** Plant the drift, watch the check go
   red, restore it, watch it go green, and say so in the pull request. A guard you only ever saw
   pass may be checking the wrong set.
2. **Never edit a counting script or regenerate a golden to make a claim agree.**
   `scripts/validate-specs.sh` is the guard, not the claim. Regenerate a golden only for a
   deliberate CLI change or a factually false old line, and explain the diff line by line.
3. **Prove "pre-existing" in a clean worktree** (`git worktree add` at the base commit, then
   `uv sync --all-extras --dev`). A `git stash` restores neither deleted files nor the environment,
   so it is not a baseline.
4. **Isolation is part of done.** Every path docket writes is a `Home` field or property in
   `kernel/home.py`; a test that needs its own home enters `use_home(Home(root))` rather than
   patching constants (`tests/guards/test_docket_home_isolation.py` checks this). A test must not
   depend on the host's sandbox either: stub `sandbox_availability` or skip with a named reason.
   `scripts/maint/pytest-without-sandbox.sh` is the check for a host with no backend; forcing
   `DOCKET_SANDBOX_BACKEND=none` is not.
5. **Re-verify a gap list before working from it.** A list of what is missing is a claim about the
   tree and goes stale like one.
6. **A comment that states a constraint is not code that applies it.** Before repeating "docket does
   X", find the reader on the live path that does it.
7. **Mechanical work is a script.** Moving files, rewriting paths or regenerating reference docs is
   done by a script under `scripts/maint/` or `scripts/`, not by hand-editing many files.

## Comments and docstrings

A comment answers **why**, never **when** or **from where**. Card ids, phase numbers, dates and
narration of what a deleted thing used to do belong in git history. Keep any sentence whose loss
would let someone introduce a bug: why a constant has its value, why something fails closed, why
two similar things differ. A docstring is one line unless it states a contract. When in doubt, keep.

`uv run python scripts/maint/comment_lint.py --check <paths>` reports archaeology against a
baseline that may only fall. The docstring-length budget is enforced separately by
`tests/guards/test_comment_hygiene.py`; a `#` comment above a `def` does not count against it.

## Documentation

- The README describes what exists; requirements live in `specs/`, and a test answers to the spec,
  never to the README. When your change makes a README sentence false, rewrite it in the same
  commit and name it in the body.
- Never hand-edit a generated file (table above); put command prose in the command's docstring and
  recipe prose in the recipe's own `README.md`, then regenerate.
- Do not overclaim. docket measures tokens and shows no dollar figure; the audit log is
  tamper-evident, never tamper-proof; enforcement covers the tool calls docket dispatches, not the
  whole machine; there is no hosted service and no tenants. Agent-lane tests reject these false
  claims.
- Write analysis and plans in the issue or pull request, not as new files in the tree.

## Commits

```text
Fix: resolve the pod for a project name with dashes

The pod set verb now slugifies a name that contains uppercase letters or
underscores before looking the pod up, so --pod My_App finds my-app.
```

- The subject is `Type: description`: `Add`, `Feature`, `Fix`, `Refactor`, `Test`, `Spec`, `Docs`,
  `Remove`, `Chore` or `Release`.
- The body says what changed and why, and names any README sentence or spec it rewrote.
- ASCII only. No AI or `Co-Authored-By` trailer, whatever your tooling adds by default.
- The repository is public: scrub home-directory paths, usernames and client names from every diff
  before committing.

## Questions

Open an issue.
