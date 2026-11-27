"""One poll: read Linear, hand issues to docket, write what changed back.

The order of writes that makes a repeat harmless: the effect first (the task with its idempotency
key, the comment, the answer), then the state file. A crash between the two leaves the effect done
and unrecorded; the next poll finds it done by the key, by the ``docket-ref`` marker among the
comments the client itself wrote, or by docket's own refusal of a second answer.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from functools import partial
from typing import Any

from docket_linear import render
from docket_linear.commands import Answer, Start, Stop, command_of
from docket_linear.config import Config
from docket_linear.docket_api import DocketClient, DocketError, DocketRefused
from docket_linear.domain import Comment, Issue
from docket_linear.linear import LinearClient, LinearError, RateLimited
from docket_linear.state import IssueState, State

log = logging.getLogger("docket_linear")
TERMINAL = ("done", "failed", "cancelled")


class Poller:
    def __init__(
        self, config: Config, linear: LinearClient, docket: DocketClient, state: State
    ) -> None:
        self._config = config
        self._linear = linear
        self._docket = docket
        self._state = state

    def poll_once(self) -> list[str]:
        """Run one poll: errors of single issues are returned, an error reading Linear is raised
        before anything is written."""
        viewer = self._linear.viewer_id()
        found = self._linear.candidate_ids(sorted(self._config.teams), self._config.trigger_label)
        issues = self._state.issues
        wanted = [i for i, s in issues.items() if not s.final]
        wanted += [i for i in found if i not in issues]
        errors: list[str] = []
        for issue in self._linear.issues(wanted):
            try:
                self._issue(issue, viewer)
            except RateLimited:
                raise
            except (LinearError, DocketError, KeyError, TypeError, ValueError) as exc:
                errors.append(f"{issue.identifier}: {exc}")
        for line in errors:
            log.warning("%s", line)
        return errors

    def _issue(self, issue: Issue, viewer: str) -> None:
        followed = self._state.issues.get(issue.id) or self._hand_over(issue)
        if followed is None:
            return
        mine = {
            key: c
            for c in issue.comments
            if c.user_id == viewer and (key := render.marker_key(c.body))
        }
        self._commands(issue, followed, mine)
        self._announce(issue, followed, mine)

    def _hand_over(self, issue: Issue) -> IssueState | None:
        pod = self._config.teams.get(issue.team_key)
        start = next(
            (
                c
                for c in issue.comments
                if isinstance(command_of(c, self._config.listed_users), Start)
            ),
            None,
        )
        if pod is None or start is None:
            return None
        task_id, _ = self._docket.create_task(pod, render.task_body(issue))
        followed = IssueState(issue.identifier, pod, task_id, handled={start.id})
        self._state.issues[issue.id] = followed
        self._state.save()
        return followed

    def _commands(self, issue: Issue, followed: IssueState, mine: dict[str, Comment]) -> None:
        for comment in issue.comments:
            command = command_of(comment, self._config.listed_users)
            if command is None or comment.id in followed.handled:
                continue
            actor = f"linear:{comment.user_id}"
            try:
                if isinstance(command, Stop):
                    self._docket.cancel(followed.pod, followed.task, actor)
                elif isinstance(command, Answer):
                    self._answer(followed, comment, command, mine, actor)
            except DocketRefused as exc:
                log.warning("%s: %s", issue.identifier, exc)
            followed.handled.add(comment.id)
            self._state.save()

    def _answer(
        self,
        followed: IssueState,
        comment: Comment,
        command: Answer,
        mine: dict[str, Comment],
        actor: str,
    ) -> None:
        prefix = f"{followed.task}/esc/"
        asked = sorted(
            (c.created_at, key[len(prefix) :])
            for key, c in mine.items()
            if key.startswith(prefix) and c.created_at < comment.created_at
        )
        if not asked:
            return
        view = self._docket.escalation(asked[-1][1])
        options = view.get("options") or []
        if view.get("state") != "pending" or view.get("outward") is True:
            return
        if not 1 <= command.number <= len(options):
            return
        content = render.answer_content(view, command.note)
        self._docket.answer(view["id"], options[command.number - 1]["id"], content, actor)

    def _announce(self, issue: Issue, followed: IssueState, mine: dict[str, Comment]) -> None:
        task = self._docket.task(followed.pod, followed.task)
        privacy = self._config.privacy

        def once(key: str, text: Callable[[], str]) -> None:
            if key in followed.announced:
                return
            if f"{followed.task}/{key}" not in mine:
                self._linear.post_comment(issue.id, text())
            followed.announced.add(key)
            self._state.save()

        once("started", lambda: render.started_comment(followed.task, followed.pod))
        views, cursor = self._docket.escalations(followed.pod, followed.task, followed.esc_seq)
        for view in views:
            if view.get("kind") != "wait" and view.get("state") == "pending":
                once(
                    f"esc/{view['id']}",
                    partial(render.escalation_comment, view, followed.task, privacy),
                )
            followed.esc_seq = max(followed.esc_seq, int(view["seq"]))
            self._state.save()
        if cursor > followed.esc_seq:
            followed.esc_seq = cursor
            self._state.save()
        if task["status"] == "blocked":
            once("blocked", lambda: render.blocked_comment(task))
        if task["status"] in TERMINAL:
            once("final", lambda: self._final(followed, task))
            followed.final = True
            self._state.save()

    def _final(self, followed: IssueState, task: dict[str, Any]) -> str:
        evidence = None
        if self._config.privacy == "actions":
            evidence = self._docket.evidence(followed.pod, followed.task)
        return render.final_comment(task, evidence, self._config.privacy)
