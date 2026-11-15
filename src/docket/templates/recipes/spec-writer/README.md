# spec-writer

## What it is for

Tests first, written by a different model. One model writes tests from the brief alone; another
implements against them. A model that writes both the tests and the code can make them agree with
each other instead of with the brief.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `write-tests`: the Implementer role on `openai/gpt-4.1-mini`, told to write failing tests from
    the brief and no implementation code.
  - `build`: the Implementer on `anthropic/claude-sonnet-4-6`, gated on its verify command, so the
    tests must pass for the task to finish.
- The `model:` on each step wins over the pod's default and over any `docket setup model set` pin.
- No member, role or setting.

## How to use it

Both providers must be reachable before a task runs. `--no-preset` registers a provider without
changing the model of every role:

```bash
docket setup provider add anthropic --no-preset
docket setup provider add openai --no-preset
```

`ANTHROPIC_API_KEY` and `OPENAI_API_KEY` in the environment also work.

```bash
docket init --recipe spec-writer    # a new pod for the current repository
docket pod update spec-writer       # onto an existing pod
```

`docket pod update` checks the pipeline before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

To undo:

```bash
docket pod unset pipeline
```

## What it does not do

- It does not check that the new tests fail before `build`; that is an instruction to the model.
  To enforce it, copy the `check-tests-fail-on-base` step of the `anti-tautology` recipe into this
  pipeline after `build`.
- It has no planning step and no review.
