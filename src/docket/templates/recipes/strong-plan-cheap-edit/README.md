# strong-plan-cheap-edit

## What it is for

Spend the strong model class where judgement matters. The Lead plans on the strong class and the
Implementer carries the plan out on the cheap class, with the verify command as the check.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `plan` (Lead, `model: strong`) -> `build`
  (Implementer, `model: cheap`, gated on the pod's verify command). A failed gate sends the task
  back to `build` once.
- One member, `implementer`, added if the pod has none.
- `shape: build`: it applies to a pod on the `build` blueprint only.

## How to use it

```bash
docket init --recipe strong-plan-cheap-edit    # a new pod for the current repository
docket pod update strong-plan-cheap-edit       # onto an existing pod
```

The gate runs the pod's verify command; set it if the pod has none:

```bash
docket pod set verify "<test command>" --member <project>-implementer
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo:

```bash
docket pod unset pipeline
```

## What it does not do

- It does not set the verify command.
- It has no review: the verify command is the only gate.
