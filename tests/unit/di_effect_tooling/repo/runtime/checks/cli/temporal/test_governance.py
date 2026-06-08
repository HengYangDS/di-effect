"""Tests for Temporal runtime governance checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.checks.cli.temporal.governance as module
from di_effect_tooling.repo.runtime.checks.cli.temporal.governance import (
    _check_temporal_compose_version_policy,
)
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


class _Spec:
    """Minimal command-plane spec test double."""

    def __init__(self, module_name: str) -> None:
        self.module = module_name


_REQUIRED_TEMPORAL_COMPOSE_IMAGES = (
    'temporalio/server:1.31.0',
    'temporalio/admin-tools:1.31.0',
    'temporalio/ui:2.51.0',
)
_REQUIRED_TEMPORAL_SERVER_COMPOSE_TOKENS = (
    'temporal-schema',
    'temporal-create-namespace',
    'temporal-admin-tools',
    'service_completed_successfully',
    'DYNAMIC_CONFIG_FILE_PATH',
    './temporal/dynamicconfig:/etc/temporal/config/dynamicconfig:ro',
    'setup-postgres',
    'create-namespace',
    'di-effect',
    'admin',
    'TEMPORAL_PYTHON_SDK_REQUIREMENT',
    'set -euo pipefail',
    'sleep infinity',
)


def _write_temporal_registry_file(root: Path) -> None:
    write_text_fixture(root / module._TEMPORAL_COMMAND_REGISTRY_PATH, '{"groups": []}\n')


def _expected_module(tool_id: str) -> str:
    return module._REQUIRED_TEMPORAL_COMMAND_REGISTRY_BINDINGS[tool_id]


# ============================================================================
# Tests
# ============================================================================


def test_temporal_command_registry_policy_accepts_registered_bindings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_command_plane_command_spec_for_tool',
        lambda tool_id: _Spec(_expected_module(tool_id)),
    )

    assert module._check_temporal_command_registry_policy(tmp_path) == []


def test_temporal_compose_version_policy_accepts_current_ui_image() -> None:
    compose_text = '\n'.join(
        (
            *_REQUIRED_TEMPORAL_COMPOSE_IMAGES,
            *_REQUIRED_TEMPORAL_SERVER_COMPOSE_TOKENS,
            'TEMPORAL_PYTHON_SDK_REQUIREMENT',
        )
    )

    assert _check_temporal_compose_version_policy(compose_text) == []


def test_temporal_compose_version_policy_rejects_stale_ui_image() -> None:
    compose_text = '\n'.join(
        (
            'temporalio/server:1.31.0',
            'temporalio/admin-tools:1.31.0',
            'temporalio/ui:2.50.0',
            *_REQUIRED_TEMPORAL_SERVER_COMPOSE_TOKENS,
            'TEMPORAL_PYTHON_SDK_REQUIREMENT',
        )
    )

    assert _check_temporal_compose_version_policy(compose_text) == [
        f'temporal_image_policy_mismatch:temporalio/ui:2.51.0:{module.TEMPORAL_COMPOSE_REL}'
    ]


def test_text_cache_reuses_file_reads(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = tmp_path / 'temporal.yml'
    write_text_fixture(path, 'temporal\n')
    calls = []

    def _read_text_lines(
        path_arg: Path,
        *,
        encoding: str,
        errors: object = None,
        keepends: bool = False,
    ) -> tuple[str, list[str]]:
        calls.append((path_arg, encoding, errors, keepends))
        return 'temporal\n', ['temporal']

    monkeypatch.setattr(module, 'read_text_lines', _read_text_lines)
    cache = module._TextCache()  # noqa: SLF001

    assert cache.text_for(path) == 'temporal\n'
    assert cache.lines_for(path) == ['temporal']
    assert calls == [(path, 'utf-8', None, False)]


def test_temporal_surface_policy_allows_canonical_typer_main_declaration(tmp_path: Path) -> None:
    rel = Path(module._TEMPORAL_SURFACE_ROOTS[0]) / '__main__.py'
    write_text_fixture(
        tmp_path / rel,
        'main = typer_app_main(app)\n',
    )

    assert module._check_temporal_surface_policy(tmp_path, text_cache=module._TextCache()) == []


def test_temporal_surface_policy_rejects_noncanonical_callable_aliases(tmp_path: Path) -> None:
    rel = Path(module._TEMPORAL_SURFACE_ROOTS[0]) / '__main__.py'
    write_text_fixture(
        tmp_path / rel,
        'main = CLI_CHECK\nrun = typer_app_main(app)\n',
    )

    assert module._check_temporal_surface_policy(tmp_path, text_cache=module._TextCache()) == [
        f'temporal_surface_callable_alias:{rel.as_posix()}:1',
        f'temporal_surface_callable_alias:{rel.as_posix()}:2',
    ]


def test_temporal_command_registry_policy_reports_missing_specs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    missing_tool_id = 'repo.temporal.worker'

    def resolve(tool_id: str) -> object:
        if tool_id == missing_tool_id:
            return None
        return _Spec(_expected_module(tool_id))

    monkeypatch.setattr(module, 'resolve_command_plane_command_spec_for_tool', resolve)

    assert module._check_temporal_command_registry_policy(tmp_path) == [
        (
            'temporal_command_policy_mismatch:repo.temporal.worker:'
            f'{module._TEMPORAL_COMMAND_REGISTRY_PATH}'
        )
    ]


def test_temporal_command_registry_policy_reports_wrong_modules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _write_temporal_registry_file(tmp_path)
    wrong_tool_id = 'repo.temporal.cycle'

    def resolve(tool_id: str) -> object:
        if tool_id == wrong_tool_id:
            return _Spec('di_effect_tooling.repo.temporal_runtime.removed')
        return _Spec(_expected_module(tool_id))

    monkeypatch.setattr(module, 'resolve_command_plane_command_spec_for_tool', resolve)

    assert module._check_temporal_command_registry_policy(tmp_path) == [
        (
            'temporal_command_policy_mismatch:repo.temporal.cycle:'
            f'{module._TEMPORAL_COMMAND_REGISTRY_PATH}'
        )
    ]
