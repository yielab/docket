"""Release assets are immutable, verified, and protected before publication."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import textwrap
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml

LANE = "release"
REASON = "Prevents a release from publishing an unverifiable or mutable asset, or a Homebrew formula whose digest or metadata has drifted from the actually published artifact."
RETIRE_WHEN = "release publication moves off GitHub Releases and Homebrew, and a different guard covers the new channel."

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "release.yml"
FORMULA = ROOT / "Formula" / "docket-cli.rb"
INSTALLER = ROOT / "install.sh"


def test_release_workflow_builds_verifiable_package_assets() -> None:
    """The tag workflow must produce packages plus verification evidence."""
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "uv build" in workflow
    assert re.search(r"dist/.*\.whl", workflow)
    assert re.search(r"dist/.*\.tar\.gz", workflow)
    assert "sha256" in workflow.lower()
    assert "sbom" in workflow.lower()
    assert "attest-build-provenance" in workflow


def test_release_publication_is_a_protected_build_consumer() -> None:
    """Publishing cannot run in the same unprotected job that creates bytes."""
    document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    jobs = document["jobs"]

    assert "build" in jobs
    assert "publish" in jobs
    publish = jobs["publish"]
    needs = publish.get("needs", [])
    assert "build" in ([needs] if isinstance(needs, str) else needs)
    assert publish.get("environment") == "release"
    assert publish.get("permissions", {}).get("contents") == "write"
    assert publish.get("permissions", {}).get("id-token") == "write"


def test_publish_job_resolves_the_repository_without_a_checkout() -> None:
    """`gh` cannot infer a repository in a job that never checks out
    source: the publish job downloads only `build`'s verified bytes, so
    the repository must be named explicitly or `gh release create` dies."""
    document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    publish = document["jobs"]["publish"]
    steps = publish["steps"]

    assert not any("checkout" in str(step.get("uses", "")) for step in steps), (
        "the publish job must not check out source; keep it a consumer of build's bytes"
    )

    release_steps = [step for step in steps if "gh release create" in str(step.get("run", ""))]
    assert release_steps, "the publish job no longer creates a GitHub release"
    for step in release_steps:
        explicit_flag = "--repo" in step["run"]
        explicit_env = "GH_REPO" in (step.get("env") or {})
        assert explicit_flag or explicit_env, (
            "gh release create must name the repository (--repo or GH_REPO): "
            "there is no checkout for it to infer one from"
        )


def test_formula_uses_the_release_asset_and_apache_metadata() -> None:
    formula = FORMULA.read_text(encoding="utf-8")

    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert f"releases/download/v{version}/docket-v{version}.tar.gz" in formula
    assert 'license "Apache-2.0"' in formula
    checksum = re.search(r'^\s*sha256 "([0-9a-f]{64})"', formula, re.MULTILINE)
    assert checksum is not None
    assert checksum.group(1) != "0" * 64


RELEASE_ASSET_SIDECAR = (
    "https://github.com/yielab/docket/releases/download/v{version}/docket-v{version}.tar.gz.sha256"
)


def test_formula_digest_matches_the_published_release_asset() -> None:
    """The formula must pin the digest of the asset users will actually
    download. This cannot be precomputed: the sdist (unlike the wheel)
    does not build byte-identically everywhere, so only the runner's
    bytes -- never a developer machine's -- may become the pinned digest,
    written afterwards by `scripts/update-homebrew-sha.sh`. Reads the tiny
    `.sha256` sidecar rather than the multi-megabyte tarball."""
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    pinned = re.search(r'^\s*sha256 "([0-9a-f]{64})"', FORMULA.read_text(encoding="utf-8"), re.M)
    assert pinned is not None, "the formula lost its sha256 pin"

    url = RELEASE_ASSET_SIDECAR.format(version=version)
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            sidecar = response.read().decode()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            pytest.skip(
                f"release v{version} is not published yet; the formula pin is "
                "unverifiable until it is, and must then be refreshed with "
                "scripts/update-homebrew-sha.sh"
            )
        raise
    except urllib.error.URLError as error:  # pragma: no cover - offline environments
        pytest.skip(f"cannot reach the release asset sidecar: {error}")

    published = sidecar.split()[0]
    assert pinned.group(1) == published, (
        f"Formula/docket-cli.rb pins {pinned.group(1)} but the published "
        f"v{version} asset is {published}; run scripts/update-homebrew-sha.sh v{version}"
    )


def test_remote_installer_uses_a_versioned_verified_asset() -> None:
    installer = INSTALLER.read_text(encoding="utf-8")

    assert "/archive/refs/heads/main" not in installer
    assert "/releases/download/" in installer
    assert ".sha256" in installer


def _write_executable(path: Path, body: str) -> None:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)


def _run_remote_installer(
    tmp_path: Path, *, payload: bytes, trusted: bytes
) -> tuple[int, str, bool]:
    remote = tmp_path / "remote"
    fake_bin = tmp_path / "fake-bin"
    prefix = tmp_path / "prefix"
    remote.mkdir()
    fake_bin.mkdir()
    shutil.copy2(INSTALLER, remote / "install.sh")
    payload_path = tmp_path / "payload.tar.gz"
    payload_path.write_bytes(payload)
    tar_marker = tmp_path / "tar-called"

    _write_executable(
        fake_bin / "curl",
        """#!/usr/bin/env bash
set -euo pipefail
output=""
url=""
while (($#)); do
  case "$1" in
    -o|--output) output="$2"; shift 2 ;;
    -*) shift ;;
    *) url="$1"; shift ;;
  esac
done
if [[ "$url" == *.sha256 ]]; then
  asset_name="${url##*/}"
  body="${TRUSTED_SHA}  ${asset_name%.sha256}"
else
  body="$(cat "$PAYLOAD_PATH")"
fi
if [[ -n "$output" ]]; then
  printf '%s' "$body" > "$output"
else
  printf '%s' "$body"
fi
""",
    )
    _write_executable(
        fake_bin / "tar",
        """#!/usr/bin/env bash
set -euo pipefail
printf 'called' > "$TAR_MARKER"
exit 23
""",
    )
    _write_executable(
        fake_bin / "python3",
        """#!/usr/bin/env bash
exit 0
""",
    )
    env = {
        **os.environ,
        "DOCKET_PREFIX": str(prefix),
        "HOME": str(tmp_path / "home"),
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "PAYLOAD_PATH": str(payload_path),
        "TAR_MARKER": str(tar_marker),
        "TRUSTED_SHA": hashlib.sha256(trusted).hexdigest(),
    }
    completed = subprocess.run(
        ["bash", str(remote / "install.sh")],
        cwd=remote,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.returncode, completed.stdout + completed.stderr, tar_marker.exists()


def test_valid_checksum_reaches_extraction(tmp_path: Path) -> None:
    payload = b"trusted release bytes"

    _returncode, _output, extracted = _run_remote_installer(
        tmp_path, payload=payload, trusted=payload
    )

    assert extracted is True


def test_tampered_asset_is_rejected_before_extraction(tmp_path: Path) -> None:
    returncode, output, extracted = _run_remote_installer(
        tmp_path,
        payload=b"trusted release bytes with one changed byte",
        trusted=b"trusted release bytes",
    )

    assert returncode != 0
    assert "checksum" in output.lower()
    assert extracted is False


# -- the installer swaps a finished venv in; it never deletes the working one first ------------


def _pypi_reachable() -> bool:
    try:
        with socket.create_connection(("pypi.org", 443), timeout=5):
            return True
    except OSError:
        return False


def _installer_tree(tmp_path: Path, *, constraints: str | None = None) -> Path:
    """A stand-in source tree: the real installer, a package named docket whose
    `python -m docket --version` answers, and one third-party dependency (six)."""
    tree = tmp_path / "tree"
    (tree / "bin").mkdir(parents=True)
    (tree / "docket").mkdir()
    shutil.copy2(INSTALLER, tree / "install.sh")
    (tree / "bin" / "docket").write_text("#!/usr/bin/env bash\n", encoding="utf-8")
    (tree / "pyproject.toml").write_text(
        '[build-system]\nrequires = ["setuptools"]\nbuild-backend = "setuptools.build_meta"\n'
        '[project]\nname = "docket"\nversion = "0.0.1"\ndependencies = ["six"]\n'
        '[tool.setuptools]\npackages = ["docket"]\n',
        encoding="utf-8",
    )
    (tree / "docket" / "__init__.py").write_text("", encoding="utf-8")
    (tree / "docket" / "__main__.py").write_text(
        "import sys\n"
        "if sys.argv[1:] == ['--version']:\n"
        "    print('docket 0.0.1')\n"
        "else:\n"
        "    sys.exit(2)\n",
        encoding="utf-8",
    )
    if constraints is not None:
        (tree / "constraints.txt").write_text(constraints, encoding="utf-8")
    return tree


def _installer_env(tmp_path: Path, **extra: str) -> dict[str, str]:
    (tmp_path / "home").mkdir(exist_ok=True)
    return {
        **os.environ,
        "DOCKET_PREFIX": str(tmp_path / "prefix"),
        "DOCKET_HOME": str(tmp_path / "docket-home"),
        "HOME": str(tmp_path / "home"),
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        **extra,
    }


def _run_installer(tree: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(tree / "install.sh")],
        cwd=tree,
        env=env,
        text=True,
        capture_output=True,
        timeout=600,
        check=False,
    )


def _launcher_version(tmp_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(tmp_path / "prefix" / "bin" / "docket"), "--version"],
        text=True,
        capture_output=True,
        timeout=60,
        check=False,
    )


@pytest.fixture
def online() -> None:
    if not _pypi_reachable():
        pytest.skip("cannot reach PyPI: the installer builds a real venv")


def test_installer_body_is_wrapped_in_main() -> None:
    """A truncated `curl | bash` download must not run a half-script."""
    subprocess.run(["bash", "-n", str(INSTALLER)], check=True)
    lines = [ln for ln in INSTALLER.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines[-1] == 'main "$@"'


def test_failed_reinstall_leaves_the_previous_docket_working(tmp_path: Path, online: None) -> None:
    tree = _installer_tree(tmp_path)
    first = _run_installer(tree, _installer_env(tmp_path))
    assert first.returncode == 0, first.stdout + first.stderr
    assert _launcher_version(tmp_path).stdout.strip() == "docket 0.0.1"
    venv = tmp_path / "prefix" / "lib" / "docket" / "venv"
    (venv / "previous-install-marker").write_text("x", encoding="utf-8")

    unreachable = {"PIP_INDEX_URL": "http://127.0.0.1:9/simple", "PIP_RETRIES": "0"}
    second = _run_installer(tree, _installer_env(tmp_path, **unreachable))
    output = second.stdout + second.stderr

    assert second.returncode != 0, output
    assert "previous install is unchanged" in output
    assert (venv / "previous-install-marker").exists(), "the working venv was touched"
    assert _launcher_version(tmp_path).stdout.strip() == "docket 0.0.1"
    assert not (venv.parent / "venv.new").exists(), "a failed build must be removed"


def test_successful_reinstall_swaps_the_venv_and_leaves_no_debris(
    tmp_path: Path, online: None
) -> None:
    tree = _installer_tree(tmp_path)
    env = _installer_env(tmp_path)
    assert _run_installer(tree, env).returncode == 0
    venv = tmp_path / "prefix" / "lib" / "docket" / "venv"
    (venv / "previous-install-marker").write_text("x", encoding="utf-8")

    second = _run_installer(tree, env)

    assert second.returncode == 0, second.stdout + second.stderr
    assert not (venv / "previous-install-marker").exists()
    assert sorted(p.name for p in venv.parent.iterdir()) == ["venv"]
    assert _launcher_version(tmp_path).stdout.strip() == "docket 0.0.1"
    pip = subprocess.run(
        [str(venv / "bin" / "pip"), "--version"], text=True, capture_output=True, check=False
    )
    assert pip.returncode == 0, "console scripts still name the build directory: " + pip.stderr


def test_constraints_in_the_tree_pin_the_dependencies(tmp_path: Path, online: None) -> None:
    """Two installs of one version must resolve the same dependencies."""
    tree = _installer_tree(tmp_path, constraints="six==1.16.0\n")

    result = _run_installer(tree, _installer_env(tmp_path))

    assert result.returncode == 0, result.stdout + result.stderr
    python = tmp_path / "prefix" / "lib" / "docket" / "venv" / "bin" / "python"
    pinned = subprocess.run(
        [str(python), "-c", "import six; print(six.__version__)"],
        text=True,
        capture_output=True,
        check=True,
    )
    assert pinned.stdout.strip() == "1.16.0"


def test_release_workflow_ships_a_constraints_file_in_the_tarball() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "uv export --no-dev --no-emit-project --no-hashes" in workflow
    assert "constraints.txt" in workflow


def test_formula_caveats_name_only_commands_docket_lists() -> None:
    formula = FORMULA.read_text(encoding="utf-8")
    block = re.search(r"def caveats\s*<<~EOS\n(.*?)\n\s*EOS", formula, re.DOTALL)
    assert block is not None, "the formula lost its caveats"
    # The example block is the indented part; unindented prose may begin with "docket".
    named = re.findall(r"^[ \t]+docket (\w[\w-]*)", textwrap.dedent(block.group(1)), re.M)
    assert named, "the caveats name no docket command"
    assert "service do" not in formula

    help_text = subprocess.run(
        [sys.executable, "-m", "docket", "--help"],
        cwd=ROOT,
        env={**os.environ, "COLUMNS": "120", "NO_COLOR": "1"},
        text=True,
        capture_output=True,
        timeout=120,
        check=True,
    ).stdout
    # GITHUB_ACTIONS makes Typer force a terminal; NO_COLOR drops colour but keeps bold and dim.
    help_text = re.sub(r"\x1b\[[0-9;]*m", "", help_text)
    listed = set(re.findall(r"^│ (\w[\w-]*)\s", help_text, re.M))
    assert listed, "could not read the command list from `docket --help`"
    assert set(named) <= listed, f"caveats name {sorted(set(named) - listed)}"
