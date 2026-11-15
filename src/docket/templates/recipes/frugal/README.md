# frugal

## What it is for

Keep an ordinary build within a token cap. Planning and review run on the cheap model class, the
strong class is kept for the Implementer, and the pod stops at a fixed number of tokens.

## What it adds

- Two pod settings:
  - `budgetTokens: 1000000`. Before each hop docket compares the tokens the pod has counted with
    the cap, and a hop runs under what is left. At the cap the task is blocked and the pod pauses:
    no further task is claimed until `docket run --resume` or a new `budgetTokens`.
  - `turnTimeoutS: 600`, the time limit of each agent turn.
- `pipeline.yaml`, bound as the pod's pipeline: `plan` (Lead, `model: cheap`) -> `build`
  (Implementer, gated on its verify command) -> `review` (Reviewer, `model: cheap`).
  `model: cheap` applies to that step only; the Lead's and the Reviewer's own model are not
  changed.
- The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it back
  to `build` once.
- One member, `reviewer`, added if the pod has none.

## How to use it

```bash
docket init --recipe frugal    # a new pod for the current repository
docket pod update frugal       # onto an existing pod
```

`docket pod update` checks the roster, the settings and the pipeline before it writes anything and
is safe to run again; `--dry-run` shows the plan without writing. `docket status` shows the tokens
counted and `docket pod plan` shows the cap.

To undo (remove the Reviewer only if this recipe added it):

```bash
docket pod unset pipeline
docket pod unset budgetTokens
docket pod unset turnTimeoutS
docket pod remove <project>-reviewer
```

## What it does not do

- It counts tokens, not money: docket reports no price or cost.
- The cap is for the whole pod, not one task; `docket task add --max-tokens` caps a single task.
- It does not choose which model is cheap or strong; the pod's model policy does
  (`docket setup model`).
