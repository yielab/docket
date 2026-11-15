# reflexion

## What it is for

Bounded self-critique, after Reflexion (Shinn et al., "Reflexion: Language Agents with Verbal
Reinforcement Learning"): a change is critiqued and revised before it counts as final, and the
critique-and-revise loop has a fixed limit.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `build` (Implementer, gated on its verify command)
  -> `critique` (Reviewer).
- The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it back
  to `build`, at most twice. The rework is a pipeline edge, not advice the Implementer can ignore.
- One member, `reviewer`, added if the pod has none.

## How to use it

```bash
docket init --recipe reflexion    # a new pod for the current repository
docket pod update reflexion       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo (remove the Reviewer only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-reviewer
```

## What it does not do

- The critique comes from the Reviewer, a separate read-only member, not from the Implementer's
  own turn.
- It has no planning step: the task goes straight to the Implementer.
