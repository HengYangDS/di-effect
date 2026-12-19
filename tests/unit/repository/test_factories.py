"""Tests for the shared test helpers in tests/_factories.py."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._factories import imported_modules
from tests._factories import registry_probe_sources

# ============================================================================
# Tests
# ============================================================================


def test_imported_modules_names_a_test_file_below_an_ancestor_src(tmp_path: Path) -> None:
    path = tmp_path / "src" / "repo" / "tests" / "unit" / "test_mod.py"
    path.parent.mkdir(parents=True)
    path.write_text("from .registry import VALUE\n", encoding="utf-8")

    assert imported_modules(path, "other") == [
        (1, "unit.registry"),
        (1, "unit.registry.VALUE"),
    ]


def test_registry_probe_sources_accepts_a_duplicated_star_import(tmp_path: Path) -> None:
    path = tmp_path / "tests" / "test_mod.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "from di_effect_cli.presentation.registry import *\n"
        "from di_effect_cli.presentation.registry import *\n"
        "from di_effect_cli.presentation.dependencies import presentation_optional_dependency\n"
        "\n"
        "presentation_optional_dependency(DEPENDENCY_RICH)\n",
        encoding="utf-8",
    )

    assert registry_probe_sources(path) == {"di_effect_cli.presentation.registry"}


def test_registry_probe_sources_ignores_an_unrelated_attribute_call(tmp_path: Path) -> None:
    path = tmp_path / "tests" / "test_mod.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "import attrs\n"
        "\n"
        'attrs.optional("not a probe")\n'
        'attrs.presentation_optional_dependency("not a probe")\n',
        encoding="utf-8",
    )

    assert registry_probe_sources(path) == set()


def test_registry_probe_sources_reads_a_project_module_attribute_probe(tmp_path: Path) -> None:
    path = tmp_path / "tests" / "test_mod.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "from di_effect_cli.presentation import dependencies\n"
        "from di_effect_cli.presentation import registry\n"
        "\n"
        "dependencies.presentation_optional_dependency(registry.DEPENDENCY_RICH)\n",
        encoding="utf-8",
    )

    assert registry_probe_sources(path) == {"di_effect_cli.presentation.registry"}
