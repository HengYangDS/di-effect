"""Boundary guards for orchestration export helpers."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_SCAN_EXCLUDED_PREFIXES = (
    ".git/",
    ".gitlab-ci-local/",
    ".mypy_cache/",
    ".nox/",
    ".pixi/",
    ".pytest_cache/",
    ".ruff_cache/",
    ".tox/",
    ".venv/",
    "build/",
    "dist/",
    "var/",
    "var/tmp/pytest/",
)

# ============================================================================
# Private Helpers
# ============================================================================


def _is_scan_excluded(relative: str) -> bool:
    """Return whether one path is local runtime/build residue, not repository source."""
    return relative.startswith(_SCAN_EXCLUDED_PREFIXES)


def _iter_repo_source_python_files(root: Path) -> list:
    paths = []

    def _ignore_unreadable_dir(_error: OSError) -> None:
        return None

    for current, dirnames, filenames in os.walk(root, onerror=_ignore_unreadable_dir):
        current_path = Path(current)
        relative_current = _format_relative(current_path, root)
        dirnames[:] = [
            dirname
            for dirname in dirnames
            if not _is_scan_excluded(_join_relative(relative_current, dirname) + "/")
        ]
        for filename in filenames:
            if not filename.endswith(".py"):
                continue
            path = current_path / filename
            relative = _format_relative(path, root)
            if _is_scan_excluded(relative):
                continue
            paths.append(path)
    return sorted(paths)


def _format_relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _join_relative(parent: str, child: str) -> str:
    return child if parent == "." else f"{parent}/{child}"


# ============================================================================
# Tests
# ============================================================================


def test_build_export_payload_is_private_runtime_primitive() -> None:
    root = repository_root()
    needle = "build_export_payload("
    allowed = {
        "packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py",
        "tests/unit/di_effect_orchestration/test_export_contract.py",
        "tests/unit/di_effect_orchestration/test_export_boundaries.py",
        "tests/unit/di_effect_orchestration/test_export_payloads.py",
    }
    offenders = []

    for path in _iter_repo_source_python_files(root):
        relative = path.relative_to(root).as_posix()
        if _is_scan_excluded(relative):
            continue
        if relative in allowed:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        if needle in text:
            offenders.append(relative)

    assert offenders == []


def test_build_provider_export_payload_stays_with_runtime_and_platform_projection_layers() -> None:
    root = repository_root()
    needle = "build_provider_export_payload("
    allowed = {
        "packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py",
        "packages/di-effect-orchestration/src/di_effect_orchestration/platforms/airflow.py",
        "packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py",
        "packages/di-effect-orchestration/src/di_effect_orchestration/platforms/prefect.py",
        "packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dolphinscheduler.py",
        "tests/unit/di_effect_orchestration/test_export_boundaries.py",
        "tests/unit/di_effect_orchestration/test_export_payloads.py",
    }
    offenders = []

    for path in _iter_repo_source_python_files(root):
        relative = path.relative_to(root).as_posix()
        if _is_scan_excluded(relative):
            continue
        if relative in allowed:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        if needle in text:
            offenders.append(relative)

    assert offenders == []


def test_export_helpers_do_not_depend_on_compilation_module() -> None:
    root = repository_root()
    path = (
        root
        / "packages"
        / "di-effect-orchestration"
        / "src"
        / "di_effect_orchestration"
        / "runtime"
        / "export.py"
    )
    text = path.read_text(encoding="utf-8")

    assert "from di_effect_orchestration.runtime.compilation import" not in text


def test_platform_adapters_do_not_import_pipeline_spec() -> None:
    root = repository_root()
    platform_dir = (
        root
        / "packages"
        / "di-effect-orchestration"
        / "src"
        / "di_effect_orchestration"
        / "platforms"
    )
    offenders = []

    for path in sorted(platform_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith(
                ("from di_effect_data.pipeline.spec", "import di_effect_data.pipeline.spec")
            ):
                offenders.append(path.relative_to(root).as_posix())
                break

    assert offenders == []


def test_compiled_source_model_does_not_import_pipeline_spec() -> None:
    root = repository_root()
    path = (
        root
        / "packages"
        / "di-effect-orchestration"
        / "src"
        / "di_effect_orchestration"
        / "runtime"
        / "compiled"
        / "source.py"
    )
    text = path.read_text(encoding="utf-8")

    assert "from di_effect_data.pipeline.spec.core import PipelineSpec" not in text
    assert "from di_effect_data.pipeline.spec.core import StepSpec" not in text


def test_platform_adapters_do_not_reach_into_source_spec_directly() -> None:
    root = repository_root()
    platform_dir = (
        root
        / "packages"
        / "di-effect-orchestration"
        / "src"
        / "di_effect_orchestration"
        / "platforms"
    )
    offenders = []

    for path in sorted(platform_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "source.spec." in text or "source._spec." in text:
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_platform_adapters_do_not_define_provider_policy_mapping_helpers() -> None:
    root = repository_root()
    platform_dir = (
        root
        / "packages"
        / "di-effect-orchestration"
        / "src"
        / "di_effect_orchestration"
        / "platforms"
    )
    offenders = []
    forbidden = (
        "def _map_airflow_policy(",
        "def _map_dagster_policy(",
        "def _map_prefect_policy(",
        "def _map_dolphinscheduler_policy(",
        "def _export_step(",
    )

    for path in sorted(platform_dir.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        if any(needle in text for needle in forbidden):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
