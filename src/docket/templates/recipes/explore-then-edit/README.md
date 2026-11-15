# explore-then-edit

## What it is for

Map the code before changing it. A Researcher on the cheap model class finds the code the task
touches, so the Implementer starts from a map instead of searching on its own turn.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `explore` (Researcher, `model: cheap`, which
  overrides the `researcher` archetype's `strong` for this step only) -> `build` (Implementer, with
  the Researcher's findings as its handoff) -> `review` (Reviewer).
- The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it back
  to `build` once.
- Three members, `researcher`, `implementer` and `reviewer`, each added if the pod has none.

## How to use it

```bash
docket init --recipe explore-then-edit    # a new pod for the current repository
docket pod update explore-then-edit       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo (remove a member only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-researcher
docket pod remove <project>-reviewer
```

## What it does not do

- It has no planning step and no verify gate on `build`: the Reviewer's verdict is the only gate.
- It does not split the mapping; for two Researchers working in parallel, see `parallel-explore`.
