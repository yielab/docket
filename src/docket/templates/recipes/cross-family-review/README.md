# cross-family-review

## What it is for

A reviewer from the same model family tends to share the implementer's blind spots. This recipe
has the Implementer build on an Anthropic model and the Reviewer judge on an OpenAI model.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `build` (Implementer on
  `anthropic/claude-sonnet-4-6`, gated on its verify command) -> `review` (Reviewer on
  `openai/gpt-4.1-mini`). The `model:` on each step wins over the pod's default and over any
  `docket setup model set` pin.
- The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it back
  to `build` once.
- One member, `reviewer`, added if the pod has none.

## How to use it

Both providers must be reachable before a task runs. `--no-preset` registers a provider without
changing the model of every role:

```bash
docket setup provider add anthropic --no-preset
docket setup provider add openai --no-preset
```

`ANTHROPIC_API_KEY` and `OPENAI_API_KEY` in the environment also work.

```bash
docket init --recipe cross-family-review    # a new pod for the current repository
docket pod update cross-family-review       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo (remove the Reviewer only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-reviewer
```

## What it does not do

- It does not choose the models for you: change the two `model:` lines in `pipeline.yaml` to use
  other families.
- It has no planning step: the task goes straight to the Implementer.
