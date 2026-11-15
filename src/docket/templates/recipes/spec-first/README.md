# spec-first

## What it is for

Specification-first development: the specification is written and approved before any
implementation exists, so a design mistake is caught on paper rather than in a diff.

## What it adds

- `pipeline.yaml`, bound as the pod's pipeline:
  - `spec`: the Writer drafts the specification in a file, and no implementation code.
  - `approve-spec`: the Reviewer's verdict. `REQUEST-CHANGES` sends the task back to `spec` once;
    `build` does not run until this step answers `APPROVE`.
  - `build`: the Implementer, gated on its verify command.
  - `review`: the Reviewer again, on the diff. `REQUEST-CHANGES` sends the task back to `build`
    once. An approved spec does not excuse a bad diff.
- `skills/writing-a-spec/SKILL.md`: the shape of a spec a Reviewer can approve and an Implementer
  can build from. It is listed in the agents' prompt and read on demand with the `skill` tool.
- Two members, `writer` and `reviewer`, each added if the pod has none.

## How to use it

```bash
docket init --recipe spec-first    # a new pod for the current repository
docket pod update spec-first       # onto an existing pod
```

`docket pod update` checks the roster, the skill and the pipeline before it writes anything and is
safe to run again; `--dry-run` shows the plan without writing.

To undo (remove a member only if this recipe added it):

```bash
docket pod unset pipeline
docket pod remove <project>-writer
docket pod remove <project>-reviewer
rm -r ~/.docket/config/pods/<project>/skills/writing-a-spec
```

## What it does not do

- It does not check that the code matches the spec; the Reviewer judges that on `review`.
- It does not fix where the spec file lives; the Writer chooses a new or existing file.
