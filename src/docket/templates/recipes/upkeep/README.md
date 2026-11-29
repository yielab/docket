# upkeep

## What it is for

Keep a repository in repair on a schedule, one small bounded job at a time. The work delegated is
a class of upkeep (the first is stale documentation) done inside one directory and one kind of
change, on a branch, under the pod's own check. It is for a `build` pod, the default
(`docket init`): a Lead and an Implementer on a codebase.

## What a person does

Nothing, until a branch appears. Each run of a routine is one task. When it finishes, its work is
on the task's own branch, never on your branch and never pushed. Read the diff, and merge the
branch or do not. A task that finds nothing to change ends with no change and a reply that says
so.

## What it adds

- `routines/stale-docs.yaml`: every Monday at 05:00 UTC the service queues one task. Its
  description names the class and its boundary. The task:
  - reads the files under `docs/` and finds sentences that name a command, a flag, a file or a
    setting the code no longer has;
  - searches the code for the name before it calls the sentence stale;
  - changes only that sentence to say what the code does now, or deletes it when nothing replaces
    it, at most five sentences in one run;
  - touches no directory but `docs/`, does not rewrite for style, does not add documentation, and
    leaves alone a sentence it cannot check against the code;
  - lists in its reply each sentence it changed, the file, the name that is gone and where it
    looked.
- `pod.yaml` sets `requireVerify`: a pod with no verify command fails the task, naming the
  missing command, instead of reading "no check" as a pass. Set one first:
  `docket pod set verify "<command>" --member <implementer>`.
- No pipeline, member or record set: the task runs on the pod's own pipeline (`docket pod show`),
  and the pod's own `verify` judges it.

## The check that judges it

The pod's own `verify` command, the one that already judges every change to the repository. This
recipe ships none, because a command names a language or a runner and the recipe names neither.
Choose one that fits a documentation change. Two ideas, either or both joined with `&&`:

- the repository's own checks (its tests, its linter, a script that checks its documents);
- a boundary check that fails when the task touched a file outside the directory it was told to
  keep to, for example `! git status --porcelain | grep -qv ' docs/'`.

What the check cannot tell: whether a sentence it did not touch is still stale, or whether a
sentence it did change is now true. A verify command that passes on any documentation change
checks the boundary and the repository's health, not the words. The words are yours to read on
the branch.

## How to use it

```bash
docket init --recipe upkeep                  # a new build pod on the current directory
docket pod update upkeep                     # onto an existing build pod
docket pod set verify "<your check>" --member <pod>-implementer
docket pod routine list                      # the schedule and the next run
docket start                                 # the routine fires only while the service runs
```

`docket pod update` checks every document before it writes anything and is safe to run again;
`--dry-run` shows the plan without writing. The routine fires only while the service is running
(`docket start`); a slot the service missed is dropped, and a routine does not fire while its
previous task is still running.

Two things about a task that nobody is watching:

- A task asks like any other. A command docket cannot analyse, or a write outside the workspace,
  parks the task in `docket inbox` until a person answers (`docket task answer`); an approval left
  unanswered expires after 24 hours. A routine does not fire again while its task is parked.
- A task starts in a fresh worktree, where docket first runs the pod's install step (`prepare`,
  taken from the repository's lockfile). A documentation task needs no install: if the verify
  command needs none either, `docket pod set prepare none` skips it.

To try it now instead of waiting for Monday, set `schedule` in the pod's copy of the routine to a
slot a few minutes ahead (a five-field cron expression, `tz` for another zone) and let the
service see it before that slot. The first time the service sees a cron routine it fires nothing.

### Another directory, another class

A class of upkeep is one routine document: a schedule, a description that names the class and
one directory, and the change allowed. To keep a different directory (a `guides/` directory, a
package's own docs), edit the routine's description in the pod's `routines/` directory and run
`docket pod update`. To add a class, copy `stale-docs.yaml` under a new name and write its task
the same way: say what to find, how to prove it, how much may change, where it may touch, and that
it does not merge or push. Keep a class to one directory and one kind of change. A task that is
asked to tidy a repository has no boundary and no check that can tell if it kept to it.

## What it never does

- It never merges. The change is on the task's own branch.
- It never pushes. Nothing leaves the machine; the pod's network defaults to none.
- It never changes a file outside the directory the routine names.
- It does not decide what is true: it changes a sentence only after it found, in the code, that a
  name is gone, and says where it looked. A person still reads the diff.

## What a trial showed

The routine fired on a build pod, queued one task on the pod's own pipeline, and the task ran to
its end with its verify command passing and the work left on the task's branch. The measure was
docket's own `docs/` (eleven pages and three subtrees, about 8,000 lines) with two sentences
planted for the trial: a command that does not exist and a pod setting that does not exist.

- A small, cheap model on every role found neither, in two runs. It checked environment variables,
  flags, file names and links by script, and did not read the sentences that name a command or a
  setting.
- The same text with a stronger model on the Implementer only found one of the two, and its
  change was correct: the setting's name and unit were replaced by the real ones, in that
  sentence and nowhere else. It left the nonexistent command in place. One run each is not a
  rate.
- On a tree this size the first attempt of a task can fail on a hop's token budget, and a retry
  of the same task finished it.

For an operator: keep the directory small (a few pages, not a tree), give the Implementer a
stronger model (`docket setup model set implementer <provider>/<model>`), and read an empty branch
as "nothing found", not as "nothing stale".

## What is not in this cut

- Dependency upgrades. They change what the code does, their risk is not bounded by a directory,
  and a repository's own tests are a weak judge of them.
- Dead code. A second class, "unused code in one directory", is a routine like the first, and it
  waits for a measured need.
- Two scheduled weeks on the clock. The routine and the task are exercised on a schedule set a
  few minutes ahead and by tests, not over weeks of Mondays.
