"""Tests that the repository's third-party supply obeys the cooldown its resolvers declare."""

# ============================================================================
# Imports
# ============================================================================

import datetime as dt
import hashlib
import os
import re
import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path
from typing import Any

import pytest

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
MANIFEST = ROOT / "pyproject.toml"
TOOLCHAIN = ROOT / ".config" / "mise" / "config.toml"
TOOLCHAIN_LOCK = ROOT / ".config" / "mise" / "mise.lock"
LOCK = ROOT / "uv.lock"
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
PIPELINES = (WORKFLOW,)
# The projection policy names the template its compiler shares; the product carries it.
PROJECTION = ROOT / ".config" / "checks" / "ci-projection" / "policy.toml"
RESOURCES = "runtime/*/python/lib/python*/site-packages/ethos/resources"
# A file's age is stated by the index that serves it; the fixture fixes the moment it counts from.
NOW = dt.datetime.now(dt.UTC)
FRESH = dt.timedelta(hours=1)
RECENT = dt.timedelta(hours=36)
MIDDLE = dt.timedelta(days=5)
OLD = dt.timedelta(days=10)
PACKAGE = "probe-supply"
# Each index carries the releases of one case set; a release's age is its distance from `NOW`.
INDEXES = {
    "eligible": {"1.0.0": OLD, "2.0.0": RECENT},
    "inside": {"1.0.0": OLD, "2.0.0": RECENT, "3.0.0": FRESH},
    "with-prerelease": {"2.0.0": RECENT, "2.5.0rc1": MIDDLE},
    "only-prerelease": {"2.5.0rc1": MIDDLE},
}
USES = re.compile(r"^\s*(?:- )?uses:\s*(\S+)\s*$", re.MULTILINE)
COMMIT_PINNED = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
DURATION = re.compile(
    r"^P?T?(?P<size>\d+(?:\.\d+)?)\s*"
    r"(?P<unit>hours?|hrs?|h|days?|d|weeks?|w|minutes?|mins?|m|s)$"
)
SCALE = {"h": 1.0, "d": 24.0, "w": 168.0, "m": 1.0 / 60.0, "s": 1.0 / 3600.0}
TIMEOUT = 120

# ============================================================================
# Private Helpers
# ============================================================================


def _load(path: Path) -> dict[str, Any]:
    """Return a TOML document."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _hours(span: str) -> float:
    """Return a duration in hours, from either declaration or from a lock's ISO span."""
    if span.startswith("P"):
        sized = re.match(r"^PT(?P<size>[\d.]+)(?P<unit>[HMS])$", span) or re.match(
            r"^P(?P<size>[\d.]+)(?P<unit>D)$", span
        )
        assert sized is not None, f"{span!r} is not an ISO duration this check reads"
        return float(sized["size"]) * SCALE[sized["unit"].lower()]
    matched = DURATION.match(span)
    assert matched is not None, f"{span!r} is not a duration this check reads"
    return float(matched["size"]) * SCALE[matched["unit"][0].lower()]


def _declared() -> float:
    """Return the cooldown the uv resolver declares, in hours."""
    return _hours(str(_load(MANIFEST)["tool"]["uv"]["exclude-newer"]))


def _toolchain_cooldown() -> float:
    """Return the cooldown the toolchain manager declares, in hours."""
    return _hours(str(_load(TOOLCHAIN)["settings"]["minimum_release_age"]))


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run one command with the environment a child process needs, and return its result."""
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in {"VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONHOME", "PYTHONPATH"}
    }
    return subprocess.run(
        args,
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
    )


def _uv() -> str:
    """Return the uv the toolchain installed, or fail naming it."""
    found = shutil.which("uv")
    assert found is not None, "uv is not on PATH; the toolchain installs it"
    return found


def _git(*args: str) -> str:
    """Run one read-only git command at the repository root and return its output."""
    found = shutil.which("git")
    assert found is not None, "git is not on PATH; the lock's moment comes from it"
    result = _run([found, *args], ROOT)
    assert result.returncode == 0, result.stderr
    return result.stdout


def _wheel(directory: Path, version: str, published: dt.datetime) -> tuple[str, str]:
    """Write one minimal wheel and return its file name and its SHA-256."""
    stem = f"probe_supply-{version}"
    name = f"{stem}-py3-none-any.whl"
    body = {
        f"{stem}.dist-info/METADATA": (
            f"Metadata-Version: 2.4\nName: {PACKAGE}\nVersion: {version}\nRequires-Python: >=3.14\n"
        ),
        f"{stem}.dist-info/WHEEL": (
            "Wheel-Version: 1.0\nGenerator: di-effect tests\nRoot-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        ),
        f"{stem}.dist-info/RECORD": "",
        "probe_supply/__init__.py": f"VALUE = {version!r}\n",
    }
    path = directory / name
    with zipfile.ZipFile(path, "w") as archive:
        for member, text in body.items():
            archive.writestr(member, text)
    assert published < NOW
    return name, hashlib.sha256(path.read_bytes()).hexdigest()


def _index(root: Path, releases: dict[str, dt.timedelta]) -> str:
    """Write a flat index for one case set and return its URL.

    A flat index serves one directory per distribution, named as the distribution is, and each
    entry states when that file was published.
    """
    directory = root / PACKAGE
    directory.mkdir(parents=True, exist_ok=True)
    files = []
    for version, age in releases.items():
        published = NOW - age
        name, digest = _wheel(directory, version, published)
        stamp = published.strftime("%Y-%m-%dT%H:%M:%SZ")
        files.append(
            f'<a href="{name}#sha256={digest}" data-requires-python="&gt;=3.14"'
            f' data-upload-time="{stamp}">{name}</a><br/>'
        )
    (directory / "index.html").write_text(
        f"<!DOCTYPE html><html><body>{''.join(files)}</body></html>", encoding="utf-8"
    )
    return root.as_uri()


@pytest.fixture(scope="module")
def resolutions(tmp_path_factory: pytest.TempPathFactory) -> dict[str, tuple[int, str, str]]:
    """Resolve the fixture's releases under each cooldown the scenarios name, once.

    Each resolution runs the repository's own resolver, offline, against an index the fixture
    wrote: the cooldown is judged by the tool that enforces it, not by reading a setting. Each
    case returns its exit code, its output, and the lock it wrote, empty when it wrote none.
    """
    root = tmp_path_factory.mktemp("supply")
    declared = _declared()
    indexes = {
        name: _index(root / "indexes" / name, releases) for name, releases in INDEXES.items()
    }
    cases = {
        "eligible": ("eligible", declared, PACKAGE),
        "inside": ("inside", declared, PACKAGE),
        "longer": ("inside", declared * 2, PACKAGE),
        "exact": ("inside", declared, f"{PACKAGE}==3.0.0"),
        "stable": ("with-prerelease", declared, PACKAGE),
        "prerelease": ("only-prerelease", declared, PACKAGE),
    }
    outcomes = {}
    for case, (index, cooldown, pin) in cases.items():
        project = root / "projects" / case
        project.mkdir(parents=True)
        (project / "pyproject.toml").write_text(
            f'[project]\nname = "probe-app"\nversion = "0.1.0"\nrequires-python = ">=3.14"\n'
            f'dependencies = ["{pin}"]\n\n'
            f'[tool.uv]\nexclude-newer = "{cooldown} hours"\n'
            f'[[tool.uv.index]]\nname = "probe"\nurl = "{indexes[index]}"\n',
            encoding="utf-8",
        )
        result = _run([_uv(), "lock", "--offline", "--no-cache"], project)
        lock = project / "uv.lock"
        written = lock.read_text(encoding="utf-8") if lock.is_file() else ""
        outcomes[case] = (result.returncode, f"{result.stdout}{result.stderr}", written)
    return outcomes


def _resolution(resolutions: dict[str, tuple[int, str, str]], case: str) -> str:
    """Return the lock one resolution wrote, refusing a resolution that failed."""
    code, output, written = resolutions[case]
    assert code == 0, output
    assert written, f"{case} wrote no lock"
    return written


def _unquote(value: str) -> str:
    """Return a value as either a workflow or a CUE template states it, without its quotes."""
    return value.strip('"')


def _chosen(text: str) -> str:
    """Return the version one lock records for the fixture's package."""
    matched = re.search(rf'^name = "{re.escape(PACKAGE)}"\nversion = "([^"]+)"', text, re.MULTILINE)
    assert matched is not None, text
    return matched.group(1)


def _wheels(text: str) -> list[str]:
    """Return the wheel file names one lock records for the fixture's package."""
    packages = [item for item in tomllib.loads(text)["package"] if item["name"] == PACKAGE]
    assert len(packages) == 1, text
    return [Path(wheel["path"]).name for wheel in packages[0].get("wheels", [])]


# ============================================================================
# Tests
# ============================================================================


def test_both_resolvers_declare_the_same_cooldown() -> None:
    assert _declared() == _toolchain_cooldown()


def test_the_lock_records_the_declared_cooldown() -> None:
    recorded = _hours(str(_load(LOCK)["options"]["exclude-newer-span"]))

    assert recorded == _declared()


def test_an_eligible_newer_release_is_taken(
    resolutions: dict[str, tuple[int, str, str]],
) -> None:
    text = _resolution(resolutions, "eligible")

    assert _chosen(text) == "2.0.0"


def test_a_release_inside_the_cooldown_waits(
    resolutions: dict[str, tuple[int, str, str]],
) -> None:
    text = _resolution(resolutions, "inside")

    assert _chosen(text) == "2.0.0"
    assert _wheels(text) == ["probe_supply-2.0.0-py3-none-any.whl"]


def test_a_prerelease_does_not_replace_a_stable_release(
    resolutions: dict[str, tuple[int, str, str]],
) -> None:
    text = _resolution(resolutions, "stable")

    assert _chosen(text) == "2.0.0"
    assert _wheels(text) == ["probe_supply-2.0.0-py3-none-any.whl"]
    # The clause must not read as an exclusion: with no eligible stable release, the
    # pre-release is what the resolver takes.
    assert _chosen(_resolution(resolutions, "prerelease")) == "2.5.0rc1"


def test_an_exact_version_inside_the_cooldown_is_refused(
    resolutions: dict[str, tuple[int, str, str]],
) -> None:
    code, output, written = resolutions["exact"]

    assert code != 0
    assert not written
    assert "exclude-newer" in output
    assert "3.0.0" in output


def test_a_longer_local_cooldown_wins(
    resolutions: dict[str, tuple[int, str, str]],
) -> None:
    text = _resolution(resolutions, "longer")

    assert _chosen(text) == "1.0.0"


def test_the_lock_holds_no_file_inside_its_cooldown() -> None:
    """Check uv's rule, counting back from the commit that last wrote the lock.

    That moment can be later than the resolution, which widens the window: the check can pass
    where the resolver failed, and never fails where the resolver held.
    """
    moment = _git("log", "-1", "--format=%cI", "--", "uv.lock").strip()
    assert moment, "git records no commit for uv.lock; the lock's moment is unknown"
    cutoff = dt.datetime.fromisoformat(moment) - dt.timedelta(hours=_declared())
    newest, name, undated = None, "", []
    for package in _load(LOCK)["package"]:
        files = ([package["sdist"]] if "sdist" in package else []) + package.get("wheels", [])
        for entry in files:
            stamp = entry.get("upload-time")
            if stamp is None:
                if "registry" in (package.get("source") or {}):
                    undated.append(str(package["name"]))
                continue
            published = dt.datetime.fromisoformat(str(stamp))
            if newest is None or published > newest:
                newest, name = published, f"{package['name']} {package['version']}"

    assert undated == [], f"locked files with no stated time: {sorted(set(undated))}"
    assert newest is not None, (
        "the lock records no upload time; it was not written by this resolver"
    )
    assert newest <= cutoff, f"{name} was published at {newest}, after the lock's cutoff {cutoff}"


def test_every_tool_pin_is_the_version_the_lock_resolved() -> None:
    declared = _load(TOOLCHAIN)["tools"]
    locked = {
        str(tool): [str(entry["version"]) for entry in entries]
        for tool, entries in _load(TOOLCHAIN_LOCK)["tools"].items()
    }
    assert declared
    assert locked
    unbound = {
        str(tool): versions
        for tool, versions in declared.items()
        if (versions if isinstance(versions, list) else [versions]) != locked.get(str(tool))
    }

    assert unbound == {}


def test_the_action_pins_match_the_template_the_projection_compiles_from() -> None:
    common = str(_load(PROJECTION)["compiler"]["common"])
    mise = shutil.which("mise")
    assert mise is not None, "mise is not on PATH; it reports where the product is installed"
    product = _run([mise, "where", "github:HengYangDS/ethos"], ROOT)
    assert product.returncode == 0, f"the product is not installed: {product.stderr.strip()}"
    resources = sorted(Path(product.stdout.strip()).glob(RESOURCES))
    assert len(resources) == 1, f"the product holds {len(resources)} resource trees"
    template = resources[0] / common
    assert template.is_file(), f"{common} is not in {resources[0]}"
    expected = [_unquote(value) for value in USES.findall(template.read_text(encoding="utf-8"))]
    workflow = [_unquote(value) for value in USES.findall(WORKFLOW.read_text(encoding="utf-8"))]

    assert workflow, "the generated workflow names no action"
    assert workflow == expected


def test_every_tracked_pipeline_file_is_generated() -> None:
    """A pipeline file the projection did not write would carry its own action pins."""
    generated = sorted(path.relative_to(ROOT).as_posix() for path in PIPELINES)
    tracked = sorted(
        relative
        for relative in _git("ls-files", "-z").split("\0")
        if relative.endswith((".yml", ".yaml"))
        and (relative.startswith(".github/workflows/") or relative in generated)
    )
    workflow = [_unquote(value) for value in USES.findall(WORKFLOW.read_text(encoding="utf-8"))]

    assert [value for value in workflow if not COMMIT_PINNED.match(value)] == []
    assert tracked == generated
