# tdd

## What it is for

Test-driven development (Kent Beck's red, green, refactor): write a failing test first, then the
smallest change that makes it pass. The recipe checks the "red" step by running the tests, so an
Implementer cannot skip it.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `red`: the Implementer writes exactly one new failing test and changes nothing else.
  - `check-red`: a command step that runs `python3 -m pytest -q`. If the tests pass, the task
    fails; if they fail, as they should, the task goes on to `green`.
  - `green`: the Implementer makes the test pass, gated on its verify command.
- `skills/test-first/SKILL.md`: how to write the one failing test and make it pass without
  widening scope. It is listed in the agents' prompt and read on demand with the `skill` tool.
- No member: the pipeline uses the pod's `implementer`.

## How to use it

```bash
docket init --recipe tdd    # a new pod for the current repository
docket pod update tdd       # onto an existing pod
```

`docket pod update` checks the roster, the skill and the pipeline before it writes anything and is
safe to run again; `--dry-run` shows the plan without writing.

`check-red` runs `python3 -m pytest -q` as written: a command step's `run` takes no `${name}`
variables. For another test runner, run `docket pod export <dir>`, change that line in
`<dir>/pipeline.yaml`, then run `docket pod update <dir>`.

To undo:

```bash
docket pod unset pipeline
rm -r ~/.docket/config/pods/<project>/skills/test-first
```

## What it does not do

- `check-red` runs the whole suite, not only the new test: any failing test lets the task go on to
  `green`.
- It has no refactor step and no review.
