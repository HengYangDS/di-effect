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


def test_projection_package_is_closed_over_its_files_and_importers() -> None:
    root = repository_root()
    package_dir = root / "packages/di-effect-core/src/di_effect_core/normalize/projection"
    allowed_module = "di_effect_core.normalize.projection.mapping"
    prefix = "di_effect_core.normalize.projection"
    files = sorted(path.name for path in package_dir.iterdir() if path.is_file())
    offenders = []
    allowed_targets = set()
    this_file = Path(__file__).resolve()
    for base in ("packages", "tests"):
        for path in root.joinpath(base).rglob("*.py"):
            if path.resolve() == this_file:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    targets = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    targets = [node.module]
                else:
                    continue
                for target in targets:
                    if target != prefix and not target.startswith(f"{prefix}."):
                        continue
                    if target == allowed_module:
                        allowed_targets.add(target)
                    else:
                        offenders.append(
                            f"{path.relative_to(root).as_posix()}:{node.lineno}: {target}"
                        )

    assert files == ["__init__.py", "mapping.py"]
    assert is_declaration_only_module(package_dir / "__init__.py")
    assert offenders == []
    assert allowed_targets == {allowed_module}
