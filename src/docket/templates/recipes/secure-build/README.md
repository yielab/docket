# secure-build

## What it is for

A security review before a change counts as done. A read-only Security Vetter must answer
`APPROVE` on the Implementer's change, and a write of secret-shaped content waits for a person
whatever the vetter decides.

## What it adds

- `roles/security-vetter.yaml` and `roles/security-vetter.md`: a custom role on the strong model
  class that cannot `write`, `edit` or run `bash`, and answers `APPROVE` or `REQUEST-CHANGES`.
- `pipeline.yaml`, bound as the pod's pipeline: `plan` (Lead) -> `build` (Implementer, gated on its
  verify command, 900-second timeout) -> `vet` (Security Vetter). `REQUEST-CHANGES` sends the task
  back to `build` once.
- `skills/security-review/SKILL.md`: a review checklist (injection points, secrets in the diff,
  unsafe deserialization, path traversal, dependency changes, authentication and authorization)
  that the vetter reads on demand with the `skill` tool.
- `policies/require-approval-secret-writes.yaml`: for the Implementer, a `write` or `edit` to a
  `.env*` path, or a call carrying a private-key header, asks a person before it runs.
- One member, `security-vetter`.

## How to use it

```bash
docket init --recipe secure-build    # a new pod for the current repository
docket pod update secure-build       # onto an existing pod
```

`docket pod update` checks the role, the policy, the roster and the pipeline before it writes
anything and is safe to run again; `--dry-run` shows the plan without writing. The role, the skill
and the policy are written into the pod's own configuration, `~/.docket/config/pods/<project>/`.

To undo:

```bash
docket pod unset pipeline
docket pod remove <project>-security-vetter
rm ~/.docket/config/pods/<project>/policies/require-approval-secret-writes.yaml
rm -r ~/.docket/config/pods/<project>/skills/security-review
rm ~/.docket/config/pods/<project>/roles/security-vetter.yaml ~/.docket/config/pods/<project>/roles/security-vetter.md
```

## What it does not do

- The vetter reads the change; it runs no scanner and no tests.
- The policy covers `.env*` paths and private-key headers only; for wider credential checks, add
  the `secrets-guard` recipe.
