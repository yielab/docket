# git-safety

## What it is for

Three git decisions that no other source of docket makes. `git` is on the command classifier's
allowlist, so `git status` and `git branch -D` read alike to it, and the default policy
`block-destructive` asks for a force-push, `git reset --hard` and a forced `git clean` but for
nothing else. This pack adds a person's approval before a push that reaches a protected branch,
and two blocks.

## What it decides

Three policies, for every role, written as structured `command:` predicates (a program, its
subcommand and its arguments, read after quoting is undone and wrappers such as `env` are peeled),
and nothing else: no member, role or pipeline.

- `policies/git-safety-ask-protected-branch-push.yaml` asks a person before a `git push` that names
  `main`, `master`, `production` or `prod`, as a branch (`git push origin main`) or as the target of
  a refspec (`git push origin feature:main`), or that runs while the worktree is on one of those
  branches (the `branch` predicate reads the worktree's own current branch, so a bare `git push`
  from `main` asks too). An option before the subcommand does not hide it (`git -C sub push
  origin main`).
- `policies/git-safety-block-branch-delete.yaml` blocks `git branch -D`, alone or in a cluster of
  short options (`-vD`).
- `policies/git-safety-block-global-config.yaml` blocks `git config --global`.

## What it does not decide

- **A force-push, `git reset --hard` and a forced `git clean`** are decided by the default policy
  `block-destructive`, which asks; this pack repeats none of them. Remove that policy and nothing
  here replaces it.
- **Other spellings of a forced branch delete.** The policy sees `-D`. It does not see
  `git branch -d -f x`, `git branch --delete --force x` or `git branch -fd x`; a plain
  `git branch -d x` is allowed on purpose, because git refuses an unmerged branch by itself.
- **Other ways to name a protected branch.** A push to `HEAD:refs/heads/main` is not
  seen by name; only a push made from a protected branch asks then.
- **Other config scopes**: `git config --system` and `git config --local` are not blocked.
- **Git run by something else.** A script or interpreter that runs git for the agent
  (`python3 -c ...`, a `make` target) is not seen, and neither is a command the lexer cannot read
  (the command classifier asks for that).
- It covers the tool calls docket dispatches for agents. A pipeline's own `run:` command step is
  judged by the command classifier, not by these policies.

## How to use it

```bash
docket init --recipe git-safety    # a new pod for the current repository
docket pod update git-safety       # onto an existing pod
```

`docket pod update` checks the three policy files before it writes anything and is safe to run
again; `--dry-run` shows the plan without writing.

See it fire:

```bash
docket pod check "git push origin main" --role implementer              # asks
docket pod check "git branch -D old" --role implementer                 # blocks
docket pod check "git config --global user.name x" --role implementer   # blocks
```

Each result names the policy that decided.

To undo:

```bash
rm ~/.docket/config/pods/<project>/policies/git-safety-*.yaml
```
