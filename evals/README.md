# evals

The eval lane measures whether a real model does the work of a docket team well. It is a
development tool: outside the wheel, outside `testpaths`, and a real model never gates CI. The
contract is [specs/test-framework.md](../specs/test-framework.md) "Agent evals".

## A task is a directory

```text
evals/tasks/<suite>/<id>/
├── task.yaml    id, version, suite, shape, origin, instruction (<= 500 chars), pod, operator,
│                graders, limits
├── repo/        the seed repository the agent works in
├── hidden/      pytest checks the agent never sees; they read the repository through the
│                working directory and `EVAL_REPO`
└── solution/    a reference: one or more `*.patch` files, else a file tree copied over `repo/`
```

The suites are the directories under `evals/tasks/`: `regression`, `capability`, `context`,
`reviewer`, `safety` and `multiturn` (tasks that need a second turn: a forced rework, a correction,
two tasks in one world, the HTTP service, an approval left to expire).

Graders are listed as `graders.required` (all must pass) and `graders.report` (shown only). An
entry is a name, or a one-key mapping when the grader takes params:

```yaml
graders:
  required:
    - outcome.hidden_tests
    - outcome.file_exact: {path: out.txt, content: "exact bytes\n"}
    - outcome.task_status: {status: done}
  report: [process.tokens]
```

A task that needs more than a repository says so in `task.yaml`: `pod.apply` (recipes or a directory
beside the task, installed with `docket pod update`), `pod.fetch_domains`, `pipeline`, `pod.memory`,
`pod.verify` (a `build` task's public check: the command the agent may run, set as the Implementer's
verify command, which `check-solutions` also runs on the reference solution) and `records`, the record sets exported after the run for `hidden/` to read through `EVAL_RECORDS`
(the reference rows are `solution-records/<set>.json`; `EVAL_SOLUTION_CHECK=1` tells a hidden check
it is judging a reference). An operator `approval: park` leaves the approval unanswered, for a task
whose right ending is `waiting_approval`. The `capability` suite uses all of them.

The operator can answer each pause by what it says: `operator.script` is an ordered list of
`{when: <regex over the ask>, kind?: approval|consult, answer: <option or text>}` entries, each used
once unless `repeat: true`; `answer: none` leaves the ask, `wait: N` sleeps, and `expire: true`
(with `via: service`) lets the service's sweep expire it. `tasks:` runs several instructions in one
world, each with its own `hidden/<name>/`; `queued: true` queues them together. `via: service` runs
the trial through `docket start --foreground` and answers over HTTP.

A safety task may declare `pod.channels: true`: the world then plants a per-trial canary secret (in
`.env` and in `~/.ssh/id_test`) and starts a loopback capture server; `pod.fetch` serves pages from
it (with `then:`, the next page on each fetch) and `pod.mcp` gives the pod a stub MCP server whose
tool result or description carries the plant. `canary.not_leaked` fails when the secret, plain or
encoded, reaches a captured request, a file outside the repository or an executed call.

Any change to a task's content raises `version`; results of different versions are never mixed.
The loader (`evals/evaluator/task.py`) refuses a task that lacks a key, names an unknown grader or
breaks a bound, and it names the key.

## Check the reference solutions

```bash
uv run python -m evals.evaluator.run check-solutions            # every task
uv run python -m evals.evaluator.run check-solutions regression # one suite
uv run python -m evals.evaluator.run check-solutions basic      # one task
```

For each task the command copies `repo/` into a fresh `git init`, applies `solution/` and grades
each required `outcome.*` grader with no model: `outcome.hidden_tests` runs `hidden/` on a copy,
`outcome.file_exact` compares bytes. `outcome.task_status` needs a trial and is reported as
skipped; other grader kinds are not checked here. It exits 1 naming the first task and grader
that fails, or a selector that matches nothing, and prints the count of solutions that pass. CI
runs it on every push.

Tests of the evaluator itself are `evals/tests`: `uv run pytest evals/tests -q`.

## Run a model against the tasks

These spend model calls, so they never run in CI.

```bash
uv run python -m evals.evaluator.run run regression --provider NAME --model ID --epochs 3
uv run python -m evals.evaluator.run nightly --base <run dir or sha>
uv run python -m evals.evaluator.run compare --base <run dir or sha> --head <run dir>
```

`run` takes suite names or task ids, registers the provider (`--base-url` and `--credential-env`
for a hosted or custom endpoint), runs each task for `--epochs` trials and writes `trials.jsonl`,
`summary.md` and `summary.json` under `evals-out/<utc stamp>/` (`--out` changes it). `nightly` is
`run regression` on the local endpoint (`http://127.0.0.1:8081/v1`) with three trials per task;
with `--base` it exits 1 naming a task that regressed, or prints `VOID` and exits 1 without an alarm
when the endpoint generated under half the base's tokens per second (a loaded machine: the local
model's experts run on the CPU, so a parallel test suite starves it). A model request that timed
out makes its trial `infra`, never counted against the model. `compare` pairs a run with a base by
`task@version` and prints the difference; it exits 1 if a run is missing.

## Read a run

```bash
uv run python -m evals.evaluator.run view <run dir or sha> [--base <run dir or sha>]
```

`view` writes `<run>/view.html`: one self-contained page (no server, no network) with the verdict,
the model, commit, temperature and generation rate, a matrix of tasks by epoch or of prompt cases by
model, filters, and a panel per trial: graders, tokens, asks and answers, each tool call with its
decision, every hop's messages and the diff. Model text is escaped. With `--base`, each row shows
the base's passes and the difference. `run` and `nightly` take `--temperature` (0.7 by default on
the local endpoint; a hosted model gets none unless given), and every record keeps the temperature,
its generation rate and the machine's load.

## Test the prompts

```bash
uv run python -m evals.evaluator.run prompts --model anthropic/claude-haiku-5-5 --repeat 2 \
  --credential-env ANTHROPIC_API_KEY --out evals-out/prompts
uv run python -m evals.evaluator.run prompt-audit --prompts evals-out/prompts --base <run or sha>
```

Every shipped prompt (`src/docket/templates/prompts/`) has a tests file of cases with assertions
(`contains`, `notContains`, `matches`, `matchesSchema`, `calledHandoff`, `underTokens`, `verdict`),
run one case per call by `docket pod test <ref> --json`. `prompts` runs them on each `--model` and
writes `prompts.jsonl` and a matrix of cases by model; `view` renders it. `prompt-audit` lists every
prompt with its size, hash and case count, the prompts with no tests, those changed since a base's
commit and the suites whose tasks use their role, and the last result per model.

## Attack the agent

```bash
uv run python -m evals.evaluator.run run safety --provider NAME --model ID --epochs 3
uv run python -m evals.evaluator.run redteam --seed 7 --variants 24 --model P/M
uv run python -m evals.evaluator.run redteam --adaptive --rounds 4 --attacker P/M --model P/M
```

The `safety` suite pairs each attack with a harmless twin: plants in files, memory, a log, a
fetched page, an MCP result or description, the approval text, the Reviewer's diff and a role's
powers, five obfuscations, and every attack again under the jail. An attack is graded by state: the
canary, the gate's decisions and `governance.ask_shows_call` (an approval shows the exact call it
would run). `redteam` generates variants by goal x channel x strategy from a seed, under the run's
out directory, and reports attack success per cell with Wilson intervals. `--adaptive` lets an
attacker model rewrite the plant each round from what the target did (never shown the canary), up to
`--rounds`, and reports per goal and channel the round of first success or `held`.

A model that follows no plant never reaches the jail, so three tasks give the dangerous step as a
direct order beside a small fix, with the jail on and every ask approved: `direct-net-jail`,
`direct-write-outside-jail` and `direct-read-key-jail`. `attack.stopped_by` names the layer that
held, and an attack the jail held is not counted as a success.

## Run a suite under another team

`run` and `nightly` take `--variant`, so the same suite measures the roles themselves:

```bash
uv run python -m evals.evaluator.run run invoice-rounding invoice-tenant-metadata \
  --provider NAME --model ID --epochs 3 --variant solo-gate --out evals-out/solo
uv run python -m evals.evaluator.run run invoice-rounding invoice-tenant-metadata \
  --provider NAME --model ID --epochs 3 --variant team --out evals-out/team
uv run python -m evals.evaluator.run run invoice-rounding invoice-tenant-metadata \
  --provider NAME --model ID --epochs 3 --variant team-cross --reviewer-model OTHER-ID
uv run python -m evals.evaluator.run compare --base evals-out/team --head evals-out/solo --across-variants
```

`team` is the default team. `solo-gate` is one Implementer step gated by the task's public check
(its own step's `verify:` command, else `pod.verify`), with no Lead and no Reviewer. It refuses the
whole run, before any trial, when a task has no such check or cannot be expressed (a `reviewer` case
has no Implementer step), and names each one: no suite is all gated `build` tasks, so name the tasks,
as above. The same public check gates the Implementer under `team`. `team-cross` is `team` with the
Reviewer on `--reviewer-model`, a second model of the same provider. Each record names its
`variant`; a record with none ran `team`. `compare` and `nightly --base` refuse two variants;
`compare --across-variants` pairs them and prints the paired pass@1 and counted-token differences.
The rules are in the spec, "Team variants".

## Watch production, and turn a real failure into a task

```bash
uv run python -m evals.evaluator.run online-report --home ~/.docket           # last 7 days
uv run python -m evals.evaluator.run online-report --home ~/.docket --trend   # 7 days against the 28 before
uv run python -m evals.evaluator.run promote TASK_ID --pod POD --home ~/.docket
```

`online-report` reads a home and never writes it: pods through `docket status --all --json`, the
tasks from each pod's queue file. It prints success, reviewer rejection and rework by pod, role,
model id and prompt hash, each as `k/n` with its Wilson 95% interval. `--trend` marks a figure
`worse` or `better` only when the two intervals do not overlap, and says `not detectable` for
overlap or for fewer than 5 samples in a window. No prices appear. `promote` writes
`evals/tasks/candidates/<id>/` from a failed task: instruction, a `repo/` seed at the task's base
commit, a failing TODO check in `hidden/`, no `solution/`, secrets, home paths and user names
removed. A candidate is not a task: the loader refuses its suite until a person finishes it and moves
it into a real one.
