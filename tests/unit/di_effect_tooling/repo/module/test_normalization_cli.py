"""Tests for module-layout normalization CLI safety."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.module_layout.normalization.cli as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_full_apply_refuses_large_unreviewed_migration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target_paths = [
        tmp_path / f'target_{index}.py' for index in range(module.FULL_APPLY_DRIFT_LIMIT + 1)
    ]
    calls: list[bool] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(module, 'load_module_layout_schema', lambda root=None: {})
    monkeypatch.setattr(
        module,
        'resolve_module_layout_targets',
        lambda root, schema, paths=(), changed_only=False, base=None, head=None: target_paths,
    )

    def _normalize(
        root: Path,  # noqa: ARG001
        targets: list[Path],
        schema: dict[str, object],  # noqa: ARG001
        *,
        apply: bool,
        rebuild: bool = False,  # noqa: ARG001
    ) -> tuple[list[str], dict[str, object]]:
        calls.append(apply)
        return [str(path.relative_to(tmp_path)) for path in targets], {}

    monkeypatch.setattr(module, 'normalize_module_layout_targets', _normalize)

    exit_code = module._run_normalize_module_layout(  # noqa: SLF001
        TestNamespace(
            all_files=True,
            changed_only=False,
            paths=[],
            base=None,
            head=None,
            apply=True,
            rebuild=False,
            allow_large_migration=False,
        )
    )

    assert exit_code == 1
    assert calls == [False]
    assert 'Refusing full-repo module-layout apply' in capsys.readouterr().err


def test_run_accepts_prepared_namespace(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []

    def _fake_runtime(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module, '_run_normalize_module_layout', _fake_runtime)

    exit_code = module.run({'all_files': True, 'paths': []})

    assert exit_code == 0
    assert captured
    assert captured[0].all_files is True


def test_full_apply_allows_explicit_large_migration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target_paths = [
        tmp_path / f'target_{index}.py' for index in range(module.FULL_APPLY_DRIFT_LIMIT + 1)
    ]
    calls: list[bool] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(module, 'load_module_layout_schema', lambda root=None: {})
    monkeypatch.setattr(
        module,
        'resolve_module_layout_targets',
        lambda root, schema, paths=(), changed_only=False, base=None, head=None: target_paths,
    )

    def _normalize(
        root: Path,  # noqa: ARG001
        targets: list[Path],
        schema: dict[str, object],  # noqa: ARG001
        *,
        apply: bool,
        rebuild: bool = False,  # noqa: ARG001
    ) -> tuple[list[str], dict[str, object]]:
        calls.append(apply)
        return [str(path.relative_to(tmp_path)) for path in targets], {}

    monkeypatch.setattr(module, 'normalize_module_layout_targets', _normalize)

    exit_code = module._run_normalize_module_layout(  # noqa: SLF001
        TestNamespace(
            all_files=True,
            changed_only=False,
            paths=[],
            base=None,
            head=None,
            apply=True,
            rebuild=False,
            allow_large_migration=True,
        )
    )

    assert exit_code == 0
    assert calls == [False, True]


def test_full_apply_uses_schema_drift_budget(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target_paths = [tmp_path / 'target_1.py', tmp_path / 'target_2.py']
    calls: list[bool] = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(
        module,
        'load_module_layout_schema',
        lambda root=None: {'normalization': {'full_apply_drift_limit': 1}},
    )
    monkeypatch.setattr(
        module,
        'resolve_module_layout_targets',
        lambda root, schema, paths=(), changed_only=False, base=None, head=None: target_paths,
    )

    def _normalize(
        root: Path,  # noqa: ARG001
        targets: list[Path],
        schema: dict[str, object],  # noqa: ARG001
        *,
        apply: bool,
        rebuild: bool = False,  # noqa: ARG001
    ) -> tuple[list[str], dict[str, object]]:
        calls.append(apply)
        return [str(path.relative_to(tmp_path)) for path in targets], {}

    monkeypatch.setattr(module, 'normalize_module_layout_targets', _normalize)

    exit_code = module._run_normalize_module_layout(  # noqa: SLF001
        TestNamespace(
            all_files=True,
            changed_only=False,
            paths=[],
            base=None,
            head=None,
            apply=True,
            rebuild=False,
            allow_large_migration=False,
        )
    )

    assert exit_code == 1
    assert calls == [False]
    assert 'drift budget 1' in capsys.readouterr().err
