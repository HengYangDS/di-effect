"""Tests that each package keeps its own shape: manifests, roots, prefixes and installation."""

# ============================================================================
# Imports
# ============================================================================

import ast
import collections
import email
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tomllib
import zipfile
from importlib import metadata
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
PACKAGES = ROOT / "packages"
MANIFESTS = sorted(PACKAGES.glob("*/pyproject.toml"))
ROOT_MANIFEST = ROOT / "pyproject.toml"
CHANGELOG = ROOT / "CHANGELOG.md"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
PYTHON_RANGE = SpecifierSet(">=3.14,<3.15")
# Every surface whose imports the public import contract covers, and the documents whose Python
# blocks are examples a reader copies.
SURFACES = (
    "*.py",
    "packages/*/src/**/*.py",
    "tests/**/*.py",
    "examples/**/*.py",
    "tools/**/*.py",
    "resources/**/*.py",
)
DOCUMENTS = ("docs/**/*.md", "*.md", "examples/**/*.md", "packages/*/README.md")
FENCE = re.compile(r"```python\n(.*?)```", re.DOTALL)
TIMEOUT = 90
# The prefix-family modules that predate the namespace rule, with why each stays and what removes
# it. The rule is a ratchet for code added or touched, which is how the archived Change that
# introduced it scoped it; a family absent from this table fails the check below.
PREFIX_FAMILIES = {
    ("di_effect_core/runtime/fingerprints", "filesystem"): {
        "members": ("filesystem_content", "filesystem_paths", "filesystem_stats"),
        "reason": "one concept split by what it reads from the file system, imported by the "
        "package and by two other packages' modules",
        "removal": "the concept is next migrated, moving its callers: to filesystem/content.py, "
        "filesystem/paths.py and filesystem/stats.py",
    },
    ("di_effect_data/artifacts", "data"): {
        "members": ("data_api_contract", "data_asset"),
        "reason": "two independent artifacts whose shared word names their subject, not a "
        "concept they form together",
        "removal": "when either artifact's subject moves under the concept it belongs to, the "
        "pair is renamed apart",
    },
    ("di_effect_data/platform", "target"): {
        "members": ("target_architecture", "target_topology_boundary"),
        "reason": "one selected target and the readiness record derived from it, which imports "
        "the architecture module",
        "removal": "the pair is next migrated, together: to target/architecture.py and "
        "target/topology_boundary.py",
    },
}

# ============================================================================
# Private Helpers
# ============================================================================


def _project(manifest: Path) -> dict[str, object]:
    """Return one manifest's project table."""
    parsed = tomllib.loads(manifest.read_text(encoding="utf-8"))
    project = parsed["project"]
    assert isinstance(project, dict)
    return project


def _groups(manifest: Path) -> dict[str, list[str]]:
    """Return each dependency list of one manifest: project, extras, groups and build requires."""
    parsed = tomllib.loads(manifest.read_text(encoding="utf-8"))
    project = _project(manifest)
    extras = project.get("optional-dependencies") or {}
    assert isinstance(extras, dict)
    base = project.get("dependencies", [])
    assert isinstance(base, list)
    groups = parsed.get("dependency-groups") or {}
    assert isinstance(groups, dict)
    build_system = parsed.get("build-system") or {}
    assert isinstance(build_system, dict)
    build = build_system.get("requires", [])
    assert isinstance(build, list)
    return (
        {"dependencies": base}
        | {f"optional-dependencies.{name}": list(entries) for name, entries in extras.items()}
        | {f"dependency-groups.{name}": list(entries) for name, entries in groups.items()}
        | {"build-system.requires": list(build)}
    )


def _key(requirement: Requirement) -> tuple[str, str, str, str]:
    """Return what makes two entries the same requirement: name, specifier, extras and marker."""
    return (
        canonicalize_name(requirement.name),
        str(requirement.specifier),
        str(tuple(sorted(requirement.extras))),
        str(requirement.marker or ""),
    )


def _repeated(entries: list[str]) -> list[str]:
    """Return the entries that repeat one requirement key within their own list."""
    requirements = [Requirement(entry) for entry in entries]
    counts = collections.Counter(_key(requirement) for requirement in requirements)
    return sorted(str(requirement) for requirement in requirements if counts[_key(requirement)] > 1)


def _is_docstring(statement: ast.stmt) -> bool:
    """Tell whether one statement is a module docstring: a bare string literal."""
    return (
        isinstance(statement, ast.Expr)
        and isinstance(statement.value, ast.Constant)
        and isinstance(statement.value.value, str)
    )


def _module_roots() -> dict[str, Path]:
    """Return every package directory of the tree that holds an `__init__.py`, by module name."""
    roots: dict[str, Path] = {}
    for init in ROOT.glob("packages/*/src/**/__init__.py"):
        parts = init.parent.relative_to(ROOT).parts
        roots[".".join(parts[parts.index("src") + 1 :])] = init.parent
    return roots


def _root_symbol_imports(tree: ast.Module, roots: dict[str, Path], where: str) -> list[str]:
    """Return every import of a name from a package root that defines no such module."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level or node.module not in roots:
            continue
        directory = roots[node.module]
        for alias in node.names:
            defined = (directory / f"{alias.name}.py").exists() or (directory / alias.name).is_dir()
            if alias.name == "*" or not defined:
                found.append(f"{where}:{node.lineno} imports {alias.name} from {node.module}")
    return found


def _python_blocks(text: str) -> list[str]:
    """Return the Python blocks of a Markdown document."""
    return FENCE.findall(text)


def _prefix_stems(source: Path, base: Path) -> dict[tuple[str, str], set[str]]:
    """Return every non-private module under ``source`` by its directory and the prefix before its
    first underscore; the directory is relative to ``base``. A single module is kept, so that the
    check can see a declared family collapse as well as grow."""
    stems: dict[tuple[str, str], set[str]] = {}
    for path in sorted(source.glob("**/*.py")):
        stem = path.stem
        if stem == "__init__" or "_" not in stem or stem.startswith("_"):
            continue
        key = (str(path.parent.relative_to(base)), stem.split("_", 1)[0])
        stems.setdefault(key, set()).add(stem)
    return stems


def _prefix_families(source: Path, base: Path) -> dict[tuple[str, str], frozenset[str]]:
    """Return the families of ``source``: the keys whose prefix more than one module shares."""
    return {
        key: frozenset(names)
        for key, names in _prefix_stems(source, base).items()
        if len(names) > 1
    }


def _undeclared(
    found: dict[tuple[str, str], frozenset[str]], declared: dict[tuple[str, str], dict]
) -> list[str]:
    """Return each family the declaration does not admit, and each whose members differ."""
    reported = [f"{directory}: {prefix}" for directory, prefix in sorted(found.keys() - declared)]
    reported += [
        f"{key[0]}: {key[1]} holds {sorted(found[key])}"
        for key in sorted(found.keys() & declared.keys())
        if found[key] != frozenset(declared[key]["members"])
    ]
    return reported


def _workspace_distributions() -> set[str]:
    """Return every workspace package's distribution name."""
    return {canonicalize_name(name) for name in _package_names()}


def _package_names() -> list[str]:
    """Return every package's distribution name, in manifest order."""
    return [str(_project(manifest)["name"]) for manifest in MANIFESTS]


def _run(
    command: list[str], cwd: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run one command and return its result without raising on a non-zero exit."""
    return subprocess.run(
        command, check=False, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT, env=env
    )


def _isolated_environment() -> dict[str, str]:
    """Return the environment for a child process that must not see the test run's own venv."""
    return {
        key: value
        for key, value in os.environ.items()
        if key not in {"VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT", "PYTHONHOME", "PYTHONPATH"}
    }


def _uv() -> str:
    """Return the uv the repository's lock file names, or fail naming it.

    The toolchain installs uv, and the proof runs pytest with the toolchain's own directories
    on PATH.
    """
    found = shutil.which("uv")
    assert found is not None, "uv is not on PATH; it installs a package alone"
    return found


def _import_script(module: str) -> str:
    """Return a script that imports every module under one package root and reports failures.

    The interpreter runs isolated, so it sees only its own environment; the site-packages of the
    environment that runs the test is appended last, after the package under test.
    """
    return (
        "import importlib, json, pkgutil, sys\n"
        "sys.path.append(sys.argv[1])\n"
        f"package = importlib.import_module({module!r})\n"
        "walked = pkgutil.walk_packages(package.__path__, package.__name__ + '.')\n"
        "names = [holder.name for holder in walked]\n"
        "failed = []\n"
        "for name in names:\n"
        "    try:\n"
        "        importlib.import_module(name)\n"
        "    except Exception as error:\n"
        "        failed.append(name + ': ' + type(error).__name__)\n"
        "print(json.dumps({'modules': len(names), 'failed': failed}))\n"
        "raise SystemExit(1 if failed else 0)\n"
    )


_ARRIVAL_SCRIPT = (
    "import json, sys, sysconfig, importlib.metadata as metadata\n"
    "own = sysconfig.get_paths()['purelib']\n"
    "from_directories = 0\n"
    "internal = 0\n"
    "for row in metadata.distributions(path=[own]):\n"
    "    text = row.read_text('direct_url.json')\n"
    "    if text and json.loads(text).get('url', '').startswith('file:'):\n"
    "        from_directories += 1\n"
    "    if row.metadata['Name'].lower().startswith('di-effect'):\n"
    "        internal += 1\n"
    "print(json.dumps({'from_directories': from_directories, 'internal': internal}))\n"
    "raise SystemExit(0)\n"
)

# ============================================================================
# Tests
# ============================================================================


MANIFEST_CASES = [ROOT_MANIFEST, *MANIFESTS]


@pytest.mark.parametrize("manifest", MANIFEST_CASES, ids=lambda path: path.parent.name)
def test_no_manifest_repeats_a_requirement_in_one_list(manifest: Path) -> None:
    groups = _groups(manifest)
    repeated = {group: entries for group, entries in groups.items() if _repeated(entries)}

    assert groups
    assert repeated == {}


def test_distinct_marker_variants_are_not_duplicates() -> None:
    distinct = ["x>=1.0; python_version < '3.14'", "x>=1.0; python_version >= '3.14'"]
    identical = ["x>=1.0", "x>=1.0"]
    hybrid = ["x[y]>=1.0", "x>=1.0"]

    assert _repeated(distinct) == []
    assert _repeated(identical) == ["x>=1.0", "x>=1.0"]
    assert _repeated(hybrid) == []


def test_every_package_init_is_declaration_only() -> None:
    inits = sorted(PACKAGES.glob("*/src/**/__init__.py"))
    failures = []
    for init in inits:
        tree = ast.parse(init.read_text(encoding="utf-8"), filename=str(init))
        statements = [statement for statement in tree.body if not _is_docstring(statement)]
        if statements:
            failures.append(f"{init.relative_to(ROOT)}:{statements[0].lineno}")

    assert len({init.relative_to(PACKAGES).parts[0] for init in inits}) == len(MANIFESTS)
    assert failures == []


def test_no_module_imports_a_symbol_from_a_package_root() -> None:
    roots = _module_roots()
    failures = []
    for pattern in SURFACES:
        for path in sorted(ROOT.glob(pattern)):
            if "__pycache__" in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            failures += _root_symbol_imports(tree, roots, str(path.relative_to(ROOT)))
    for pattern in DOCUMENTS:
        for document in sorted(ROOT.glob(pattern)):
            if "build" in document.parts or ".venv" in document.parts:
                continue
            for block in _python_blocks(document.read_text(encoding="utf-8")):
                try:
                    tree = ast.parse(block)
                except SyntaxError:
                    continue
                failures += _root_symbol_imports(tree, roots, str(document.relative_to(ROOT)))

    assert roots, "the tree holds no package root"
    assert failures == []


def test_declared_prefix_families_are_the_ones_in_the_tree() -> None:
    found: dict[tuple[str, str], frozenset[str]] = {}
    stems: dict[tuple[str, str], set[str]] = {}
    for manifest in MANIFESTS:
        source = manifest.parent / "src"
        found.update(_prefix_families(source, source))
        stems.update(_prefix_stems(source, source))

    assert _undeclared(found, PREFIX_FAMILIES) == []
    # A declared family whose last second module is removed collapses out of the set above, so
    # each declaration is also held to the modules the tree still holds for it.
    assert {
        key: sorted(stems.get(key, set()) ^ set(entry["members"]))
        for key, entry in PREFIX_FAMILIES.items()
        if stems.get(key, set()) != set(entry["members"])
    } == {}
    assert [key for key, entry in PREFIX_FAMILIES.items() if not entry["reason"]] == []
    assert [key for key, entry in PREFIX_FAMILIES.items() if not entry["removal"]] == []


def test_an_undeclared_prefix_family_is_reported(tmp_path: Path) -> None:
    for stem in ("alpha_one", "alpha_two", "_alpha_private"):
        (tmp_path / f"{stem}.py").write_text('"""A module."""\n', encoding="utf-8")
    found = _prefix_families(tmp_path, tmp_path)
    declared = {(".", "alpha"): {"members": ("alpha_one", "alpha_two")}}

    assert found == {(".", "alpha"): frozenset({"alpha_one", "alpha_two"})}
    assert _undeclared(found, {}) == [".: alpha"]
    assert _undeclared(found, declared) == []
    assert _undeclared(found, {(".", "alpha"): {"members": ("alpha_one",)}}) == [
        ".: alpha holds ['alpha_one', 'alpha_two']"
    ]
    (tmp_path / "alpha_two.py").unlink()
    assert _prefix_families(tmp_path, tmp_path) == {}
    assert _prefix_stems(tmp_path, tmp_path) == {(".", "alpha"): {"alpha_one"}}


@pytest.fixture(scope="module")
def wheels(tmp_path_factory: pytest.TempPathFactory) -> dict[str, tuple[Path, frozenset[str]]]:
    """Build every package's wheel from its own metadata, and read each wheel's internal closure.

    `--no-sources` is the point: the workspace maps each internal name to a member directory, so an
    install of a directory would resolve it there and the package's own declarations would never be
    tested. A built wheel carries `di-effect-<name>>=VERSION` like any other requirement, and the
    closure is read from the wheel itself, through `packaging`.
    """
    directory = tmp_path_factory.mktemp("wheels")
    built: dict[str, tuple[Path, frozenset[str]]] = {}
    for manifest in MANIFESTS:
        package = manifest.parent
        result = _run(
            [
                _uv(),
                "build",
                "--quiet",
                "--offline",
                "--no-sources",
                "--wheel",
                "--out-dir",
                str(directory),
                str(package),
            ],
            directory,
            _isolated_environment(),
        )
        assert result.returncode == 0, f"{package.name}: {result.stderr}"
        built[package.name] = _build(directory, package)
    assert len(built) == len(MANIFESTS)
    return built


def _build(directory: Path, package: Path) -> tuple[Path, frozenset[str]]:
    """Return one package's wheel and the internal distributions its own metadata requires."""
    stem = package.name.removeprefix("di-effect-").replace("-", "_")
    wheel = next(directory.glob(f"di_effect_{stem}-*.whl"))
    with zipfile.ZipFile(wheel) as archive:
        name = next(entry for entry in archive.namelist() if entry.endswith(".dist-info/METADATA"))
        fields = email.message_from_bytes(archive.read(name))
    internal = {
        canonicalize_name(requirement.name)
        for requirement in map(Requirement, fields.get_all("Requires-Dist") or ())
        if requirement.name.lower().startswith("di-effect")
        and (requirement.marker is None or requirement.marker.evaluate({"extra": ""}))
    }
    return wheel, frozenset(internal)


@pytest.mark.parametrize("name", _package_names())
def test_a_package_installs_alone_and_imports_its_modules(
    name: str, wheels: dict[str, tuple[Path, frozenset[str]]], tmp_path: Path
) -> None:
    """Install one package's wheel and its declared internal closure; import every module.

    The third-party dependencies come from the environment that runs this test: every one of them
    is a requirement of the workspace's test group, so an import that reaches one proves the
    package declares it. The virtual environment is created from that interpreter, and the test
    appends its site-packages after its own, so the package under test and the internal packages it
    declares resolve from the wheels while nothing else does.
    """
    module = name.replace("-", "_")
    wheel, internal = wheels[name]
    environment = _isolated_environment()
    venv = tmp_path / "venv"
    python = venv / "bin" / "python"

    created = _run(
        [_uv(), "venv", "--quiet", str(venv), "--python", sys.executable], tmp_path, environment
    )
    installed = _run(
        [
            _uv(),
            "pip",
            "install",
            "--quiet",
            "--offline",
            "--no-deps",
            "--find-links",
            str(wheel.parent),
            "--python",
            str(python),
            name,
            *sorted(internal),
        ],
        tmp_path,
        environment,
    )
    here = str(Path(sysconfig.get_paths()["purelib"]).resolve())
    imported = _run(
        [str(python), "-I", "-B", "-c", _import_script(module), here], tmp_path, environment
    )
    arrival = _run([str(python), "-I", "-B", "-c", _ARRIVAL_SCRIPT, here], tmp_path, environment)

    assert created.returncode == 0, created.stderr
    assert installed.returncode == 0, installed.stderr
    assert imported.returncode == 0, imported.stdout + imported.stderr
    assert json.loads(imported.stdout)["failed"] == []
    assert json.loads(imported.stdout)["modules"] > 0
    # The package and its declared closure came from the wheels, and nothing else did.
    assert arrival.returncode == 0, arrival.stderr
    assert json.loads(arrival.stdout) == {"from_directories": 0, "internal": len(internal) + 1}


def test_an_undeclared_import_fails_the_dependency_check(tmp_path: Path) -> None:
    source = tmp_path / "src" / "probe"
    source.mkdir(parents=True)
    (source / "__init__.py").write_text(
        '"""A probe whose import it does not declare."""\n'
        "\n"
        "import attrs\n"
        "\n"
        "VALUE = attrs.__name__\n",
        encoding="utf-8",
    )
    manifest = tmp_path / "pyproject.toml"
    manifest.write_text(
        '[project]\nname = "probe"\nversion = "0.1.0"\nrequires-python = ">=3.14"\n'
        "dependencies = []\n",
        encoding="utf-8",
    )

    # `deptry` belongs to the `check` group, which the `test` group's environment does not carry,
    # so it runs from an environment uv builds for the purpose, offline, from this repository's
    # lock. `--project` keeps that environment the repository's whatever the working directory is.
    environment = _isolated_environment()
    environment["UV_PROJECT_ENVIRONMENT"] = str(tmp_path / "venv")
    result = _run(
        [
            _uv(),
            "run",
            "--frozen",
            "--group",
            "check",
            "--offline",
            "--project",
            str(ROOT),
            "python",
            "-m",
            "deptry",
            str(source),
            "--config",
            str(manifest),
        ],
        tmp_path,
        environment,
    )
    output = result.stdout + result.stderr

    assert result.returncode != 0, output
    assert "'attrs'" in output
    assert "DEP001" in output or "DEP003" in output


def test_every_manifest_declares_the_supported_range() -> None:
    manifests = {
        str(manifest.relative_to(ROOT)): SpecifierSet(str(_project(manifest)["requires-python"]))
        for manifest in [ROOT_MANIFEST, *MANIFESTS]
    }
    built = {
        name: SpecifierSet(str(metadata.metadata(name)["Requires-Python"]))
        for name in _package_names()
    }

    assert manifests == dict.fromkeys(manifests, PYTHON_RANGE)
    assert built == dict.fromkeys(built, PYTHON_RANGE)
    assert PYTHON_RANGE.contains("3.14.10")
    assert not PYTHON_RANGE.contains("3.13.9")
    assert not PYTHON_RANGE.contains("3.15.0")


def test_the_changelog_names_the_released_version() -> None:
    text = CHANGELOG.read_text(encoding="utf-8")
    heading = re.compile(rf"^## \[{re.escape(VERSION)}\] - \d{{4}}-\d{{2}}-\d{{2}}$", re.MULTILINE)

    assert VERSION
    assert heading.search(text), f"CHANGELOG.md states no section for {VERSION}"


def test_internal_distributions_are_workspace_packages() -> None:
    workspace = _workspace_distributions()
    declared = {
        str(manifest.relative_to(ROOT)): {
            canonicalize_name(Requirement(entry).name)
            for entries in _groups(manifest).values()
            for entry in entries
        }
        for manifest in [ROOT_MANIFEST, *MANIFESTS]
    }
    internal = {
        path: sorted(name for name in names if name.startswith("di-effect"))
        for path, names in declared.items()
    }

    assert workspace == {
        "di-effect-adapters",
        "di-effect-cli",
        "di-effect-core",
        "di-effect-data",
        "di-effect-governance",
        "di-effect-observability",
        "di-effect-orchestration",
        "di-effect-stdlib",
        "di-effect-test",
    }
    assert {
        path: sorted(set(names) - workspace)
        for path, names in internal.items()
        if set(names) - workspace
    } == {}
