"""Tests that each package loads its optional vendor SDKs by name, from distributions it declares."""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
import sys
import tomllib
from collections.abc import Iterator
from collections.abc import Mapping
from pathlib import Path

from di_effect_core.optional.catalog import ecosystem_package_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

PACKAGES = repository_root() / "packages"
LOADERS = frozenset({"import_sdk", "import_module", "__import__", "find_spec"})

# ============================================================================
# Private Helpers
# ============================================================================


def _distribution(requirement: str) -> str:
    """Return the normalized distribution name of a requirement or of an import root."""
    match = re.match(r"[A-Za-z0-9._-]+", requirement)
    assert match is not None, requirement
    return re.sub(r"[-_.]+", "-", match.group(0)).lower()


def _packages() -> list[Path]:
    return sorted(path.parent for path in PACKAGES.glob("*/pyproject.toml"))


def _project(package: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Return what one package may import: itself with its base dependencies, and its extras."""
    project = tomllib.loads((package / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    base = frozenset({_distribution(project["name"])}).union(
        _distribution(entry) for entry in project.get("dependencies", ())
    )
    extras = frozenset(
        _distribution(entry)
        for entries in project.get("optional-dependencies", {}).values()
        for entry in entries
    )
    return base, extras


def _vendors() -> frozenset[str]:
    """Return every third-party distribution that a package declares as an extra."""
    extras = frozenset().union(*(_project(package)[1] for package in _packages()))
    return frozenset(name for name in extras if not name.startswith("di-effect-"))


def _catalog() -> dict[str, frozenset[str]]:
    """Return the distributions of each import path that the package catalog records."""
    paths: dict[str, set[str]] = {}
    for package_id in ecosystem_package_ids():
        record = ecosystem_package_record(package_id)
        paths.setdefault(record.import_path, set()).add(_distribution(record.distribution))
    return {path: frozenset(names) for path, names in paths.items()}


def _distributions_of(module: str, catalog: Mapping[str, frozenset[str]]) -> frozenset[str]:
    """Return the distributions of a module: the catalog's longest import path above it, else every
    record under its root, else the distribution named as its root."""
    parts = module.split(".")
    for end in range(len(parts), 0, -1):
        names = catalog.get(".".join(parts[:end]))
        if names:
            return names
    root = parts[0]
    under_root = [names for path, names in catalog.items() if path.split(".", 1)[0] == root]
    return frozenset().union(*under_root) or frozenset({_distribution(root)})


def _modules(package: Path) -> Iterator[tuple[Path, ast.Module]]:
    for path in sorted((package / "src").rglob("*.py")):
        yield path, ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _is_type_checking(node: ast.If) -> bool:
    test = node.test
    name = test.attr if isinstance(test, ast.Attribute) else getattr(test, "id", "")
    return name == "TYPE_CHECKING"


def _runtime_nodes(node: ast.AST) -> Iterator[ast.AST]:
    """Walk a tree, leaving out the body of every `if TYPE_CHECKING:` block."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.If) and _is_type_checking(child):
            for branch in child.orelse:
                yield branch
                yield from _runtime_nodes(branch)
            continue
        yield child
        yield from _runtime_nodes(child)


def _static_imports(tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Yield the line and the module of every absolute import statement that runs."""
    for node in _runtime_nodes(tree):
        if isinstance(node, ast.Import):
            yield from ((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.lineno, node.module


def _named_loads(tree: ast.Module) -> Iterator[tuple[int, str]]:
    """Yield the line and the name of every call that loads a module by a literal name."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        function = node.func
        name = function.attr if isinstance(function, ast.Attribute) else getattr(function, "id", "")
        first = node.args[0]
        if name in LOADERS and isinstance(first, ast.Constant) and isinstance(first.value, str):
            yield node.lineno, first.value


def _where(path: Path, line: int) -> str:
    return f"{path.relative_to(repository_root())}:{line}"


# ============================================================================
# Tests
# ============================================================================


def test_every_optional_vendor_distribution_has_a_catalog_record() -> None:
    recorded = frozenset().union(*_catalog().values())

    assert sorted(_vendors() - recorded) == []


def test_no_module_imports_an_optional_vendor_sdk_with_an_import_statement() -> None:
    catalog, vendors = _catalog(), _vendors()
    failures = []
    for package in _packages():
        base = _project(package)[0]
        for path, tree in _modules(package):
            for line, module in _static_imports(tree):
                names = _distributions_of(module, catalog)
                if names & vendors and not names & base:
                    failures.append(f"{_where(path, line)} imports {module}")

    assert failures == []


def test_every_module_loaded_by_name_belongs_to_a_declared_distribution() -> None:
    catalog = _catalog()
    failures = []
    for package in _packages():
        declared = frozenset().union(*_project(package))
        for path, tree in _modules(package):
            for line, module in _named_loads(tree):
                if module.split(".", 1)[0] in sys.stdlib_module_names:
                    continue
                if not _distributions_of(module, catalog) & declared:
                    failures.append(f"{_where(path, line)} loads {module}")

    assert failures == []
