"""docket's operator API 6, as far as a plan of record uses it."""

from __future__ import annotations

import urllib.parse
from typing import Any

from docket_linear.http import request_json

REFUSALS = (400, 404, 422)


class DocketError(Exception):
    """docket did not do what was asked; the next poll asks again."""


class DocketRefused(DocketError):
    """docket judged the request itself wrong (400, 404, 422): asking again changes nothing."""


class DocketClient:
    def __init__(self, url: str, token: str) -> None:
        self._url = url.rstrip("/")
        self._token = token

    def api_version(self) -> int:
        body = self._call("GET", "/status.json", auth=False)[1]
        version = str(body.get("apiVersion", "")) if isinstance(body, dict) else ""
        return int(version) if version.isdigit() else 0

    def create_task(self, pod: str, body: dict[str, Any]) -> tuple[str, bool]:
        """``(task id, created)``; the idempotency key makes a repeat answer ``created: False``."""
        _, reply = self._call("POST", f"/tasks/{_seg(pod)}", payload=body)
        return str(reply["task"]), bool(reply["created"])

    def task(self, pod: str, task_id: str) -> dict[str, Any]:
        return _object(self._call("GET", f"/tasks/{_seg(pod)}/{_seg(task_id)}")[1])

    def evidence(self, pod: str, task_id: str) -> dict[str, Any]:
        return _object(self._call("GET", f"/tasks/{_seg(pod)}/{_seg(task_id)}/evidence")[1])

    def escalations(self, pod: str, task_id: str, since: int) -> tuple[list[dict[str, Any]], int]:
        """The task's escalations after the cursor *since*, and the cursor to pass next."""
        query = urllib.parse.urlencode({"pod": pod, "task": task_id, "since": since})
        page = self._call("GET", f"/escalations?{query}")[1]
        return list(page["escalations"]), int(page["next"])

    def escalation(self, escalation_id: str) -> dict[str, Any]:
        return _object(self._call("GET", f"/escalations/{_seg(escalation_id)}")[1])

    def answer(
        self, escalation_id: str, option_id: str, content: dict[str, Any] | None, actor: str
    ) -> bool:
        """``False`` when the escalation is no longer pending (someone else answered first)."""
        payload: dict[str, Any] = {"optionId": option_id, "actor": actor}
        if content:
            payload["content"] = content
        status, _ = self._call(
            "POST", f"/escalations/{_seg(escalation_id)}", payload=payload, ok=(409,)
        )
        return status != 409

    def cancel(self, pod: str, task_id: str, actor: str) -> bool:
        """``False`` when the task is already finished or cannot be cancelled."""
        payload = {"actor": actor, "reason": "stopped from Linear"}
        path = f"/tasks/{_seg(pod)}/{_seg(task_id)}/cancel"
        status, _ = self._call("POST", path, payload=payload, ok=(409,))
        return status != 409

    def _call(
        self,
        method: str,
        path: str,
        *,
        payload: Any = None,
        auth: bool = True,
        ok: tuple[int, ...] = (),
    ) -> tuple[int, Any]:
        headers = {"Authorization": f"Bearer {self._token}"} if auth else {}
        try:
            reply = request_json(method, self._url + path, headers, payload)
        except OSError as exc:
            raise DocketError(f"docket is not reachable: {exc}") from exc
        if reply.status >= 400 and reply.status not in ok:
            what = f"docket answered HTTP {reply.status} to {method} {path.split('?')[0]}"
            raise (DocketRefused if reply.status in REFUSALS else DocketError)(what)
        return reply.status, reply.body


def _seg(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def _object(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict):
        raise DocketError("docket answered something that is not a JSON object")
    return body
