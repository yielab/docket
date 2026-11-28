# tdd

## What it is for

Test-driven development (Kent Beck's red, green, refactor): write a failing test first, then the
smallest change that makes it pass. The work delegated is one test that does not pass yet, then
the change that makes it pass. The check is the pod's own verify command (`docket pod set
verify`), expected to fail after the first step and to pass after the second.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `red`: the Implementer writes exactly one new failing test and changes nothing else. Its
    verify command runs afterwards and its outcome is inverted: a failing command (the expected
    "red") sends the task on to `green`; a passing one fails the task with
    `step 'red' outcome PASS routed to fail`, because the new test passed before any change.
  - `green`: the Implementer makes the test pass, gated on the same verify command.
- `pod.yaml` sets `requireVerify`: a pod with no verify command fails the task at `red` with
  `verifyCmd required but not set`, never reads it as red. Set one first:
  `docket pod set verify "<command>" --member <implementer>`.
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

The recipe names no test runner: the verify command is whatever the pod already runs to judge its
code. `docket pod show` prints it; run it by hand in the repository before the first task to see
the state the pod starts from.

To undo:

```bash
docket pod unset pipeline
docket pod unset requireVerify
rm -r ~/.docket/config/pods/<project>/skills/test-first
```

## What it does not do

- The check is the whole verify command, not only the new test: any failing test lets the task go
  on to `green`.
- Nothing runs the verify command on the task's base before `red`. A check that already fails
  before the task (a broken build, a test that was red already) also reads as red. Run the verify
  command by hand first (`docket pod show` prints it). `docket pod check` does not do this: it
  asks what the pod's rules would allow a command, and runs nothing.
- A verify command that cannot run at all also reads as red: with isolation on, a toolchain the
  sandbox may not read exits 126 before any test runs. The task then fails at `green`, where the
  same command must pass. Grant the toolchain once with `docket setup sandbox read add <path>`.
- It does not look at which files `red` touched: the instruction asks for a test and nothing
  else, and the check cannot tell.
- It has no refactor step and no review.
