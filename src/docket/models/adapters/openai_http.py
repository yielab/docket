"""The chat client: one transport over two wires, OpenAI-compatible chat completions and Anthropic Messages.

The one shipped implementation of ``agent/ports.py``'s ``ChatBackend`` port. With
``openai_wire.py`` and ``anthropic_wire.py`` it is the **only** code in docket that knows what a
chat request or response looks like on the wire; the provider's ``dialect`` picks the wire
(``_DIALECTS``) and everything else here is one copy. Everything above it — the turn loop, the tool
dispatcher, the gates — speaks ``ChatMessage``/``ToolCall``/``ChatResponse``.

**Zero new dependencies, on purpose.** The protocol is an HTTP POST with a JSON
body; stdlib ``urllib`` covers it. Pulling in a vendor SDK to do that would
re-introduce exactly the coupling docket deliberately avoids, and the standing
ban on hand-rolled *per-vendor* clients is not in tension with this: there is
one client here, with one wire per protocol, not one per provider. llama.cpp, vLLM,
LM Studio, OpenAI, Groq, Together and OpenRouter speak the first; Anthropic's own API the second.

**What this module refuses to do:** decide anything. It does not retry (that
policy lives in ``agent/loop_request.py``, keyed on the failure kind), does not
inspect tool calls (that is the gate's job), and does not raise for endpoint
failures — every ordinary failure comes back as ``ChatResponse(ok=False, ...)``
so the caller stays in control of what happens next.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from docket.agent import ports as _ports
from docket.agent.ports import (
    STEP_HEADER,
    TASK_HEADER,
    ChatMessage,
    ChatResponse,
    Endpoint,
    ModelLimits,
    ToolSpec,
)
from docket.kernel import clock as _clock
from docket.models.adapters import anthropic_wire as _anthropic_wire
from docket.models.adapters import openai_wire as _openai_wire
from docket.models.adapters.context_overflow import detect as _detect_context_overflow
from docket.models.adapters.openai_wire import _classify_http_status, _retry_after_seconds
from docket.platform import open_same_origin

if TYPE_CHECKING:
    pass
from docket.models.application.endpoint import resolve_dialect, resolve_endpoint
from docket.models.application.probe import ProbeResult

_PROTOCOL_OVERHEAD_TOKENS = 16


@dataclass(frozen=True)
class _Wire:
    """What a dialect decides: the request path, the request body, the reply decoding, the
    per-part request sizes, and why a request cannot be sent at all (``None`` when it can)."""

    path: str
    build_payload: Callable[..., dict[str, Any]]
    decode_response: Callable[[dict[str, Any]], ChatResponse]
    request_part_bytes: Callable[[dict[str, Any]], dict[str, int]]
    request_problem: Callable[[Endpoint, int | None], str | None]
    #: Names the previous reply in a request body; ``None`` when the wire has no such link.
    link_previous: Callable[[dict[str, Any], str | None], None] | None = None


_DIALECTS: dict[str, _Wire] = {
    "openai-chat": _Wire(
        "/chat/completions",
        _openai_wire.build_payload,
        _openai_wire.decode_response,
        _openai_wire.request_part_bytes,
        lambda endpoint, max_tokens: None,
    ),
    "anthropic-messages": _Wire(
        "/messages",
        _anthropic_wire.build_payload,
        _anthropic_wire.decode_response,
        _anthropic_wire.request_part_bytes,
        _anthropic_wire.request_problem,
        _anthropic_wire.link_previous,
    ),
}


class OpenAIChatClient:
    """``ChatBackend`` over a provider's chat endpoint, in the wire its ``dialect`` names.

    Holds its ``Endpoint`` and the id of the last reply it decoded, which the next request names
    when the wire links requests; ``DocketDriver`` builds one per turn.
    """

    def __init__(
        self,
        endpoint: Endpoint,
        dialect: str = "openai-chat",
        task: tuple[str, str] | None = None,
    ) -> None:
        self.endpoint = endpoint
        self._dialect = dialect
        self._wire = _DIALECTS[dialect]
        self._task = task
        self._previous_id: str | None = None

    def for_task(self, task_id: str, step_id: str) -> OpenAIChatClient:
        """A client over the same endpoint whose chat requests name *task_id* and *step_id* when
        the endpoint's document opted in (``taskHeaders``); with no *task_id* it is unbound."""
        return OpenAIChatClient(
            self.endpoint, self._dialect, (task_id, step_id) if task_id else None
        )

    @property
    def url(self) -> str:
        return f"{self.endpoint.base_url.rstrip('/')}{self._wire.path}"

    @property
    def context_window_tokens(self) -> int | None:
        return self.endpoint.context_window_tokens

    @property
    def max_output_tokens(self) -> int | None:
        return self.endpoint.max_output_tokens

    @property
    def estimate_ratio(self) -> float | None:
        return self.endpoint.estimate_ratio

    def estimate_input_tokens(
        self,
        messages: Sequence[ChatMessage],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> int:
        """Estimate the exact prospective JSON payload plus HTTP framing.

        The payload is built by the same function transport uses. The fixed
        framing allowance covers request-line/header/tokenizer separators; the
        result remains the documented bytes-per-token estimate, never measured
        model usage.
        """
        payload = self._wire.build_payload(self.endpoint, messages, tools, max_tokens, temperature)
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return max(1, _ports.estimate_tokens(encoded)) + _PROTOCOL_OVERHEAD_TOKENS

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.endpoint.auth_type == "bearer" and self.endpoint.api_key:
            headers["Authorization"] = f"Bearer {self.endpoint.api_key}"
        elif self.endpoint.auth_type == "header" and self.endpoint.api_key:
            headers[self.endpoint.auth_header] = self.endpoint.api_key
        headers.update(self.endpoint.headers)
        if self.endpoint.task_headers and self._task is not None:
            task_id, step_id = self._task
            headers[TASK_HEADER] = task_id
            if step_id:
                headers[STEP_HEADER] = step_id
        return headers

    def complete(
        self,
        messages: Sequence[ChatMessage],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        tool_choice: str | None = None,
        timeout: int = 120,
    ) -> ChatResponse:
        """Send one exchange. Never raises for an endpoint or transport failure."""
        start = _clock.monotonic()

        def _elapsed_ms() -> int:
            return int((_clock.monotonic() - start) * 1000)

        if not self.endpoint.base_url:
            return ChatResponse(
                ok=False,
                error="no endpoint configured for this model",
                failure_kind="daemon_error",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        problem = self._wire.request_problem(self.endpoint, max_tokens)
        if problem:
            return ChatResponse(
                ok=False,
                error=problem,
                failure_kind="nonzero_exit",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        payload = self._wire.build_payload(
            self.endpoint, messages, tools, max_tokens, temperature, top_p, tool_choice
        )
        if self._wire.link_previous is not None:
            self._wire.link_previous(payload, self._previous_id)
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8", errors="replace")
        request = urllib.request.Request(
            self.url, data=body, headers=self._headers(), method="POST"
        )
        try:
            with open_same_origin(request, timeout=timeout) as resp:
                raw_body = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as ex:
            # The body of an error response is where the useful message lives
            # (an unknown model, a bad key, a context-length overflow); reading
            # it can itself fail on a truncated response, hence the guard.
            try:
                detail = ex.read().decode("utf-8", errors="replace").strip()
            except OSError:
                detail = ""
            failure_kind = _classify_http_status(ex.code)
            retry_after = (
                _retry_after_seconds(ex.headers) if failure_kind == "daemon_error" else None
            )
            overflow = _detect_context_overflow(ex.code, detail)
            return ChatResponse(
                ok=False,
                error=f"HTTP {ex.code} from {self.url}: {detail[:500] or ex.reason}",
                failure_kind=failure_kind,
                retry_after_s=retry_after,
                context_overflow=overflow is not None,
                overflow_input_tokens=overflow.input_tokens if overflow else None,
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        except TimeoutError:
            return ChatResponse(
                ok=False,
                error=f"timed out after {timeout}s calling {self.url}",
                failure_kind="timeout",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        except urllib.error.URLError as ex:
            # urlopen wraps a socket timeout in URLError on some platforms, so
            # the check above is not sufficient on its own.
            if isinstance(ex.reason, TimeoutError):
                return ChatResponse(
                    ok=False,
                    error=f"timed out after {timeout}s calling {self.url}",
                    failure_kind="timeout",
                    model=self.endpoint.model_id,
                    provider=self.endpoint.provider,
                    latency_ms=_elapsed_ms(),
                )
            return ChatResponse(
                ok=False,
                error=f"cannot reach {self.url}: {ex.reason}",
                failure_kind="daemon_error",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        except OSError as ex:
            return ChatResponse(
                ok=False,
                error=f"cannot reach {self.url}: {ex}",
                failure_kind="daemon_error",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )

        try:
            data = json.loads(raw_body) if raw_body.strip() else {}
        except json.JSONDecodeError as ex:
            return ChatResponse(
                ok=False,
                error=f"endpoint returned non-JSON ({ex}): {raw_body[:200]}",
                failure_kind="invalid_output",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        if not isinstance(data, dict):
            return ChatResponse(
                ok=False,
                error=f"endpoint returned a {type(data).__name__}, expected an object",
                failure_kind="invalid_output",
                model=self.endpoint.model_id,
                provider=self.endpoint.provider,
                latency_ms=_elapsed_ms(),
            )
        decoded = self._wire.decode_response(data)
        self._previous_id = decoded.response_id or self._previous_id
        return replace(
            decoded,
            model=self.endpoint.model_id,
            provider=self.endpoint.provider,
            latency_ms=_elapsed_ms(),
            request_bytes=self._wire.request_part_bytes(payload),
        )


def _extract_model_ids(raw_body: str) -> list[str]:
    """Best-effort ``{"data": [{"id": ...}, ...]}`` extraction. Any other shape yields no ids
    rather than raising -- this is a suggestion surface, never a hard requirement."""
    try:
        data = json.loads(raw_body) if raw_body.strip() else {}
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []
    rows = data.get("data")
    if not isinstance(rows, list):
        return []
    return [row["id"] for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)]


def _positive_int(value: Any) -> int | None:
    """*value* when it is a positive integer, else ``None`` (unknown): absent, null, zero, a
    string, a float and a bool are all unknown."""
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def _first_limit(*candidates: Any) -> int | None:
    for candidate in candidates:
        found = _positive_int(candidate)
        if found is not None:
            return found
    return None


def _row_limits(row: dict[str, Any]) -> ModelLimits:
    """One `/models` row's window and output cap, the wire shape told by field presence;
    `meta.n_ctx` is the loaded context, never `n_ctx_train`."""
    meta = row.get("meta")
    top = row.get("top_provider")
    return ModelLimits(
        context_window=_first_limit(
            row.get("max_input_tokens"),
            row.get("context_window"),
            meta.get("n_ctx") if isinstance(meta, dict) else None,
            row.get("context_length"),
        ),
        max_output=_first_limit(
            row.get("max_tokens"),
            top.get("max_completion_tokens") if isinstance(top, dict) else None,
        ),
    )


def _extract_model_limits(raw_body: str) -> dict[str, ModelLimits]:
    """Each advertised id's published limits, ``{}`` for any body that is not a `data` list."""
    try:
        data = json.loads(raw_body) if raw_body.strip() else {}
    except json.JSONDecodeError:
        return {}
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return {}
    return {
        row["id"]: _row_limits(row)
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }


def probe_models(endpoint: Endpoint, timeout: float = 5.0) -> ProbeResult:
    """GET ``<base-url>/models`` with *endpoint*'s own credential headers. Never raises: an
    ``HTTPError`` yields its status and any ids the body still advertises; a transport
    failure (``URLError``, timeout, other ``OSError``) yields ``status=None`` with the error."""
    url = f"{endpoint.base_url.rstrip('/')}/models"
    request = urllib.request.Request(url, headers=OpenAIChatClient(endpoint)._headers())
    try:
        with open_same_origin(request, timeout=timeout) as resp:
            status = resp.status
            raw_body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as ex:
        try:
            raw_body = ex.read().decode("utf-8", errors="replace")
        except OSError:
            raw_body = ""
        return ProbeResult(status=ex.code, model_ids=_extract_model_ids(raw_body))
    except TimeoutError as ex:
        return ProbeResult(status=None, transport_error=str(ex) or "timed out")
    except urllib.error.URLError as ex:
        return ProbeResult(status=None, transport_error=str(ex.reason))
    except OSError as ex:
        return ProbeResult(status=None, transport_error=str(ex))

    if status != 200:
        return ProbeResult(status=status)
    return ProbeResult(
        status=status,
        model_ids=_extract_model_ids(raw_body),
        limits=_extract_model_limits(raw_body),
    )


def client_for_endpoint(
    endpoint: Endpoint, dialect: str = "openai-chat"
) -> OpenAIChatClient | None:
    """A client for an already-resolved *endpoint*, or ``None`` when *dialect* has no adapter."""
    return OpenAIChatClient(endpoint, dialect) if dialect in _DIALECTS else None


def client_for(model: str) -> OpenAIChatClient | None:
    """Build a client for ``provider/model-id``, or ``None`` if unresolvable or the
    resolved provider's ``dialect`` has no adapter in ``_DIALECTS``."""
    endpoint = resolve_endpoint(model)
    if endpoint is None:
        return None
    return client_for_endpoint(endpoint, resolve_dialect(model))
