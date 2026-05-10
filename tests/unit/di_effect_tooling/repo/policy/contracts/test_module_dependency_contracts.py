"""Tests for shared module-dependency contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.module.cache_inputs as module_dependency_cache_inputs
import di_effect_tooling.repo.policy.contracts.dependencies.modules as module_dependency_policy
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _module_dependency_policy_text(owned_path: str) -> str:
    return (
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-20"',
                '',
                '[contracts]',
                'module_asset_kind = "Module"',
                'assembly_asset_kind = "Assembly"',
                '',
                '[[module_scope]]',
                'module_scope_id = "mod:di-effect-tooling.mcp.runtime"',
                'module_scope = "di-effect-tooling.mcp.runtime"',
                'assembly_id = "pkg:di-effect-tooling"',
                'assembly = "di-effect-tooling"',
                f'owned_paths = ["{owned_path}"]',
                'allowed_dependency_ids = []',
            ]
        )
        + '\n'
    )


# ============================================================================
# Tests
# ============================================================================


def test_collect_module_scope_violations_flags_disallowed_same_assembly_import(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py'
    )
    write_text_fixture(source, 'import di_effect_tooling.cli\n')
    write_text_fixture(source.parent.parent.parent / 'cli' / '__init__.py', '"""CLI boundary."""\n')
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
        TestNamespace(
            module_scope='di-effect-tooling.cli',
            module_scope_id='mod:di-effect-tooling.cli',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/cli/',),
        ),
    ]
    allowed_target_ids = {
        'mod:di-effect-tooling.mcp.runtime': set(),
        'mod:di-effect-tooling.cli': set(),
    }

    violations = module_dependency_policy.collect_module_scope_violations(
        tmp_path,
        scope_rows=scope_rows,
        allowed_target_ids_by_scope_id=allowed_target_ids,
    )

    assert len(violations) == 1
    assert 'mod:di-effect-tooling.mcp.runtime' in violations[0]
    assert 'mod:di-effect-tooling.cli' in violations[0]


def test_collect_module_scope_violations_flags_missing_target_scope(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py'
    )
    write_text_fixture(source, 'import di_effect_tooling.repo\n')
    write_text_fixture(
        source.parent.parent.parent / 'repo' / '__init__.py', '"""Repo boundary."""\n'
    )
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
    ]
    allowed_target_ids = {'mod:di-effect-tooling.mcp.runtime': set()}

    violations = module_dependency_policy.collect_module_scope_violations(
        tmp_path,
        scope_rows=scope_rows,
        allowed_target_ids_by_scope_id=allowed_target_ids,
    )

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: '
        'target module scope is undefined for "di_effect_tooling.repo" in di-effect-tooling; '
        'update module_dependency_contracts.toml [module_scope]'
    ]


def test_collect_module_scope_violations_ignores_cross_assembly_imports(
    tmp_path: Path,
) -> None:
    source = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py'
    )
    write_text_fixture(source, 'import di_effect_core\n')
    write_text_fixture(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / '__init__.py',
        '"""Core package boundary."""\n',
    )
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
    ]
    allowed_target_ids = {'mod:di-effect-tooling.mcp.runtime': set()}

    violations = module_dependency_policy.collect_module_scope_violations(
        tmp_path,
        scope_rows=scope_rows,
        allowed_target_ids_by_scope_id=allowed_target_ids,
    )

    assert violations == []


def test_collect_module_scope_violations_skips_ast_for_files_without_imports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py'
    )
    write_text_fixture(source, 'value = "di_effect_tooling.cli"\n')
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
    ]
    allowed_target_ids = {'mod:di-effect-tooling.mcp.runtime': set()}

    def _unexpected_parse(_text: str) -> object:
        raise AssertionError('AST parse should be skipped when no import token exists')

    monkeypatch.setattr(module_dependency_policy.ast, 'parse', _unexpected_parse)

    violations = module_dependency_policy.collect_module_scope_violations(
        tmp_path,
        scope_rows=scope_rows,
        allowed_target_ids_by_scope_id=allowed_target_ids,
    )

    assert violations == []


def test_iter_governed_python_files_scopes_to_requested_paths(tmp_path: Path) -> None:
    scoped = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'safe.py'
    )
    unscoped = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'ignored.py'
    )
    write_text_fixture(scoped, 'value = 1\n')
    write_text_fixture(unscoped, 'value = 2\n')
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
    ]

    governed_files = module_dependency_policy.iter_governed_python_files(
        tmp_path,
        [Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py')],
        scope_rows=scope_rows,
    )

    assert governed_files == [scoped]


def test_compute_fingerprint_tracks_module_dependency_policy_file(tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'safe.py'
    )
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'module_dependency_contracts.toml'
    write_text_fixture(target, 'value = 1\n')
    write_text_fixture(policy_path, '[[module_scope]]\nmodule_scope = "demo"\n')

    first = module_dependency_policy.compute_fingerprint(
        tmp_path,
        [target],
        input_paths=module_dependency_cache_inputs.MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS,
    )

    write_text_fixture(policy_path, '[[module_scope]]\nmodule_scope = "demo.updated"\n')

    second = module_dependency_policy.compute_fingerprint(
        tmp_path,
        [target],
        input_paths=module_dependency_cache_inputs.MODULE_DEPENDENCY_CONTRACTS_CACHE_INPUT_PATHS,
    )

    assert first is not None
    assert second is not None
    assert first != second


def test_iter_governed_python_files_revalidates_owned_paths_against_current_root(
    tmp_path: Path,
) -> None:
    owned_path = 'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/'
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'module_dependency_contracts.toml'
    governed = tmp_path / owned_path / 'safe.py'
    write_text_fixture(policy_path, _module_dependency_policy_text(owned_path))
    write_text_fixture(governed, 'value = 1\n')

    assert module_dependency_policy.iter_governed_python_files(tmp_path) == [governed]

    governed.unlink()
    governed.parent.rmdir()

    with pytest.raises(
        ValueError,
        match=r'module_scope\.owned_paths references missing path',
    ):
        module_dependency_policy.iter_governed_python_files(tmp_path)


def test_collect_module_scope_violations_for_files_ignores_missing_paths(
    tmp_path: Path,
) -> None:
    missing = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'gone.py'
    )
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
    ]
    allowed_target_ids = {'mod:di-effect-tooling.mcp.runtime': set()}

    assert (
        module_dependency_policy.collect_module_scope_violations_for_files(
            tmp_path,
            [missing],
            scope_rows=scope_rows,
            allowed_target_ids_by_scope_id=allowed_target_ids,
        )
        == []
    )


def test_collect_module_scope_violations_accepts_repo_relative_target_module_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py'
    )
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'cli'
        / '__init__.py'
    )
    write_text_fixture(source, 'import di_effect_tooling.cli\n')
    write_text_fixture(target, '"""CLI boundary."""\n')
    scope_rows = [
        TestNamespace(
            module_scope='di-effect-tooling.mcp.runtime',
            module_scope_id='mod:di-effect-tooling.mcp.runtime',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
        ),
        TestNamespace(
            module_scope='di-effect-tooling.cli',
            module_scope_id='mod:di-effect-tooling.cli',
            assembly='di-effect-tooling',
            owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/cli/',),
        ),
    ]
    allowed_target_ids = {
        'mod:di-effect-tooling.mcp.runtime': set(),
        'mod:di-effect-tooling.cli': set(),
    }
    target_rel = Path('packages/di-effect-tooling/src/di_effect_tooling/cli/__init__.py')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        module_dependency_policy,
        'resolve_module_file',
        lambda _root, _module: target_rel,
    )

    violations = module_dependency_policy.collect_module_scope_violations(
        tmp_path,
        scope_rows=scope_rows,
        allowed_target_ids_by_scope_id=allowed_target_ids,
    )

    assert len(violations) == 1
    assert 'mod:di-effect-tooling.mcp.runtime' in violations[0]
    assert 'mod:di-effect-tooling.cli' in violations[0]
