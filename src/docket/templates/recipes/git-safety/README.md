# git-safety

## What it is for

Stop an agent from losing work with one git command. `git` is on the command classifier's
allowlist, so the classifier treats `git status` and `git push --force` alike. An agent under
pressure, or one following an instruction smuggled into its context, can force-push over someone's
commits, discard uncommitted work with `git reset --hard` or `git clean -f`, or destroy a branch
with `git branch -D`. This policy pack closes that gap with predicates over the `bash` call itself,
whichever role or step makes it.

## What it adds

Two guardrail policies, for every role, and nothing else: no member, role or pipeline.

- `policies/git-safety-block-destructive.yaml` blocks force-push, `reset --hard`, a forced `clean`,
  `branch -D`, `checkout -- .` and `config --global`.
- `policies/git-safety-ask-protected-branch-push.yaml` asks a person before a `git push` that names
  `main`, `master`, `production` or `prod`, or that runs while the worktree is on one of those
  branches (the `branch` predicate reads the worktree's current branch, so a bare `git push` from
  `main` asks too).

## How to use it

```bash
docket init --recipe git-safety    # a new pod for the current repository
docket pod update git-safety       # onto an existing pod
```

`docket pod update` checks both policy files before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing.

See it fire:

```bash
docket pod check "git push --force origin main" --role implementer    # blocks
docket pod check "git push origin main" --role implementer            # asks
```

Each result names the policy that decided.

To undo:

```bash
rm ~/.docket/config/pods/<project>/policies/git-safety-block-destructive.yaml
rm ~/.docket/config/pods/<project>/policies/git-safety-ask-protected-branch-push.yaml
```

## What it does not do

- It matches the text of `bash` commands. A script or interpreter that runs git for the agent
  (`python3 -c ...`, a `make` target) is not seen.
- It covers the tool calls docket dispatches for agents. A pipeline's own `run:` command step is
  judged by the command classifier, not by these policies.
