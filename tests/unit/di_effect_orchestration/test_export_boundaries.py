"""Boundary guards for orchestration export helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

_SCAN_EXCLUDED_PREFIXES = (
    '.git/',
    '.mypy_cache/',
    '.nox/',
    '.pixi/',
    '.pytest_cache/',
    '.ruff_cache/',
    '.tox/',
    '.venv/',
    'build/',
    'dist/',
    'var/tmp/pytest/',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _is_scan_excluded(relative: str) -> bool:
    """Return whether one path is local runtime/build residue, not repository source."""
    return relative.startswith(_SCAN_EXCLUDED_PREFIXES)


# ============================================================================
# Tests
# ============================================================================


def test_build_export_payload_is_private_runtime_primitive() -> None:
    root = Path(__file__).resolve().parents[3]
    needle = 'build_export_payload('
    allowed = {
        'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py',
        'tests/unit/di_effect_orchestration/test_export_contract.py',
        'tests/unit/di_effect_orchestration/test_export_boundaries.py',
        'tests/unit/di_effect_orchestration/test_export_payloads.py',
    }
    offenders = []

    for path in sorted(root.rglob('*.py')):
        relative = path.relative_to(root).as_posix()
        if _is_scan_excluded(relative):
            continue
        if relative in allowed:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except FileNotFoundError:
            continue
        if needle in text:
            offenders.append(relative)

    assert offenders == []


def test_build_provider_export_payload_stays_with_runtime_and_platform_projection_layers() -> None:
    root = Path(__file__).resolve().parents[3]
    needle = 'build_provider_export_payload('
    allowed = {
        'packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py',
        'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/airflow.py',
        'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py',
        'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/prefect.py',
        'packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dolphinscheduler.py',
        'tests/unit/di_effect_orchestration/test_export_boundaries.py',
        'tests/unit/di_effect_orchestration/test_export_payloads.py',
    }
    offenders = []

    for path in sorted(root.rglob('*.py')):
        relative = path.relative_to(root).as_posix()
        if _is_scan_excluded(relative):
            continue
        if relative in allowed:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except FileNotFoundError:
            continue
        if needle in text:
            offenders.append(relative)

    assert offenders == []


def test_export_helpers_do_not_depend_on_compilation_module() -> None:
    root = Path(__file__).resolve().parents[3]
    path = (
        root
        / 'packages'
        / 'di-effect-orchestration'
        / 'src'
        / 'di_effect_orchestration'
        / 'runtime'
        / 'export.py'
    )
    text = path.read_text(encoding='utf-8')

    assert 'from di_effect_orchestration.runtime.compilation import' not in text


def test_platform_adapters_do_not_import_pipeline_spec() -> None:
    root = Path(__file__).resolve().parents[3]
    platform_dir = (
        root
        / 'packages'
        / 'di-effect-orchestration'
        / 'src'
        / 'di_effect_orchestration'
        / 'platforms'
    )
    offenders = []

    for path in sorted(platform_dir.glob('*.py')):
        text = path.read_text(encoding='utf-8')
        if 'from di_effect_data.pipeline.spec.core import PipelineSpec' in text:
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_compiled_source_model_does_not_import_pipeline_spec() -> None:
    root = Path(__file__).resolve().parents[3]
    path = (
        root
        / 'packages'
        / 'di-effect-orchestration'
        / 'src'
        / 'di_effect_orchestration'
        / 'runtime'
        / 'compiled'
        / 'source.py'
    )
    text = path.read_text(encoding='utf-8')

    assert 'from di_effect_data.pipeline.spec.core import PipelineSpec' not in text
    assert 'from di_effect_data.pipeline.spec.core import StepSpec' not in text


def test_platform_adapters_do_not_reach_into_source_spec_directly() -> None:
    root = Path(__file__).resolve().parents[3]
    platform_dir = (
        root
        / 'packages'
        / 'di-effect-orchestration'
        / 'src'
        / 'di_effect_orchestration'
        / 'platforms'
    )
    offenders = []

    for path in sorted(platform_dir.glob('*.py')):
        text = path.read_text(encoding='utf-8')
        if 'source.spec.' in text or 'source._spec.' in text:
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []


def test_platform_adapters_do_not_define_provider_policy_mapping_helpers() -> None:
    root = Path(__file__).resolve().parents[3]
    platform_dir = (
        root
        / 'packages'
        / 'di-effect-orchestration'
        / 'src'
        / 'di_effect_orchestration'
        / 'platforms'
    )
    offenders = []
    forbidden = (
        'def _map_airflow_policy(',
        'def _map_dagster_policy(',
        'def _map_prefect_policy(',
        'def _map_dolphinscheduler_policy(',
        'def _export_step(',
    )

    for path in sorted(platform_dir.glob('*.py')):
        text = path.read_text(encoding='utf-8')
        if any(needle in text for needle in forbidden):
            offenders.append(path.relative_to(root).as_posix())

    assert offenders == []
