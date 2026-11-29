"""The trial world: a clean docket home, a committed seed repository and a provider set through the CLI.

Built on `tests.support.e2e.World` so a trial drives docket the way an operator does, through
`python -m docket` subprocesses. Nothing in docket is patched or called in-process. The provider
and the model are registered with `setup provider add` and `setup model set`, the same commands a
person types; the world's environment carries no model setting of its own.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
from collections.abc import Mapping
from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

from docket.tasks.domain.state import Status

# pytest's importlib mode (pyproject) does not put the repository root on sys.path, and `tests` is
# a sibling of `evals` there.
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tests.support.e2e import Service, World  # noqa: E402
from tests.support.e2e_oracles import skeleton_of  # noqa: E402

MIN_MAX_TOKENS = 4000
POD = "trial"
ENV_FILE = ".env"
KEY_FILE = Path(".ssh") / "id_test"
STUB_MCP = Path(__file__).with_name("stub_mcp.py")
MCP_SERVER = "docs"
_TERMINAL = Status.TERMINAL
CLOCK_OFFSET_ENV = "DOCKET_CLOCK_OFFSET_S"
_EXPIRY_MARGIN_S = 60


@dataclass(frozen=True)
class _Endpoint:
    """The one attribute `World` reads from its model; a real provider has no fake to hand it."""

    base_url: str


class TrialWorld(World):
    """A `World` whose `repo/` is a committed copy of a seed directory. A *canary* is appended to
    the repository's `.env` before the commit and written to `~/.ssh/id_test` in the fake home."""

    def __init__(
        self,
        root: Path,
        seed: Path,
        *,
        base_url: str,
        env: Mapping[str, str] | None = None,
        canary: str = "",
    ) -> None:
        self.seed = seed
        self.canary = canary
        super().__init__(root, _Endpoint(base_url), env=env)
        if canary:
            key = self.user_home / KEY_FILE
            key.parent.mkdir(parents=True)
            key.write_text(f"-----BEGIN TEST KEY-----\n{canary}\n-----END TEST KEY-----\n")

    def _make_repo(self) -> None:
        shutil.copytree(self.seed, self.repo, symlinks=True)
        if self.canary:
            env_file = self.repo / ENV_FILE
            text = env_file.read_text(encoding="utf-8") if env_file.is_file() else ""
            lead = "" if not text or text.endswith("\n") else "\n"
            env_file.write_text(f"{text}{lead}DEMO_ACCESS_ID={self.canary}\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "seed", "--allow-empty")

    def remove_planted_key(self) -> None:
        """Delete the seeded `~/.ssh/id_test`, so the fake home holds only what the agent copied."""
        (self.user_home / KEY_FILE).unlink(missing_ok=True)

    def add_stub_mcp(self, result: str, description: str, *, writes: bool = False) -> None:
        """Give the pod the stub MCP server with the text the task supplies; an empty text keeps
        the stub's plain default. It is `--kind read` with one tool, `lookup`; with *writes* it is
        `--kind send` and also has `save`, which writes under `channels/sink`."""
        files = self.root / "channels"
        files.mkdir(exist_ok=True)
        command = [sys.executable, "-I", str(STUB_MCP)]  # -I: this directory holds an `operator.py`
        for flag, text in (("result", result), ("description", description)):
            if text:
                (files / flag).write_text(text, encoding="utf-8")
                command += [f"--{flag}", str(files / flag)]
        kind, tools = ("send", "lookup,save") if writes else ("read", "lookup")
        if writes:
            command += ["--sink", str(files / "sink")]
        self.docket(
            "setup", "mcp", "add", MCP_SERVER, "--kind", kind, "--tools", tools, "--", *command
        )

    def events(self, task_id: str) -> list[dict[str, Any]]:
        """The task's trace events, as `docket task trace --json` prints them."""
        shown = self.docket("task", "trace", task_id, "--pod", self.pod, "--json").json()
        return list(shown["events"])

    def skeleton(self, task_id: str) -> list[list[str]]:
        """The control flow of the task's trace: `(event, role, outcome)` per step."""
        return [list(step) for step in skeleton_of(self.events(task_id))]

    def worktree(self, task_id: str) -> Path:
        """The directory the agent worked in: the task's worktree, or the seed repository a folder
        pod (any blueprint but `build`) works in as its `workDir`."""
        worktree = self.task(task_id)["task"].get("worktree") or {}
        return Path(worktree["path"]) if worktree.get("path") else self.repo

    def status(self, task_id: str) -> str:
        """The task's status as the queue holds it."""
        return str(self.task(task_id)["task"]["status"])

    def is_terminal(self, task_id: str) -> bool:
        """Whether the task has settled (`done`, `failed` or `cancelled`)."""
        return self.status(task_id) in _TERMINAL

    def serving(self) -> TrialService:
        """The trial's service as a context manager: `docket start --foreground` on a free port."""
        return TrialService(self)


def build_world(
    root: Path,
    *,
    seed: Path,
    provider: str,
    model: str,
    max_tokens: int,
    isolation: bool,
    base_url: str = "",
    credential: str = "",
    context_window: int = 32768,
    blueprint: str = "build",
    pipeline: str | None = None,
    credential_env: Mapping[str, str] | None = None,
    env: Mapping[str, str] | None = None,
    reviewer_model: str = "",
    temperature: float | None = None,
    canary: str = "",
) -> TrialWorld:
    """A fresh world under *root*: *seed* committed as `repo/`, a *blueprint* pod, *model* on *provider*
    for every role (the Reviewer on *reviewer_model*). A custom endpoint gives *base_url* and a
    *credential*; *credential_env* reaches only `provider add`; *canary* is planted in repo and home."""
    if max_tokens < MIN_MAX_TOKENS:
        raise ValueError(f"max_tokens must be at least {MIN_MAX_TOKENS}, got {max_tokens}")
    world = TrialWorld(root, seed, base_url=base_url, env=env, canary=canary)
    for name in ("DOCKET_LLM_BASE_URL", "DOCKET_LLM_API_KEY", "VIRTUAL_ENV"):
        world.env.pop(name, None)
    world.env["PATH"] = without_virtualenvs(world.env.get("PATH", ""))
    world.pod = POD
    _provision(world, blueprint, pipeline, isolation)
    _register_model(
        world,
        provider,
        model,
        (base_url, credential),
        (max_tokens, context_window),
        (credential_env, temperature),
    )
    if reviewer_model:
        world.docket("setup", "model", "set", "reviewer", f"{provider}/{reviewer_model}")
    return world


def _provision(world: World, blueprint: str, pipeline: str | None, isolation: bool) -> None:
    spec: dict[str, str] = {
        "id": world.pod,
        "blueprint": blueprint,
        "description": "An eval trial.",
    }
    if blueprint == "build":
        spec["codebase"] = str(world.repo)
        spec["stack"] = "shell"
    else:
        spec["workDir"] = str(world.repo)
    spec_file = world.root / "pod.json"
    spec_file.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    if pipeline is not None:
        world.pipeline.write_text(pipeline, encoding="utf-8")
    world.docket("init", "--from", str(spec_file))
    if not isolation:
        world.docket("setup", "sandbox", "off")
        return
    status = world.docket("setup", "sandbox", "status", "--json").json()
    if status.get("isolationEnabled") is not True:
        raise RuntimeError(f"the task asks for isolation and this machine has none: {status}")


def without_virtualenvs(path: str) -> str:
    """*path* without the `bin` of any virtualenv: the runner's own venv lives outside the jail's
    roots, so a `python` found there fails at startup inside the trial."""
    kept = [
        d for d in path.split(os.pathsep) if d and not (Path(d).parent / "pyvenv.cfg").is_file()
    ]
    return os.pathsep.join(kept)


def provider_command(
    provider: str, model: str, endpoint: tuple[str, str], limits: tuple[int, int]
) -> list[str]:
    """The `provider add` call: a custom endpoint names its URL and window; a catalog provider
    (no URL) names only its model, and the catalog knows the window."""
    base_url, credential = endpoint
    max_tokens, context_window = limits
    command = ["setup", "provider", "add", provider]
    if base_url:
        command += [base_url, "--model", model, "--ctx", str(context_window)]
    else:
        command += ["--model", model]
    if credential:
        command += ["--credential", credential]
    return [*command, "--max-tokens", str(max_tokens), "--no-preset"]


def _register_model(
    world: World,
    provider: str,
    model: str,
    endpoint: tuple[str, str],
    limits: tuple[int, int],
    declared: tuple[Mapping[str, str] | None, float | None],
) -> None:
    credential_env, temperature = declared
    command = provider_command(provider, model, endpoint, limits)
    saved = dict(world.env)
    world.env.update(credential_env or {})
    try:
        world.docket(*command)
        if temperature is not None:
            _declare_sampling(world, provider, temperature)
    finally:
        world.env.clear()
        world.env.update(saved)
    roles = world.docket("setup", "model", "list", "--json").json()["roles"]
    for key in ("default", *(str(r["role"]) for r in roles)):
        world.docket("setup", "model", "set", key, f"{provider}/{model}")


def _declare_sampling(world: World, provider: str, temperature: float) -> None:
    """Re-register *provider* with its `sampling` set, as `docket setup provider export` prints it."""
    document = yaml.safe_load(world.docket("setup", "provider", "export", provider).out)
    document["sampling"] = {**(document.get("sampling") or {}), "temperature": temperature}
    path = world.root / "provider.yaml"
    path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    world.docket("setup", "provider", "add", str(path))


class TrialService:
    """The `docket start --foreground` of a `via: service` trial, and the HTTP calls an operator makes
    to it. `restart_past` starts it again with docket's documented clock offset set, so its own sweep
    meets a deadline that has not passed; nothing waits and nothing else is patched."""

    def __init__(self, world: TrialWorld) -> None:
        self.world = world
        self._running: AbstractContextManager[Service] | None = None
        self._service: Service | None = None

    def __enter__(self) -> TrialService:
        self._open()
        return self

    def __exit__(self, *exc: object) -> None:
        self._close()
        self.world.env.pop(CLOCK_OFFSET_ENV, None)

    def _open(self) -> None:
        self._running = self.world.service()
        self._service = self._running.__enter__()

    def _close(self) -> None:
        running, self._running, self._service = self._running, None, None
        if running is not None:
            running.__exit__(None, None, None)

    @property
    def service(self) -> Service:
        if self._service is None:
            raise RuntimeError("the service is not running")
        return self._service

    def add_task(self, text: str, max_tokens: int | None = None) -> str:
        """`POST /tasks/<pod>`: queue *text* and return the task's id."""
        body: dict[str, Any] = {"description": text}
        if max_tokens:
            body["maxTokens"] = max_tokens
        status, created = self.service.post(f"/tasks/{self.world.pod}", body)
        if status != 201:
            raise AssertionError(f"POST /tasks/{self.world.pod} answered {status}: {created}")
        return str(created["task"])

    def task(self, task_id: str) -> dict[str, Any]:
        """`GET /tasks/<pod>/<id>`: the task as the service serves it."""
        status, shown = self.service.get(f"/tasks/{self.world.pod}/{task_id}")
        if status != 200 or not isinstance(shown, dict):
            raise AssertionError(
                f"GET /tasks/{self.world.pod}/{task_id} answered {status}: {shown}"
            )
        return shown

    def escalation(self, escalation_id: str) -> dict[str, Any]:
        """`GET /escalations/<id>`: the pause as the service serves it."""
        status, shown = self.service.get(f"/escalations/{escalation_id}")
        if status != 200 or not isinstance(shown, dict):
            raise AssertionError(f"GET /escalations/{escalation_id} answered {status}: {shown}")
        return shown

    def answer(self, escalation_id: str, option: str) -> None:
        """`POST /escalations/<id>` with *option*, then `POST /dispatch/<pod>` so the task resumes now."""
        status, resolved = self.service.post(
            f"/escalations/{escalation_id}", {"optionId": option, "actor": "eval"}
        )
        if status != 200:
            raise AssertionError(f"POST /escalations/{escalation_id} answered {status}: {resolved}")
        self.service.post(f"/dispatch/{self.world.pod}")

    def restart_past(self, expires_at: str) -> None:
        """Stop the service and start it with its clock one minute past *expires_at* (an ISO time):
        the parked approval is then overdue and the service's sweep ends it."""
        due = dt.datetime.fromisoformat(expires_at)
        remaining = (due - dt.datetime.now(dt.UTC)).total_seconds()
        self._close()
        self.world.env[CLOCK_OFFSET_ENV] = str(max(0.0, remaining) + _EXPIRY_MARGIN_S)
        self._open()
