#!/usr/bin/env python3
"""gen_cli_docs.py -- render docs/commands.md from the live Typer registry.

The registry is the source of truth: groups, commands, arguments, options
and each command's help text come from introspecting the same app object
`scripts/metrics.py::count_commands` counts, so no command's syntax is
typed a second time and `--check` fails when the committed file drifts.
Grouping, the global-options block and the reference tables belong to no
single command, so this script owns them directly.
Usage:
  ./scripts/gen_cli_docs.py            # regenerate docs/commands.md
  ./scripts/gen_cli_docs.py --check    # exit 1 if the file on disk is stale
"""

from __future__ import annotations

import ast
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
COMMANDS_MD = ROOT / "docs" / "commands.md"

sys.path.insert(0, str(SRC))

# --- registry introspection -----------------------------------------------------


def _load_click_group():
    import typer.main

    from docket.interfaces.cli.app import app

    return typer.main.get_command(app)


# --- grouping (structural, script-owned) -----------------------------------------

# (heading, [command names in display order]) — every visible command must
# appear in exactly one group.
GROUPS: list[tuple[str, list[str]]] = [
    ("Daily", ["init", "status", "inbox", "task", "run"]),
    ("The pod", ["pod", "log"]),
    ("Machine", ["setup", "start", "stop"]),
]

_TOC_SLUG_OVERRIDES: dict[str, str] = {}


def _slug(heading: str) -> str:
    """Slugify a heading the way Python-Markdown's `toc` extension does, so the
    anchors this script writes match the ones mkdocs renders."""
    if heading in _TOC_SLUG_OVERRIDES:
        return _TOC_SLUG_OVERRIDES[heading]
    stripped = re.sub(r"[^\w\s-]", "", heading.lower())
    return re.sub(r"\s+", "-", stripped.strip())


# --- rendering --------------------------------------------------------------------


def _usage_line(name: str, cmd) -> str:
    # Typer vendors its own click, so the parameter classes are not click's: test the kind by name.
    parts = [f"docket {name}"]
    for param in cmd.params:
        if param.param_type_name == "argument" and not getattr(param, "hidden", False):
            token = param.name.replace("_", "-") if param.name else ""
            parts.append(f"[{token}]" if not param.required else f"<{token}>")
    return " ".join(parts)


def _param_lines(cmd) -> list[str]:
    lines: list[str] = []
    for param in cmd.params:
        if param.name == "help":
            continue
        if param.param_type_name == "argument" and not getattr(param, "hidden", False):
            token = f"<{param.name}>" if param.required else f"[{param.name}]"
            arg_help = getattr(param, "help", None)
            lines.append(f"- `{token}`" + (f" — {arg_help}" if arg_help else ""))
        elif param.param_type_name == "option":
            flags = "`, `".join(param.opts)
            help_text = f" — {param.help}" if param.help else ""
            default = (
                ""
                if param.is_flag or param.default in (None, False, "", [], ())
                else (f" (default: `{param.default}`)")
            )
            lines.append(f"- `{flags}`{help_text}{default}")
    return lines


def _render_help_body(help_text: str) -> str:
    """Dedent a docstring for markdown embedding, preserving blank lines and
    escaping square brackets: optional-flag notation in plain prose reads as an
    empty reference link, which mkdocs-autorefs fails under `--strict`."""
    text = textwrap.dedent(help_text).strip()
    return text.replace("[", "\\[").replace("]", "\\]")


def _render_command(name: str, cmd) -> str:
    out = [f"### {name}\n"]
    out.append(f"**Usage:** `{_usage_line(name, cmd)}`\n")
    params = _param_lines(cmd)
    if params:
        out.append("**Arguments & options:**\n")
        out.extend(p + "\n" for p in params)
        out.append("\n")
    help_text = cmd.help or cmd.get_short_help_str(limit=10_000) or ""
    out.append(_render_help_body(help_text) + "\n")
    for sub_name, sub in getattr(cmd, "commands", {}).items():
        out.append(_render_command(f"{name} {sub_name}", sub))
    return "\n".join(out)


_GLOBAL_OPTIONS = """\
### --help / -h

Show Typer's auto-generated help for `docket` or any subcommand.

**Syntax:**
```bash
docket --help
docket -h
docket <command> --help
```

### --version / -V

Show the installed docket version; from a git checkout, also the commit (`git <sha>`) and `dirty` when the tree has uncommitted changes.

**Syntax:**
```bash
docket --version
docket -V
```
"""

# NOTE ON THIS TABLE: like the old _ENV_VARS blob, this is still hand-typed prose, not
# checked against the code -- fixing that would mean adding a canonical exit-code
# registry somewhere in interfaces/cli/, which no code currently defines and which is out of this
# script's owned paths. What IS in scope, and done below: the codes are the ones a
# `typer.Exit(N)`/`return N` grep across `src/docket/interfaces/cli/` actually finds today (0, 1,
# 2 only) -- a prior version of this table claimed 2 meant "Missing dependency" and
# listed 3/4/5, none of which any command emits (`docket init`'s own missing-dependency
# check returns 1, and Click's automatic usage-error path is what actually owns 2).
_EXIT_CODES = """\
| Code | Meaning |
|------|---------|
| 0 | Success (includes `task answer` re-resolving an escalation to the outcome it already has) |
| 1 | Error (generic; also used by `task answer` on an unknown escalation, one that is no longer pending, or one being flipped to the opposite outcome, and `docket init`'s missing-dependency check) |
| 2 | Usage/refusal error: Typer's own automatic response to a missing or invalid argument, or an unrecognized flag or command (an unknown command word names the live commands it could mean) |

No command emits any other exit code today.
"""

# --- environment-variable introspection ------------------------------------------
#
# A hand-typed markdown blob here would make `--check` prove only that the checked-in
# file matches whatever text a human last typed, never that the text matches what the
# code actually reads. So the *set* of variable names below is scanned out of the
# source tree; only the prose (`_ENV_VAR_ROWS`) is hand-authored, and `render()` raises
# the moment the scanned set and the documented set disagree in either direction -- a
# new `os.environ.get(...)` call with no matching row fails generation instead of
# silently going undocumented.
#
# What is deliberately NOT here: `DOCKET_APPROVAL_MODE` and `DOCKET_PIPELINE_WORKTREE`
# (agent/ports.py) look like environment variables and are named like one, but
# both are documented at their definition as an "internal env-coordinate route" -- a
# plain dict passed caller-to-driver through `run_turn`'s `env` argument, never read from
# the real process environment. Neither name is ever passed to `os.environ.get`/`getenv`,
# so the scan below correctly never finds them; adding either to this table would tell an
# operator that `export`-ing it changes behavior, which it does not.

_BIN_DOCKET = ROOT / "bin" / "docket"

# Real, but not something an operator tunes for docket's own behavior: PATH is the
# ordinary OS search path, read only to build a minimal subprocess environment
# (agent/tools/builtins/toolbox.py, platform/process.py); DISPLAY and WAYLAND_DISPLAY are the
# desktop session's own markers, probed once to decide whether `docket init` may offer the
# `desktop` channel (platform/process.py::desktop_notifications_available). Excluded by
# name, not silently dropped, so the exclusion itself is visible to anyone reading this file.
_ENV_SCAN_EXCLUDE = {"PATH", "DISPLAY", "WAYLAND_DISPLAY"}


def _os_environ_call_name(node: ast.Call) -> str | None:
    """Return the literal name in `os.environ.get(...)`/`os.getenv(...)`/
    `os.environ.pop(...)`/`os.environ.setdefault(...)`, or None if this call
    doesn't match one of those shapes or its first argument isn't a literal."""
    func = node.func
    is_environ_method = (
        isinstance(func, ast.Attribute)
        and func.attr in ("get", "pop", "setdefault")
        and isinstance(func.value, ast.Attribute)
        and func.value.attr == "environ"
        and isinstance(func.value.value, ast.Name)
        and func.value.value.id == "os"
    )
    is_getenv = (
        isinstance(func, ast.Attribute)
        and func.attr == "getenv"
        and isinstance(func.value, ast.Name)
        and func.value.id == "os"
    )
    if not (is_environ_method or is_getenv) or not node.args:
        return None
    arg = node.args[0]
    return arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None


def _os_environ_subscript_name(node: ast.Subscript) -> str | None:
    """Return the literal name in `os.environ["NAME"]` (read or assigned --
    `os.environ["NAME"] = "1"`)."""
    val = node.value
    if not (
        isinstance(val, ast.Attribute)
        and val.attr == "environ"
        and isinstance(val.value, ast.Name)
        and val.value.id == "os"
    ):
        return None
    sl = node.slice
    return sl.value if isinstance(sl, ast.Constant) and isinstance(sl.value, str) else None


def _home_env_names() -> set[str]:
    """The variable names `Home.from_environ` reads. They are string arguments to its parsing
    helpers rather than `os.environ` calls, so the scan below would never see them."""
    tree = ast.parse((SRC / "docket" / "kernel" / "home.py").read_text(encoding="utf-8"))
    reader = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "from_environ"
    )
    return {
        node.value
        for node in ast.walk(reader)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and re.fullmatch(r"[A-Z][A-Z0-9_]*[A-Z0-9]", node.value)
    }


def _scan_python_env_names() -> set[str]:
    names: set[str] = set()
    for path in sorted((SRC / "docket").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                found = _os_environ_call_name(node)
                if found:
                    names.add(found)
            elif isinstance(node, ast.Subscript):
                found = _os_environ_subscript_name(node)
                if found:
                    names.add(found)
    return names - _ENV_SCAN_EXCLUDE


def _scan_bin_docket_env_names() -> set[str]:
    """bin/docket is bash, not Python -- a regex pass over `${VAR:-...}`/`${VAR}`
    reads keeps the launcher's own overrides in the checked set too."""
    text = _BIN_DOCKET.read_text(encoding="utf-8")
    return set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)(?::?-|\})", text))


def _dispatch_retry_role_names() -> set[str]:
    """`DISPATCH_RETRIES_{role.upper()}` in `Home.from_environ` is built from the roles
    `Home.dispatch_retries_per_role` keys on -- read that set back instead of re-typing the role
    names here, so a new role shows up automatically."""
    from docket.kernel.home import Home

    return {f"DISPATCH_RETRIES_{role.upper()}" for role in Home(Path()).dispatch_retries_per_role}


def _provider_credential_names() -> set[str]:
    """Provider API-key env var names, read from the provider catalog (models/catalog.py)
    instead of re-typing them."""
    from docket.models.catalog import load_catalog

    names: set[str] = set()
    for spec in load_catalog().entries.values():
        names.update(spec.auth.credentials)
    return names


def _true_env_var_names() -> set[str]:
    """The complete set of environment-variable names the running code actually
    reads -- what `_ENV_VAR_ROWS` below is checked against."""
    return (
        _scan_python_env_names()
        | _home_env_names()
        | _scan_bin_docket_env_names()
        | _dispatch_retry_role_names()
        | _provider_credential_names()
    )


# _ENV_VAR_ROWS: (names-this-row-documents, description, default). A tuple of more than
# one name is a row that covers a whole family (the four per-role dispatch-retry
# overrides; the provider API-key names) rather than one row per name, but every name
# the scan finds MUST appear in exactly one row's tuple or render() raises.
_ENV_VAR_ROWS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("DOCKET_HOME",),
        "Root of everything docket owns — the only state root; no external daemon directory exists",
        "`~/.docket`",
    ),
    (
        ("TRACES_DIR",),
        "Root of per-session trace JSONL files (`docket task trace`)",
        "`$DOCKET_HOME/state/traces`",
    ),
    (
        ("POLICIES_DIR",),
        "Root of installed/edited policy JSON (`docket pod policies`, `docket setup sandbox`)",
        "`$DOCKET_HOME/config/policies`",
    ),
    (
        ("PLUGINS_DIR",),
        "Root of operator-applied predicate plugins (`docket pod policies --plugins`, a policy's `when.plugin`)",
        "`$DOCKET_HOME/config/plugins`",
    ),
    (
        ("SKILLS_DIR",),
        "The operator's own Agent Skills, the outermost of the three scopes `agent.skills.discover_skills` reads",
        "`$DOCKET_HOME/config/skills`",
    ),
    (
        ("APPROVALS_DIR",),
        "Where the approval records behind `docket task answer` live",
        "`$DOCKET_HOME/state/approvals`",
    ),
    (
        ("CORRECTIONS_DIR",),
        "Per-pod append-only ledger of operator decisions and rejections (`docket task show`)",
        "`$DOCKET_HOME/state/corrections`",
    ),
    (
        ("RUNS_FILE",),
        "The persisted dispatch-run registry — one record per `dispatch_pod` invocation",
        "`$DOCKET_HOME/state/docket-runs.json`",
    ),
    (
        ("SESSIONS_DIR",),
        "Root of durable per-session turn history (`agent/session.py`)",
        "`$DOCKET_HOME/state/sessions`",
    ),
    (
        ("MCP_SERVERS_FILE",),
        "Registry of configured external MCP tool servers (`docket setup mcp`)",
        "`$DOCKET_HOME/config/docket-mcp-servers.json`",
    ),
    (
        ("PROVIDERS_FILE",),
        "Global provider catalog scope (`docket setup provider add`, `models/catalog.py`)",
        "`$DOCKET_HOME/config/docket-providers.json`",
    ),
    (
        ("EXPORTERS_FILE",),
        "Global exporter catalog scope (`observability/exporter.py`)",
        "`$DOCKET_HOME/config/docket-exporters.json`",
    ),
    (
        ("EXPORTERS_HEALTH_FILE",),
        "Per-exporter delivery counters and last-error state (`observability/exporter.py::read_health`)",
        "`$DOCKET_HOME/state/exporters-health.json`",
    ),
    (
        ("CHANNELS_FILE",),
        "Global channel catalog scope (`operator/channel.py`)",
        "`$DOCKET_HOME/config/docket-channels.json`",
    ),
    (
        ("NOTIFY_STATE_FILE",),
        "`operator/notify.py::flush`'s dedupe snapshot, so two flushes over the same state "
        "deliver each event once",
        "`$DOCKET_HOME/state/notify-state.json`",
    ),
    (
        ("CHANNELS_HEALTH_FILE",),
        "Per-channel delivery counters and last-error state (`operator/notify.py::flush`)",
        "`$DOCKET_HOME/state/channels-health.json`",
    ),
    (
        ("FLEET_FILE",),
        "Agent registration, channel bindings, gate/isolation flags, org default model",
        "`$DOCKET_HOME/state/fleet.json`",
    ),
    (
        ("AUDIT_LOG_MAX_BYTES",),
        "Audit-log rotation threshold (`docket log`)",
        "`5242880` (5 MiB)",
    ),
    (("SESSION_TIMEOUT",), "Age past which an expired approval is denied (fail-closed)", "`3600`"),
    (
        ("APPROVAL_TIMEOUT",),
        "The async approval-gate window (`hops/gates/pre_hop.py`'s `_gate_pre_hop_approval`) — a task waits `waiting_approval`; no process or turn is blocked on it",
        "`900`",
    ),
    (
        ("TOOL_APPROVAL_TIMEOUT",),
        "The in-turn approval wait (`governance/approval.py`'s `wait_for_approval`) — blocks a live tool call, so it is far shorter than `APPROVAL_TIMEOUT`",
        "`120`",
    ),
    (
        ("TOOL_APPROVAL_POLL_INTERVAL_S",),
        "How often the in-turn approval wait re-checks the record while blocked",
        "`2`",
    ),
    (
        ("CLAIM_STALE_TIMEOUT",),
        "A pod task claimed longer than this without finishing is presumed crashed and failed by the dispatch sweep",
        "`1800`",
    ),
    (("METRICS_WINDOW",), "Rolling terminal-session count for `docket status`", "`50`"),
    (
        ("RUNAWAY_TURNS_THRESHOLD",),
        "Past this many turns, `docket setup` flags a session as runaway",
        "`200`",
    ),
    (
        ("DOCKET_KEY_MAX_AGE_DAYS",),
        "`docket setup --fix`'s key-hygiene report flags a stored secret STALE past this age — a rotation nudge, never an expiry",
        "`90`",
    ),
    (
        ("TRACE_RETENTION_DAYS",),
        "How long a terminated trace file survives before `docket task prune --traces` deletes it, and the window after which a finished task's sessions are deleted",
        "`30`",
    ),
    (
        ("TASK_RETENTION_DAYS",),
        "How long a finished task's record and worktree survive before the `docket start` sweep and `docket task prune --traces` delete them; unset keeps them (a plan of record follows tasks by `updatedSince`)",
        "unset: kept",
    ),
    (
        ("EXPORT_QUEUE_MAX",),
        "Bound on the in-memory span queue the background exporter sender drains",
        "`1000`",
    ),
    (
        ("EXPORT_FLUSH_TIMEOUT_S",),
        "Per-flush wall-clock bound for the background exporter sender",
        "`5.0`",
    ),
    (
        ("TEMPLATE_VERSION",),
        "Workspace-prompt schema version; `docket setup --fix` flags older agents for rebuild past a bump",
        "`4`",
    ),
    (
        ("CONTEXT_BYTES_PER_TOKEN",),
        "Bytes-per-token estimator behind the static-context guards behind the prompt budget",
        "`4`",
    ),
    (
        ("CONTEXT_TOKEN_BUDGET",),
        "Fixed cap, in tokens, on the static part of each turn's prompt (SOUL.md and the workspace instructions); composition truncates past it",
        "unset: a share of the model's context window, never below `6000`",
    ),
    (
        ("DISTILL_TIMEOUT_S",),
        "Wall-clock bound on the one driver-backed summarising turn session compaction runs",
        "`120`",
    ),
    (
        ("DISPATCH_RETRIES_DEFAULT",),
        "Model requests sent again after the first try when one times out or hits a `daemon_error`, within the same turn, for any role with no per-role override",
        "`2`",
    ),
    (
        (
            "DISPATCH_RETRIES_LEAD",
            "DISPATCH_RETRIES_IMPLEMENTER",
            "DISPATCH_RETRIES_REVIEWER",
        ),
        "Per-role override of `DISPATCH_RETRIES_DEFAULT`",
        "same as `DISPATCH_RETRIES_DEFAULT`",
    ),
    (
        ("DISPATCH_RETRY_BACKOFF_S",),
        "Linear backoff base between retries — attempt N waits N times this many seconds",
        "`2`",
    ),
    (
        ("DISPATCH_RETRY_MAX_WAIT_S",),
        "Ceiling on a retry's sleep, whichever of the linear backoff or the endpoint's own `Retry-After` asked for longer",
        "`60`",
    ),
    (
        ("DISPATCH_SWEEP_WORKERS",),
        "`docket start`: how many pods one sweep tick runs at once (`1` is serial)",
        "`4`",
    ),
    (
        ("AGENT_LOOP_MAX_ITERATIONS",),
        "Machine guard on model round-trips within one hop; no step or role declares rounds",
        "`200`",
    ),
    (
        ("AGENT_LOOP_MAX_TOOL_CALLS",),
        "Machine guard on tool calls within one hop; no step or role declares tool calls",
        "`400`",
    ),
    (
        ("AGENT_LOOP_NO_PROGRESS_ROUNDS",),
        "Stops a turn after this many consecutive tool rounds that only repeat earlier results; `0` disables",
        "`3`",
    ),
    (
        ("AGENT_LOOP_MAX_CONSECUTIVE_TOOL_DENIALS",),
        "Stops a denial-only loop before it consumes the iteration/tool/token limits",
        "`3`",
    ),
    (
        ("DOCKET_TOOL_MAX_OUTPUT_CHARS",),
        "Ceiling on one tool result's text before it is visibly truncated — tune down for a small-context endpoint",
        "`30000`",
    ),
    (
        ("DOCKET_CLOCK_OFFSET_S",),
        "Shifts the wall clock by this many seconds so a test can expire a deadline without waiting; unset or invalid is `0`",
        "`0`",
    ),
    (
        ("AGENT_LOOP_WALL_CLOCK_TIMEOUT_S",),
        "Machine default wall-clock budget for one hop, used when neither the step's `timeout` nor the pod's `turnTimeoutS` is set",
        "`300`",
    ),
    (
        ("AGENT_LOOP_TOKEN_BUDGET",),
        "Hard cap on one turn's cumulative measured token usage",
        "`100000`",
    ),
    (
        ("AGENT_LOOP_REQUEST_TIMEOUT_S",),
        "Per-HTTP-call timeout passed to the chat backend; a timed-out request retried doubles it for the rest of the turn",
        "`120`",
    ),
    (
        ("MCP_CLIENT_TIMEOUT_S",),
        "Default per-call bound for an MCP server with no timeout of its own",
        "`10`",
    ),
    (
        ("MCP_CLIENT_MAX_TIMEOUT_S",),
        "Hard ceiling every server-specified MCP timeout is clamped to",
        "`60`",
    ),
    (
        ("FETCH_ALLOWED_DOMAINS",),
        "Comma-separated hostnames (or `*.domain` for its subdomains) every pod's `fetch` tool may reach, beside a pod's own `fetchDomains`",
        "empty (nothing allowed until opted in)",
    ),
    (
        ("FETCH_MAX_RESPONSE_BYTES",),
        "What the `fetch` tool returns before truncation: bytes of a text body, characters of a page's text",
        "`200000`",
    ),
    (
        ("FETCH_MAX_DOCUMENT_BYTES",),
        "Size cap on a PDF (refused whole if larger) or an HTML page (cut) the `fetch` tool reads",
        "`10000000`",
    ),
    (("FETCH_TIMEOUT_S",), "Default per-call wall-clock bound for the `fetch` tool", "`15`"),
    (
        ("TELEGRAM_POLL_TIMEOUT_S",),
        "The Telegram-side long-poll wait passed to `getUpdates`",
        "`25`",
    ),
    (
        ("TELEGRAM_REQUEST_TIMEOUT_S",),
        "This process's own socket timeout for Telegram calls — must exceed `TELEGRAM_POLL_TIMEOUT_S`",
        "`35`",
    ),
    (
        ("DOCKET_SECRETS_BACKEND",),
        "Stored-secret backend: `file` (default, `secrets.json`) or `keyring` (secret-tool/libsecret)",
        "`file`",
    ),
    (
        ("DOCKET_KEYRING_SERVICE",),
        "The libsecret service name secrets are stored under when `DOCKET_SECRETS_BACKEND=keyring`",
        "`docket-cli`",
    ),
    (("DOCKET_NO_TRACE",), "Set to `1` to disable trace-store writes", "unset (tracing on)"),
    (
        ("NO_COLOR",),
        "Any value switches output to plain mode (no colour, ASCII symbols); wins over `FORCE_COLOR`",
        "unset",
    ),
    (
        ("FORCE_COLOR",),
        "Any value but `0` keeps colour when stdout is not a terminal; output still does not wrap",
        "unset",
    ),
    (("TERM",), "`dumb` switches output to plain mode", "(the terminal's)"),
    (
        ("DOCKET_POD",),
        "Pod a command acts on when `--pod` is not given",
        "unset (the pod whose codebase contains the current directory)",
    ),
    (("DOCKET_NO_HINTS",), "Set to `1` to silence the closing `Next:` line", "unset"),
    (
        ("DOCKET_NO_EXPORT",),
        "Set to `1` to disable every export queue/flush action",
        "unset (export on)",
    ),
    (
        ("DOCKET_SANDBOX_IMAGE",),
        "Image for the Docker exec-jail (`docket setup sandbox on`)",
        "`alpine:3.20`",
    ),
    (
        ("DOCKET_SANDBOX_BACKEND",),
        "Force or disable the sandbox backend (`landlock`/`seatbelt`/`docker`/`none`) regardless of what is actually installed",
        "auto-detected (landlock on Linux, seatbelt on macOS; docker only after `docket setup sandbox backend docker`)",
    ),
    (
        ("DOCKET_SANDBOX_PROBE",),
        "`none` makes the Landlock probe report the kernel feature absent (tests that simulate a host with no backend)",
        "unset (the kernel is probed)",
    ),
    (
        ("SHELL",),
        "Login shell name; `docket setup` uses it to name the completion command it offers",
        "unset (bash assumed)",
    ),
    (
        ("DOCKET_SERVE_TOKEN",),
        "Fix `docket start`'s bearer token instead of the one in its token file",
        "unset (the token file's, generated once)",
    ),
    (
        ("DOCKET_SERVE_READ_TOKEN",),
        "A second bearer token for `docket start` that may only read (`GET`, `HEAD`); it must differ from the serve token",
        "unset (no read-only token)",
    ),
    (
        ("DOCKET_LLM_BASE_URL",),
        "Process-wide override that points every model at one endpoint (local dev, tests without stored config)",
        "unset",
    ),
    (
        ("DOCKET_LLM_API_KEY",),
        "Process-wide API key override, paired with `DOCKET_LLM_BASE_URL`",
        "unset",
    ),
    (
        (
            "ANTHROPIC_API_KEY",
            "OPENAI_API_KEY",
            "GOOGLE_AI_API_KEY",
            "OPENROUTER_API_KEY",
            "AI_GATEWAY_API_KEY",
            "VERCEL_OIDC_TOKEN",
            "GROQ_API_KEY",
            "MISTRAL_API_KEY",
            "DEEPSEEK_API_KEY",
            "XAI_API_KEY",
            "CEREBRAS_API_KEY",
            "TOGETHER_API_KEY",
        ),
        "Per-provider API key, named by a built-in provider document's `auth.credentials` "
        "(`models/catalog.py`'s catalog), checked when neither `DOCKET_LLM_API_KEY` nor a "
        "catalog-resolved credential is already present; also checked against docket's own "
        "secret store (`docket setup provider add`). A provider absent from the catalog falls back to "
        "`<PROVIDER>_API_KEY`",
        "unset",
    ),
    (
        ("DOCKET_CLI_ROOT",),
        "Repo root override used by the `bin/docket` launcher to select which project to `uv run` against",
        "package/launcher location",
    ),
    (
        ("DOCKET_PYTHON",),
        "Explicit interpreter for `bin/docket` to exec (e.g. a Homebrew venv)",
        "unset (auto-resolved)",
    ),
]


def _check_env_var_rows_match_scan() -> None:
    documented: set[str] = set()
    for names, _desc, _default in _ENV_VAR_ROWS:
        documented.update(names)
    scanned = _true_env_var_names()
    undocumented = sorted(scanned - documented)
    stale = sorted(documented - scanned)
    if undocumented:
        raise SystemExit(
            f"gen_cli_docs: environment variable(s) read by the code but missing from "
            f"_ENV_VAR_ROWS: {undocumented} — add a row in scripts/gen_cli_docs.py"
        )
    if stale:
        raise SystemExit(
            f"gen_cli_docs: _ENV_VAR_ROWS names variable(s) no code reads any more: "
            f"{stale} — remove them from scripts/gen_cli_docs.py"
        )


def _render_env_vars_table() -> str:
    _check_env_var_rows_match_scan()
    lines = ["| Variable | Description | Default |", "|----------|-------------|---------|"]
    for names, desc, default in _ENV_VAR_ROWS:
        var_cell = ", ".join(f"`{n}`" for n in names)
        lines.append(f"| {var_cell} | {desc} | {default} |")
    lines.append("")
    lines.append(
        "There is **no** environment kill switch for the audit log — a prior `DOCKET_NO_AUDIT` "
        "escape hatch was removed because it let anyone silently disable docket's only tamper "
        "record; audit writes are unconditional and best-effort (a write failure never raises, "
        "but it also can't be turned off)."
    )
    return "\n".join(lines) + "\n"


_TIPS = """\
### Batch Operations

Use bash loops for batch operations:

```bash
# Reset every member of a pod (rebuilds each member's files)
for id in $(docket pod show --json | jq -r '.members[].id'); do docket pod reset "$id" --yes; done

# Switch every role to another provider's models at once
docket setup model preset openrouter-free
```

### Usage Monitoring

Track daily usage:

```bash
# Add to crontab
0 23 * * * docket status --all --json >> ~/docket-status-$(date +%Y-%m).log
```

### Backup Strategy

Regular backups:

```bash
# Backup script
#!/bin/bash
# Everything docket owns: config/ (what you author) and state/ (what it writes)
tar -czf ~/backups/docket-$(date +%s).tar.gz -C ~ .docket

# Or a one-file snapshot of every pod's status
docket status --all --json > ~/backups/status-$(date +%s).json
```
"""

_NEXT_STEPS = """\
- [Agent Teams (Pods)](AGENT-TEAMS.md)
- [Main README](../README.md)
"""


def render(check_only: bool = False) -> str:
    group = _load_click_group()
    commands = {
        name: cmd for name, cmd in group.commands.items() if not getattr(cmd, "hidden", False)
    }

    grouped_names = {name for _heading, names in GROUPS for name in names}
    remaining = sorted(set(commands) - grouped_names)
    if remaining:
        raise SystemExit(
            f"gen_cli_docs: command(s) not assigned to a GROUPS section: {remaining} "
            "— add them to GROUPS in scripts/gen_cli_docs.py"
        )
    stale = sorted(grouped_names - set(commands))
    if stale:
        raise SystemExit(
            f"gen_cli_docs: GROUPS names command(s) no longer in the registry: {stale} "
            "— remove them from scripts/gen_cli_docs.py"
        )

    lines: list[str] = []
    lines.append("# Command Reference\n")
    lines.append(
        "Generated from the live Typer registry by `scripts/gen_cli_docs.py` — do not "
        "hand-edit. Regenerate with `uv run python scripts/gen_cli_docs.py` after changing "
        "any CLI help string; `scripts/gen_cli_docs.py --check` fails CI on drift.\n"
    )
    lines.append(
        "Complete reference for all docket commands, rendered from each command's own "
        "`--help` text so the CLI and this document can never drift apart.\n"
    )

    lines.append("## Table of Contents\n")
    for heading, _names in GROUPS:
        lines.append(f"- [{heading}](#{_slug(heading)})")
    for heading in (
        "Global Options",
        "Exit Codes",
        "Environment Variables",
        "Tips and Tricks",
        "Next Steps",
    ):
        lines.append(f"- [{heading}](#{_slug(heading)})")
    lines.append("")

    for heading, names in GROUPS:
        lines.append(f"## {heading}\n")
        for name in names:
            lines.append(_render_command(name, commands[name]))
            lines.append("\n---\n")

    lines.append("## Global Options\n")
    lines.append(_GLOBAL_OPTIONS)
    lines.append("\n---\n")

    lines.append("## Exit Codes\n")
    lines.append(_EXIT_CODES)
    lines.append("\n---\n")

    lines.append("## Environment Variables\n")
    lines.append(_render_env_vars_table())
    lines.append("\n---\n")

    lines.append("## Tips and Tricks\n")
    lines.append(_TIPS)
    lines.append("\n---\n")

    lines.append("## Next Steps\n")
    lines.append(_NEXT_STEPS)

    text = "\n".join(lines)
    # Collapse runs of 3+ blank lines and ensure a single trailing newline.
    while "\n\n\n\n" in text:
        text = text.replace("\n\n\n\n", "\n\n\n")
    return text.rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    check_only = "--check" in argv

    rendered = render(check_only=check_only)

    if check_only:
        current = COMMANDS_MD.read_text(encoding="utf-8") if COMMANDS_MD.exists() else None
        if current == rendered:
            print(f"gen_cli_docs: {COMMANDS_MD.relative_to(ROOT)} is up to date.")
            return 0
        print(
            f"gen_cli_docs: {COMMANDS_MD.relative_to(ROOT)} is STALE — "
            "run `uv run python scripts/gen_cli_docs.py` to regenerate.",
            file=sys.stderr,
        )
        return 1

    COMMANDS_MD.write_text(rendered, encoding="utf-8")
    print(f"gen_cli_docs: wrote {COMMANDS_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
