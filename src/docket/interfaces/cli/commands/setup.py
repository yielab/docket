"""The setup group: the first-run report as data, then only what is missing."""

from __future__ import annotations

import contextlib
import itertools
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import typer

from docket.governance import policy as _policy
from docket.interfaces.cli.commands import contract as _contract
from docket.interfaces.cli.commands import service as _service
from docket.interfaces.cli.commands import service_options as _service_options
from docket.interfaces.cli.commands import setup_check as _setup_check
from docket.interfaces.cli.commands import setup_model_provider as _setup_model_provider
from docket.interfaces.cli.commands import setup_notify as _setup_notify
from docket.interfaces.cli.commands import setup_sandbox as _setup_sandbox
from docket.interfaces.cli.render import ui
from docket.kernel.home import current_home
from docket.kernel.ports import git as _git
from docket.kernel.ports import jail as _jail
from docket.kernel.ports import process as _process
from docket.models import catalog as _prov
from docket.models import provider_lifecycle as _provider_lifecycle
from docket.operator import enable_channel, load_catalog, unreached_warning
from docket.teams import fleet as _fleet
from docket.teams import model_selection as _mp

setup_app = typer.Typer(
    name="setup",
    no_args_is_help=False,
    invoke_without_command=True,
)

_PROVIDER_COMMAND = "docket setup provider add <name>"
_NOTIFY_COMMAND = "docket setup notify enable desktop"
_SANDBOX_COMMAND = "docket setup sandbox on"
_OFFERED = 2  # providers named beside `local` in the first question


@dataclass(frozen=True)
class Piece:
    """One line of the first-run report: ready or not, why, and the command that fixes it."""

    name: str
    ok: bool
    reason: str
    command: str


_UNKNOWN = Piece("", True, "", "")


@dataclass(frozen=True)
class Readiness:
    """The first-run report as data; ``endpoint`` is the one required piece."""

    endpoint: Piece
    notify: Piece = _UNKNOWN
    sandbox: Piece = _UNKNOWN
    shell: Piece = _UNKNOWN
    service: Piece = _UNKNOWN
    endpoint_words: str = ""

    def pieces(self) -> list[Piece]:
        return [self.endpoint, self.notify, self.sandbox, self.shell, self.service]


def _endpoint_check() -> tuple[Piece, str]:
    """The endpoint piece and the same fact in a person's words (``reason`` is the machine's:
    ``--json`` and the installer read it, so it stays as it was)."""
    resolved: list[str] = []
    for role in ("lead", "implementer"):
        try:
            model = _mp.resolve_role_model(role)
            state = _provider_lifecycle.model_readiness(model)
        except Exception as exc:
            reason = f"{role}: {exc}"
            return Piece("model endpoint", False, reason, _PROVIDER_COMMAND), reason
        if not state.ready:
            reason = f"{role} -> {model}: {state.issue}"
            if state.credential_name and not state.credential_present:
                words = f"no key for {state.provider} ({state.credential_name})"
            else:
                words = f"{role} -> {model}: {state.issue}"
            return Piece("model endpoint", False, reason, _PROVIDER_COMMAND), words
        resolved.append(f"{role} -> {model}")
    reason = ", ".join(resolved)
    return Piece("model endpoint", True, reason, ""), reason


def _notify_piece() -> Piece:
    delivering = load_catalog().delivering()
    if unreached_warning(delivering) is None:
        return Piece("notifications", True, ", ".join(delivering), "")
    return Piece("notifications", False, "console only (nobody is told)", _NOTIFY_COMMAND)


def _backend_found() -> str:

    return _jail.sandbox_availability().backend


def _sandbox_piece() -> Piece:
    backend = _backend_found()
    if _fleet.get_isolation_enabled():
        return Piece("sandbox", True, f"on ({backend})", "")
    return Piece("sandbox", False, f"off; backend found: {backend}", _SANDBOX_COMMAND)


def _shell_name() -> str:
    name = Path(os.environ.get("SHELL", "")).name
    return name if name in ("bash", "zsh") else ""


def _shell_piece() -> Piece:
    shell = _shell_name()
    command = f"docket setup shell {shell or 'bash'}"
    rc_files = [Path.home() / ".bashrc", Path.home() / ".zshrc"]
    for rc in rc_files:
        with contextlib.suppress(OSError):
            if "docket setup shell" in rc.read_text(encoding="utf-8"):
                return Piece("shell completion", True, f"enabled in {rc.name}", "")
    return Piece("shell completion", False, "not enabled", command)


def _service_piece() -> Piece:
    saved = _service_options.describe(_service_options.load())
    suffix = f"; saved options: {saved}" if saved else ""
    pid = _service.running_pid()
    if pid is None:
        return Piece("background service", False, f"not running{suffix}", "docket start")
    port = _service.running_port()
    where = f"pid {pid}, port {port}" if port is not None else f"pid {pid}"
    return Piece("background service", True, f"running ({where}){suffix}", "")


def readiness() -> Readiness:
    """Compute the report without printing or writing; ``init`` and ``run`` read it."""
    endpoint, words = _endpoint_check()
    return Readiness(
        endpoint=endpoint,
        notify=_notify_piece(),
        sandbox=_sandbox_piece(),
        shell=_shell_piece(),
        service=_service_piece(),
        endpoint_words=words,
    )


def _source_root() -> Path:
    """The directory a source checkout keeps ``VERSION`` and ``.git`` in (``src/docket/cli``'s
    great-grandparent); under an installed wheel it is a site-packages ancestor with neither."""
    return Path(__file__).resolve().parents[3]


def _package_version() -> str | None:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("docket")
    except PackageNotFoundError:
        return None


def _source_revision(root: Path) -> str:
    """``git <sha8>[, dirty]`` when *root* is a git checkout whose ``git`` answers; ``""`` for
    an installed wheel. The version alone cannot tell a tree ahead of its tag from the
    release that tag built."""
    if not (root / ".git").exists():
        return ""
    sha = _git.git_head_sha(str(root))
    if not sha:
        return ""
    label = f"git {sha[:8]}"
    if _git.git_worktree_changes(str(root)):
        label += ", dirty"
    return label


def _resolve_version() -> str:
    """docket version -- package metadata, falling back to the VERSION file, plus the source
    revision when run from a git checkout."""
    root = _source_root()
    base = _package_version()
    if base is None:
        cand = root / "VERSION"
        base = cand.read_text(encoding="utf-8").strip() if cand.is_file() else "unknown"
    revision = _source_revision(root)
    return f"{base} ({revision})" if revision else base


def _version_callback(value: bool) -> None:
    if value:
        print(f"docket {_resolve_version()}")
        raise typer.Exit(0)


# -- the steps the flow runs ---------------------------------------------------------------


def step_security() -> None:
    """Tighten docket-owned config and secrets files to owner-only."""
    hardened: list[str] = []
    home = current_home()
    for path in (current_home().fleet_file, home.secrets_file, home.secrets_meta_file):
        if not path.is_file():
            continue
        try:
            mode = os.stat(path).st_mode & 0o777
        except OSError:
            continue
        if mode & 0o077:
            with contextlib.suppress(OSError):
                os.chmod(path, 0o600)
                hardened.append(str(path))
    for path_text in hardened:
        ui.success(f"Tightened permissions to 600: {path_text}")


def step_policies() -> None:
    """Install the baseline guardrail policies; never overwrites local edits."""
    result = _policy.install_policies()
    if not result.template_dir.is_dir():
        ui.warn(f"Policy templates not found at {result.template_dir}")
        return
    count = len(result.installed)
    if count:
        ui.success(f"Installed {count} baseline {'policy' if count == 1 else 'policies'}")


# -- the report ----------------------------------------------------------------------------


def _report(r: Readiness) -> None:
    """The report as a checklist, what is missing first; the first run draws the banner."""
    first_run = _contract.is_tty() and not r.endpoint.ok
    if first_run:
        ui.banner("setup")
    else:
        ui.header("setup")
    rows: list[tuple[str, str, str, str]] = []
    for i, piece in enumerate(r.pieces()):
        detail = r.endpoint_words if i == 0 and r.endpoint_words else piece.reason
        state = "ok" if piece.ok else "missing" if i == 0 else "optional"
        rows.append((state, piece.name, detail, piece.command))
    ui.checklist(sorted(rows, key=lambda row: ("missing", "optional", "ok").index(row[0])))


def _report_json(r: Readiness) -> dict[str, object]:
    return {"ready": r.endpoint.ok, "pieces": [asdict(p) for p in r.pieces()]}


def _ask_text(prompt: str, default: str = "") -> str | None:
    """One free-text answer, ``default`` on Enter; ``None`` on end of input or Ctrl-C, after a
    newline, so a question can be left without ``Aborted.``."""
    try:
        reply = input(prompt)
    except (EOFError, KeyboardInterrupt):
        sys.stdout.write("\n")
        return None
    return reply.strip() or default


def _ran(command: str) -> None:
    ui.dim(f"ran: {command}")


def _endpoint_left() -> int:
    """The provider question was left: say what is still missing and end the flow."""
    ui.error("Model endpoint missing", f"Run {_PROVIDER_COMMAND}")
    return 1


def _ask_endpoint() -> int:
    catalog = _prov.load_catalog()
    presets = (n for n in _mp.known_presets() if n != "local" and n in catalog.entries)
    others = list(itertools.islice(presets, _OFFERED))
    chosen = _ask_text(
        f"Provider [local] (also {', '.join(others)}; all: docket setup provider list): ", "local"
    )
    if chosen is None:
        return _endpoint_left()
    spec = catalog.get(chosen)
    url: str | None = None
    if spec is None:
        url = _ask_text(f"Base URL of {chosen}: ")
        if url is None:
            return _endpoint_left()
        if not url:
            ui.error("A new provider needs its base URL")
            return 1
    needs_key = bool(spec and spec.auth.type != "none" and spec.auth.credentials)
    cred_flag = " --credential" if needs_key else ""
    _ran(f"docket setup provider add {chosen}{' ' + url if url else ''}{cred_flag}")
    return _setup_model_provider.add_provider(chosen, url)


def _ask_telegram() -> None:
    """The wizard's Telegram step: the same one-operation connect `setup notify enable` does."""
    import getpass

    chat = _ask_text("Telegram chat id: ")
    if not chat:
        ui.warn("Skipped: no chat id")
        return
    try:
        token = getpass.getpass("Bot token (hidden; blank keeps the stored one): ").strip() or None
    except (EOFError, KeyboardInterrupt):
        sys.stdout.write("\n")
        ui.warn("Skipped: no bot token")
        return
    _ran(f"docket setup notify enable telegram --chat {chat} --token")
    try:
        written = _setup_notify.enable_telegram([chat], token, test=False)
    except _setup_notify.NotifySetupError as exc:
        ui.error("Telegram not connected", str(exc))
        return
    ui.success(f"Telegram connected: chat {chat}, {len(written.bindings)} Lead binding(s)")


def _ask_optional(r: Readiness) -> None:
    desktop = not r.notify.ok and _process.desktop_notifications_available()
    if desktop and _contract.ask("Enable desktop notifications?", default=False):
        _ran(_NOTIFY_COMMAND)
        enable_channel("desktop")
        ui.success("Channel enabled: desktop")
    if not r.notify.ok and _contract.ask("Set up Telegram?", default=False):
        _ask_telegram()
    if (
        not r.sandbox.ok
        and _backend_found() != "none"
        and _contract.ask("Turn the sandbox on?", default=False)
    ):
        _ran(_SANDBOX_COMMAND)
        _setup_sandbox.isolate("on")
    shell = _shell_name()
    if not r.shell.ok and shell and _contract.ask(f"Enable {shell} completion?", default=False):
        _ran(r.shell.command)
        ui.info(f'Add to your rc file: eval "$(docket setup shell {shell})"')


def run_flow(json_out: bool = False) -> int:
    """The report, then (on a TTY) only what is missing; exit 1 when the endpoint is missing."""
    r = readiness()
    if json_out:
        _contract.emit_json(_report_json(r))
        return 0 if r.endpoint.ok else 1
    _report(r)
    interactive = _contract.is_tty()
    if not r.endpoint.ok:
        if not interactive:
            ui.error("Model endpoint missing", f"Run {r.endpoint.command}")
            return 1
        if _ask_endpoint() != 0:
            return 1
        r = readiness()
        if not r.endpoint.ok:
            ui.error("Model endpoint still missing", r.endpoint_words or r.endpoint.reason)
            return 1
    if interactive:
        _ask_optional(r)
    ui.success("Ready.")
    _contract.next_step("cd into a repo and run docket init")
    return 0


@setup_app.callback(invoke_without_command=True)
def setup_callback(
    ctx: typer.Context,
    json_out: bool = typer.Option(False, "--json", help="Emit the report as JSON"),
    fix: bool = typer.Option(
        False,
        "--fix",
        help="Tighten fleet and secrets file modes, install baseline policies, re-sync the "
        "dispatch ledger",
    ),
) -> None:
    """Set up this workstation: model endpoint, notifications, sandbox, shell.

    Bare, this is the first run: the report, then only what is missing. On a terminal it asks for what is missing, required first, and prints every
    command it runs. Off a terminal it prints the report and exits 1 when the
    model endpoint is missing. --fix makes the repairs listed on that option, then
    reports health; with --json the dispatch ledger is only reported.

    Example: docket setup"""
    if ctx.invoked_subcommand is not None:
        return
    if fix:
        # Under --json the repair lines go to stderr, so stdout is only the report.
        with contextlib.redirect_stdout(sys.stderr) if json_out else contextlib.nullcontext():
            step_security()
            step_policies()
        raise typer.Exit(_setup_check.run_check(json_out=json_out, do_fix=True))
    raise typer.Exit(run_flow(json_out))
