"""Tests for core mapping payload coercion helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from tests._factories import is_declaration_only_module
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_mapping_payload_copies_mappings_and_rejects_other_input() -> None:
    source = {"name": " demo ", 7: "seven"}

    payload = mapping_payload(source)

    assert payload == {"name": " demo ", "7": "seven"}
    assert payload is not source
    assert mapping_payload(["not", "mapping"]) == {}
    assert mapping_payload(None) == {}


def test_mapping_list_keeps_mapping_rows_of_lists_and_tuples() -> None:
    assert mapping_list([{"name": " a "}, {}, ("ignored",)]) == [{"name": " a "}, {}]
    assert mapping_list(({"name": "b"}, "ignored")) == [{"name": "b"}]
    assert mapping_list({"name": "not a row list"}) == []


def _module_name(root: Path, path: Path) -> str:
    parts = path.relative_to(root).parts
    if parts[0] == "packages" and "src" in parts:
        parts = parts[parts.index("src") + 1 :]
    elif parts[0] != "tests":
        parts = parts[-1:]
    stem = parts[-1].removesuffix(".py")
    return ".".join(parts[:-1] + (() if stem == "__init__" else (stem,)))


def _imported_modules(root: Path, path: Path, prefix: str) -> list[tuple[int, str]]:
    """Return each module a file imports by its absolute name, with its line number."""
    current = _module_name(root, path)
    is_package = path.name == "__init__.py"
    found: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                package = current if is_package else current.rpartition(".")[0]
                parts = package.split(".") if package else []
                if node.level > 1:
                    parts = parts[: -(node.level - 1)]
                base = ".".join(parts)
                module = f"{base}.{module}" if module else base
            if module:
                found.append((node.lineno, module))
            if module and module != prefix and not module.startswith(f"{prefix}."):
                found.extend(
                    (node.lineno, f"{module}.{alias.name}")
                    for alias in node.names
                    if alias.name != "*"
                )
    return found


def test_projection_package_is_closed_over_its_files_and_importers() -> None:
    root = repository_root()
    package_dir = root / "packages/di-effect-core/src/di_effect_core/normalize/projection"
    allowed_module = "di_effect_core.normalize.projection.mapping"
    prefix = "di_effect_core.normalize.projection"
    files = sorted(
        path.relative_to(package_dir).as_posix()
        for path in package_dir.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    offenders = []
    allowed_targets = set()
    this_file = Path(__file__).resolve()
    for base in ("packages", "tests"):
        for path in root.joinpath(base).rglob("*.py"):
            if path.resolve() == this_file or "__pycache__" in path.parts:
                continue
            for lineno, target in _imported_modules(root, path, prefix):
                if target != prefix and not target.startswith(f"{prefix}."):
                    continue
                if target == allowed_module:
                    allowed_targets.add(target)
                else:
                    offenders.append(f"{path.relative_to(root).as_posix()}:{lineno}: {target}")

    assert files == ["__init__.py", "mapping.py"]
    assert is_declaration_only_module(package_dir / "__init__.py")
    assert offenders == []
    assert allowed_targets == {allowed_module}
