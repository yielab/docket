## Summary

<!-- What does this PR do? One sentence. Target `develop`; `main` moves only by a fast-forward for a release. -->

## Changes

<!-- Bullet list of concrete changes. Name any spec amended and any README sentence rewritten. -->

## Test plan

- [ ] The spec was amended first and a new test failed before the change (or: a pure move, checked by `uv run pytest --co -q` and `uv run pytest tests/architecture`)
- [ ] `uv run ruff check . && uv run ruff format --check . && uv run mypy src` clean
- [ ] `uv run pytest -n auto --dist loadfile -q` passes
- [ ] `bash tests/golden/run.sh verify-all` passes (a deliberate CLI change explains each golden diff line)
- [ ] `bash scripts/validate-specs.sh` and `uv run python scripts/gen_cli_docs.py --check` pass (`docs/commands.md` is generated — never hand-edit it)
- [ ] `uv run python scripts/maint/comment_lint.py --check <touched files>` clean
- [ ] A change to what the agent sees or may do names its eval suite, threshold and base commit (`evals/README.md`)
- [ ] Manually tested: `docket <command>` with the affected path

## Checklist

- [ ] Model choices follow the role→model policy (no hardcoded model ids)
- [ ] All docket-owned JSON I/O goes through `platform/store.py` (atomic + filelock + 0600)
- [ ] Any new tool handler is dispatched only through `agent/tools/registry.py`'s single chokepoint (an AST test enforces this — no second execution path)
- [ ] Mutating operations emit an audit entry (`governance/audit.py`)
- [ ] New read commands expose a `--json` flag with a shape documented in `specs/data/cli-json-shapes.spec.md`
- [ ] What this change replaces is deleted, not kept behind a flag or alias
- [ ] Commits are `Type: description`, ASCII, with a detailed body and no AI or `Co-Authored-By` trailer; no home paths, usernames or client names in the diff
