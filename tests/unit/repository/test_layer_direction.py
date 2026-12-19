"""Tests that the declared layer direction holds, and that its checks fail when broken."""

# ============================================================================
# Imports
# ============================================================================

import ast
import importlib.metadata
import re
import sys
import tomllib
from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repository_root()
CONTRACT = ROOT / ".config" / "checks" / "import-linter" / "import-linter.toml"
PACKAGES = ROOT / "packages"
DECISIONS = ROOT / "docs" / "decisions"
# Where a governed surface lives: the packages, the scripts under tools, and the examples.
SURFACES = ("packages/*/src/**/*.py", "examples/**/*.py", "tools/**/*.py")
# The five semantic layers of DR-0002, most dependent first, as the core subpackages holding them.
CORE_LAYERS = (
    ("di_effect_core.injector",),
    ("di_effect_core.registry", "di_effect_core.scope"),
    ("di_effect_core.computation",),
    ("di_effect_core.effect",),
    ("di_effect_core.result",),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _contracts() -> dict[str, dict[str, object]]:
    """Return the declared import contracts by id."""
    data = tomllib.loads(CONTRACT.read_text(encoding="utf-8"))
    return {str(contract["id"]): contract for contract in data["tool"]["importlinter"]["contracts"]}


def _layers(contract: dict[str, object]) -> list[tuple[str, ...]]:
    """Return each declared layer as the package names it holds; ``|`` and ``:`` join one layer."""
    lines = contract["layers"]
    assert isinstance(lines, list)
    return [
        tuple(name.strip() for name in re.split(r"[|:]", str(line)) if name.strip())
        for line in lines
    ]


def _index(layers: list[tuple[str, ...]]) -> dict[str, int]:
    """Return each declared package's layer number, the most dependent first."""
    return {name: number for number, layer in enumerate(layers) for name in layer}


def _is_type_checking(test: ast.expr) -> bool:
    """Tell whether a condition is the ``TYPE_CHECKING`` guard the contracts exclude."""
    return ast.unparse(test) in {"TYPE_CHECKING", "typing.TYPE_CHECKING"}


def _guarded(tree: ast.Module) -> set[int]:
    """Return the nodes inside a ``TYPE_CHECKING`` block, leaving its ``else`` branch visible."""
    return {
        id(inner)
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and _is_type_checking(node.test)
        for statement in node.body
        for inner in ast.walk(statement)
    }


def _imported_roots(path: Path) -> set[str]:
    """Return the import roots of one module, leaving out the imports under ``TYPE_CHECKING``."""
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    guarded = _guarded(tree)
    roots: set[str] = set()
    for node in ast.walk(tree):
        if id(node) in guarded:
            continue
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def _package_sources(packages: Path) -> dict[str, Path]:
    """Return each package's import root from its manifest name and its ``src`` directory."""
    sources: dict[str, Path] = {}
    for manifest in sorted(packages.glob("*/pyproject.toml")):
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
        root = str(data["project"]["name"]).replace("-", "_")
        source = manifest.parent / "src"
        assert (source / root).is_dir(), manifest
        sources[root] = source
    return sources


def _edges(sources: dict[str, Path], layers: list[tuple[str, ...]]) -> list[tuple[str, str, str]]:
    """Return every import between declared packages that the layers do not allow."""
    index = _index(layers)
    found: list[tuple[str, str, str]] = []
    for package, source in sorted(sources.items()):
        for path in sorted(source.rglob("*.py")):
            for imported in sorted(_imported_roots(path)):
                if package not in index or imported not in index or imported == package:
                    continue
                if index[imported] <= index[package]:
                    found.append(
                        (str(path.relative_to(source.parent.parent.parent)), package, imported)
                    )
    return found


def _workspace_roots() -> set[str]:
    """Return the import roots of the workspace packages."""
    return set(_package_sources(PACKAGES))


def _readme_import_roots(text: str) -> set[str]:
    """Return every import root named by the README's Python import lines."""
    roots: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("from "):
            roots.add(line.split()[1].split(".")[0])
        elif line.startswith("import "):
            for item in line.removeprefix("import ").split(","):
                name = item.strip().split(" as ")[0].split(".")[0]
                if name.isidentifier():
                    roots.add(name)
        else:
            for match in re.finditer(r"import_module\(\s*['\"]([A-Za-z_]\w*)", line):
                roots.add(match.group(1))
    return roots


def _disallowed_roots(path: Path, allowed: set[str]) -> list[str]:
    """Return the internal import roots of one module that are not workspace packages."""
    return sorted(
        root
        for root in _imported_roots(path)
        if root.startswith("di_effect_") and root not in allowed
    )


def _module_name(path: Path) -> str:
    """Return the dotted module name of a file under one of the scanned surfaces."""
    parts = path.relative_to(ROOT).parts
    if parts[0] == "packages":
        parts = parts[parts.index("src") + 1 :]
    stem = parts[-1].removesuffix(".py")
    return ".".join(parts[:-1] + (() if stem == "__init__" else (stem,)))


def _modules() -> dict[str, Path]:
    """Return every scanned module by its dotted name."""
    return {_module_name(path): path for pattern in SURFACES for path in sorted(ROOT.glob(pattern))}


def _importers(modules: dict[str, Path]) -> dict[tuple[str, str], set[str]]:
    """Return the modules that import each (module, name) pair."""
    found: dict[tuple[str, str], set[str]] = {}
    for name, path in modules.items():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                for alias in node.names:
                    found.setdefault((node.module, alias.name), set()).add(name)
    return found


def _forwarding(path: Path) -> dict[str, str]:
    """Return the functions of one module that only forward their parameters to another module."""
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    imported = {
        (alias.asname or alias.name): str(node.module)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0
        for alias in node.names
    }
    local = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    found: dict[str, str] = {}
    for name, node in local.items():
        target = _authority(node, imported, local, seen=frozenset())
        if target is not None:
            found[name] = target
    return found


def _authority(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    imported: dict[str, str],
    local: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
    seen: frozenset[str],
) -> str | None:
    """Return the authority a wrapper chain ends at, or None when the chain is not one."""
    body = [stmt for stmt in node.body if not _is_docstring(stmt)]
    if len(body) != 1 or not isinstance(body[0], ast.Return) or body[0].value is None:
        return None
    value = body[0].value
    if isinstance(value, ast.Await):
        value = value.value
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)):
        return None
    if not _forwards(node, value):
        return None
    callee = value.func.id
    if callee in imported:
        return f"{imported[callee]}.{callee}"
    if callee in local and callee not in seen:
        return _authority(local[callee], imported, local, seen | {callee})
    return None


def _is_docstring(stmt: ast.stmt) -> bool:
    """Tell whether one statement is a module or function docstring."""
    return isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)


def _forwards(node: ast.FunctionDef | ast.AsyncFunctionDef, call: ast.Call) -> bool:
    """Tell whether a call passes exactly the function's own parameters, in their order."""
    expected = [arg.arg for arg in node.args.posonlyargs + node.args.args]
    if node.args.vararg is not None:
        expected.append("*" + node.args.vararg.arg)
    if node.args.kwarg is not None:
        expected.append("**" + node.args.kwarg.arg)
    passed: list[str] = []
    for argument in call.args:
        if isinstance(argument, ast.Name):
            passed.append(argument.id)
        elif isinstance(argument, ast.Starred) and isinstance(argument.value, ast.Name):
            passed.append("*" + argument.value.id)
        else:
            return False
    for keyword in call.keywords:
        if keyword.arg is None and isinstance(keyword.value, ast.Name):
            passed.append("**" + keyword.value.id)
        elif keyword.arg is not None and keyword.arg in expected:
            passed.append(keyword.arg)
        else:
            return False
    return passed == expected


def _shared_forwarding() -> dict[str, str]:
    """Return every forwarding wrapper another module imports, by its path and authority."""
    modules = _modules()
    importers = _importers(modules)
    found: dict[str, str] = {}
    for name, path in sorted(modules.items()):
        for function, target in _forwarding(path).items():
            if importers.get((name, function), set()) - {name}:
                found[f"{path.relative_to(ROOT)}::{function}"] = target
    return found


def _allowlisted() -> dict[str, str]:
    """Return each forwarding shape the contract keeps, by its repository path and target."""
    data = tomllib.loads(CONTRACT.read_text(encoding="utf-8"))
    entries = data["tool"]["layer_direction"]["forwarding"]
    for entry in entries.values():
        assert entry.get("reason"), f"{entry} names no reason"
    return {name: str(entry["target"]) for name, entry in entries.items()}


def _declared(manifest: Path) -> set[str]:
    """Return the distributions a package's manifest declares directly."""
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    names = {re.match(r"[A-Za-z0-9._-]+", item) for item in data["project"].get("dependencies", [])}
    return {match.group(0).lower().replace("_", "-") for match in names if match is not None}


def _providers() -> dict[str, set[str]]:
    """Return the distributions that provide each import root in this interpreter."""
    found: dict[str, set[str]] = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata["Name"]
        if not name:
            continue
        for file in distribution.files or ():
            root = file.parts[0] if file.parts else ""
            root = root.removesuffix(".py")
            if root.isidentifier():
                found.setdefault(root, set()).add(name.lower().replace("_", "-"))
    return found


# ============================================================================
# Tests
# ============================================================================


def test_the_declared_packages_import_downward_only() -> None:
    sources = _package_sources(PACKAGES)
    layers = _layers(_contracts()["product-layers"])

    assert sorted(set(_index(layers)) ^ set(sources)) == [], "a package is missing from the layers"
    assert _edges(sources, layers) == []


def test_an_undeclared_package_import_fails(tmp_path: Path) -> None:
    higher = tmp_path / "packages" / "alpha" / "src" / "di_effect_alpha"
    lower = tmp_path / "packages" / "beta" / "src" / "di_effect_beta"
    higher.mkdir(parents=True)
    lower.mkdir(parents=True)
    (lower / "core.py").write_text("import di_effect_alpha\n", encoding="utf-8")
    layers = [("di_effect_alpha",), ("di_effect_beta",)]

    edges = _edges({"di_effect_alpha": higher.parent, "di_effect_beta": lower.parent}, layers)

    assert [(package, imported) for _, package, imported in edges] == [
        ("di_effect_beta", "di_effect_alpha")
    ]
    report = " ".join(edges[0])
    assert "di_effect_beta" in report
    assert "di_effect_alpha" in report


def test_the_core_layers_are_the_five_of_dr_0002() -> None:
    declared = _layers(_contracts()["core-layers"])
    record = next(DECISIONS.glob("dr-0002-*.md")).read_text(encoding="utf-8")

    assert tuple(declared) == CORE_LAYERS
    assert [number for number in range(5) if not re.search(rf"Layers? {number}\b", record)] == []


def test_every_internal_import_root_is_a_workspace_package() -> None:
    allowed = _workspace_roots()
    named = {
        str(path.relative_to(ROOT)): _disallowed_roots(path, allowed)
        for pattern in SURFACES
        for path in sorted(ROOT.glob(pattern))
    }
    readme = {
        str(path.relative_to(ROOT)): sorted(
            root
            for root in _readme_import_roots(path.read_text(encoding="utf-8"))
            if root.startswith("di_effect_") and root not in allowed
        )
        for path in sorted(ROOT.glob("**/README.md"))
        if "build" not in path.parts and ".venv" not in path.parts
    }

    assert allowed == {
        "di_effect_adapters",
        "di_effect_cli",
        "di_effect_core",
        "di_effect_data",
        "di_effect_governance",
        "di_effect_observability",
        "di_effect_orchestration",
        "di_effect_stdlib",
        "di_effect_test",
    }
    assert {path: roots for path, roots in named.items() if roots} == {}
    assert {path: roots for path, roots in readme.items() if roots} == {}


def test_an_import_root_outside_the_workspace_packages_fails(tmp_path: Path) -> None:
    module = tmp_path / "di_effect_alpha" / "core.py"
    module.parent.mkdir(parents=True)
    module.write_text("import di_effect_unknown\nimport attrs\n", encoding="utf-8")

    assert _disallowed_roots(module, _workspace_roots()) == ["di_effect_unknown"]


def test_a_forwarding_wrapper_is_reported() -> None:
    allowed = _allowlisted()
    shared = _shared_forwarding()

    assert shared == allowed


def test_a_wrapper_chain_resolves_to_one_authority(tmp_path: Path) -> None:
    module = tmp_path / "chain.py"
    module.write_text(
        "from di_effect_core.runtime.maps.backend import build\n\n"
        "def first(a):\n    return second(a)\n\n"
        "def second(a):\n    return build(a)\n",
        encoding="utf-8",
    )
    modules = _modules()
    missing = []
    for entry, target in sorted(_allowlisted().items()):
        owner, _, function = target.rpartition(".")
        path = modules.get(owner)
        defined = (
            path is not None
            and any(
                isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)
                and node.name == function
                for node in ast.parse(path.read_text(encoding="utf-8")).body
            )
            if path is not None
            else False
        )
        if not defined:
            missing.append((entry, target))

    found = _forwarding(module)

    assert found == {
        "first": "di_effect_core.runtime.maps.backend.build",
        "second": "di_effect_core.runtime.maps.backend.build",
    }
    assert len(set(found.values())) == 1, "the chain resolves to more than one authority"
    assert missing == [], "an allowlisted entry names an authority the tree does not define"


def test_every_static_third_party_root_is_declared() -> None:
    providers = _providers()
    undeclared = []
    for package, source in sorted(_package_sources(PACKAGES).items()):
        declared = _declared(source.parent / "pyproject.toml")
        for path in sorted(source.rglob("*.py")):
            for root in sorted(_imported_roots(path)):
                if root in sys.stdlib_module_names or root.startswith("di_effect_"):
                    continue
                if not providers.get(root, set()) & declared:
                    undeclared.append((package, root, str(path.relative_to(ROOT))))

    assert undeclared == []
