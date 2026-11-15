# research-review

## What it is for

A written deliverable with a review gate: research, analysis and a draft, with a Reviewer who must
approve the draft. It is close to the `respond` blueprint's research, draft and review steps,
without the Actor, for a pod that already exists.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline: `lead` (scopes the question) -> `researcher`
  (gathers sources) -> `analyst` (draws conclusions) -> `writer` (drafts the deliverable) ->
  `reviewer`.
- The Reviewer's verdict is the last gate: `APPROVE` ends the task, `REQUEST-CHANGES` sends it back
  to the Writer once.
- Four members, `researcher`, `analyst`, `writer` and `reviewer`, each added if the pod has none.
  The first three are starter archetypes and `reviewer` is built in (`docket pod roles`), so the
  recipe ships no role file.

## How to use it

```bash
docket init --recipe research-review    # a new pod for the current repository
docket pod update research-review       # onto an existing pod
```

`docket pod update` checks the roster and the pipeline before it writes anything and is safe to
run again; `--dry-run` shows the plan without writing.

To undo (remove a member only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-researcher
docket pod remove <project>-analyst
docket pod remove <project>-writer
docket pod remove <project>-reviewer
```

## What it does not do

- It sends nothing outside the machine; for that, see the `respond` blueprint and the `outward`
  recipe.
- It declares no web access: the Researcher reads the web only where the pod's `fetchDomains` and
  isolation allow it. For a search service, see `web-research`.
