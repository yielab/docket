# anti-tautology

## What it is for

A test is evidence only if it can fail. A test that already passes on the code from before the
task does not test the task. This recipe fails a task whose new or changed tests pass on its base
commit.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `plan` (Lead) -> `build` (Implementer, gated on its
  verify command) -> `check-tests-fail-on-base`, a command step.
- The command step reads `DOCKET_BASE_COMMIT` and `DOCKET_HEAD_COMMIT`, lists the test files added
  or modified between them, checks the base commit out in a disposable detached worktree, copies
  those files in as they are at the head, and runs them there.
  - If they pass on the base, or collect no tests, the step fails and so does the task.
  - If they fail on the base, the step passes. Any failure counts, including an import error for
    code the task adds.
  - If no test file changed, the step passes with a message.
  - The worktree is always removed afterwards.
- No member, role or policy.

## How to use it

```bash
docket init --recipe anti-tautology    # a new pod for the current repository
docket pod update anti-tautology       # onto an existing pod
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

The step's command is a single `python3 -c '...'`. docket classifies only that line: `python3` is
on the curated allowlist and the script contains no `${`, `$(`, backtick, `eval` or `exec`, so
the step runs without an `allowCommands` entry. The script then starts its own subprocesses,
which the classifier does not see: `git diff --name-only --diff-filter=AM`,
`git worktree add --detach`, `git show <head>:<file>`, `git worktree remove --force` and the test
runner.

The step declares two settings under its own `env:`:

- `ANTI_TAUTOLOGY_GLOB`: comma-separated file-name globs, default `test_*.py,*_test.py`.
- `ANTI_TAUTOLOGY_RUNNER`: the runner command, default `python3 -m pytest -q`.

To change them, run `docket pod export <dir>`, edit the `env:` values in `<dir>/pipeline.yaml`,
then run `docket pod update <dir>`. For anything else, edit the script in the same file.

To undo:

```bash
docket pod unset pipeline
```

## What it does not do

- It reads the runner's exit code for one run over all the changed files, not each test: one test
  that fails on the base is enough for the step to pass, even if other new tests in the same run
  already passed.
- It needs the build step's work committed: with no base or head commit, the step fails.
- It replaces the pod's pipeline. To combine it with another pipeline recipe, copy the
  `check-tests-fail-on-base` step into that pipeline.
