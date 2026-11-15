# intake

## What it is for

Structured intake before implementation. The Lead reasons about the task before handing it on:
what "done" means, what the task needs and what is still unknown. A task that cannot start is
stopped or turned into a question before an Implementer turn is spent on it.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `lead`: the Lead writes a typed brief (objective, acceptance, resources, open questions) as a
    JSON block and ends with exactly one marker.
    - `READY` goes to `build`, after docket checks that every `secret:`, `path:` and `verify`
      resource the brief names is present. A missing one blocks the task (`blockedReason:
      resources`, `AUTH_REQUIRED` in the A2A view) instead of letting the Implementer find out
      mid-turn.
    - `NEEDS-INPUT` goes to `ask`.
    - `REJECT` fails the task at once (`failureKind: rejected`, `REJECTED` in the A2A view).
  - `ask`: turns the brief's `questions` into an operator question, one field per question. The
    answer, or a decline, goes back to `lead`, at most three times.
  - `build`: the Implementer, gated on its verify command.
  - `review`: the Reviewer's verdict is the last gate; `REQUEST-CHANGES` sends the task back to
    `build` once.
- One member, `reviewer`, added if the pod has none.

## How to use it

```bash
docket init --recipe intake    # a new pod for the current repository
docket pod update intake       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

A question from `ask` appears in `docket inbox`; answer it with `docket task answer <ref>`.

To undo (remove the Reviewer only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-reviewer
```

## What it does not do

- The brief is optional: a reply with no brief that ends in `READY` goes to `build` with no
  resource check.
- The resource check confirms that a named resource exists, not that it works.
