# mutation

## What it is for

Mutation testing: a test suite is only as good as the share of deliberate bugs it catches. This
recipe fails a task when the tests do not kill enough mutants of the source files the task
changed. It uses [mutmut](https://pypi.org/project/mutmut/) 3.x and works on Python only.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `plan` (Lead) -> `build` (Implementer, gated on its
  verify command) -> `check-mutation-score`, a command step with a 900-second timeout.
- The command step reads `DOCKET_BASE_COMMIT` and `DOCKET_HEAD_COMMIT`, lists the Python source
  files added or modified between them (test files and `__init__.py` excluded), runs
  `mutmut run` for those modules and reads `mutants/mutmut-cicd-stats.json` from
  `mutmut export-cicd-stats`.
  - The score is killed / (killed + survived + timeout + suspicious + no_tests + segfault).
  - Below the threshold (80 percent by default) the step fails and so does the task.
  - No changed source file, or no mutants produced, passes with a message.
  - The `mutants/` directory is removed afterwards unless it already existed.
- No member, role or policy.

## How to use it

mutmut must be installed where docket runs (`pip install mutmut`). When it is not on `PATH`, the
step fails with that message; it never passes silently.

```bash
docket init --recipe mutation    # a new pod for the current repository
docket pod update mutation       # onto an existing pod
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

The step's command is a single `python3 -c '...'`. docket classifies only that line: `python3` is
on the curated allowlist, so the step runs without an `allowCommands` entry. The script then
starts `git diff --name-only --diff-filter=AM`, `mutmut run <modules>` and
`mutmut export-cicd-stats` as its own subprocesses, which the classifier does not see.

The step declares two settings under its own `env:`:

- `MUTATION_THRESHOLD`: the passing score in percent, default `80`.
- `MUTATION_CMD`: the mutmut command, default `mutmut`.

To change them, run `docket pod export <dir>`, edit the `env:` values in `<dir>/pipeline.yaml`,
then run `docket pod update <dir>`. For anything else, edit the script in the same file.

To undo:

```bash
docket pod unset pipeline
```

## What it does not do

- It does not limit mutation to the changed lines. mutmut 3 mutates by module name and has no path
  flag, so the step passes each changed file as a module glob (`src/pkg/calc.py` becomes
  `pkg.calc.*`) and every function in that file is mutated.
- It strips a leading `src/` or `lib/` only. mutmut must be able to find the code: a `src/` or
  `lib/` directory, a package directory named like the repository, or `source_paths` set in
  `pyproject.toml` or `setup.cfg`.
- It needs the build step's work committed: with no base or head commit, the step fails.
- It replaces the pod's pipeline. To combine it with another pipeline recipe, copy the
  `check-mutation-score` step into that pipeline.
