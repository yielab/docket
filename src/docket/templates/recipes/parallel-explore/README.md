# parallel-explore

## What it is for

Map a change from two sides at once. The Lead splits the work in two, two Researchers on the cheap
model class map one half each at the same time, and the Implementer edits with both maps.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `lead`: the Lead scopes the change and splits it in two.
  - `explore`: a parallel group of `map-a` and `map-b`, both Researchers on `model: cheap`. Each
    one's instructions name one half of the Lead's plan and its paths, so the two do not overlap.
    The group finishes when both have.
  - `build`: the Implementer, with both findings as its handoff, gated on its verify command. A
    failed gate sends the task back to `lead` once.
- Two members, `researcher` and `implementer`, each added if the pod has none.

## How to use it

```bash
docket init --recipe parallel-explore    # a new pod for the current repository
docket pod update parallel-explore       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo (remove the Researcher only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-researcher
```

## What it does not do

- It has no review: the verify command is the only gate.
- It does not check that the two halves are disjoint; that rests on the Lead's plan.
