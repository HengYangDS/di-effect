"""Tests for scripts.checks.check_module_dependency_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_module_dependency_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_module_scope_violations_flags_disallowed_same_assembly_import(
    tmp_path: Path,
    monkeypatch,
):
    _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py',
        'import di_effect_tooling.cli\n',
    )
    _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'cli'
        / '__init__.py',
        '__all__ = []\n',
    )
    monkeypatch.setattr(
        module,
        '_ORDERED_SCOPE_ROWS',
        [
            SimpleNamespace(
                module_scope='di-effect-tooling.mcp.runtime',
                module_scope_id='mod:di-effect-tooling.mcp.runtime',
                assembly='di-effect-tooling',
                owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
            ),
            SimpleNamespace(
                module_scope='di-effect-tooling.cli',
                module_scope_id='mod:di-effect-tooling.cli',
                assembly='di-effect-tooling',
                owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/cli/',),
            ),
        ],
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_TARGET_IDS_BY_SCOPE_ID',
        {
            'mod:di-effect-tooling.mcp.runtime': set(),
            'mod:di-effect-tooling.cli': set(),
        },
    )

    violations = module._collect_module_scope_violations(tmp_path)  # noqa: SLF001

    assert len(violations) == 1
    assert 'mod:di-effect-tooling.mcp.runtime' in violations[0]
    assert 'mod:di-effect-tooling.cli' in violations[0]


def test_collect_module_scope_violations_flags_missing_target_scope(
    tmp_path: Path,
    monkeypatch,
):
    _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py',
        'import di_effect_tooling.repo\n',
    )
    _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / '__init__.py',
        '__all__ = []\n',
    )
    monkeypatch.setattr(
        module,
        '_ORDERED_SCOPE_ROWS',
        [
            SimpleNamespace(
                module_scope='di-effect-tooling.mcp.runtime',
                module_scope_id='mod:di-effect-tooling.mcp.runtime',
                assembly='di-effect-tooling',
                owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
            ),
        ],
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_TARGET_IDS_BY_SCOPE_ID',
        {'mod:di-effect-tooling.mcp.runtime': set()},
    )

    violations = module._collect_module_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: target module scope is undefined for "di_effect_tooling.repo" in di-effect-tooling; update module_dependency_contracts.toml [module_scope]'
    ]


def test_collect_module_scope_violations_ignores_cross_assembly_imports(
    tmp_path: Path,
    monkeypatch,
):
    _write(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'demo.py',
        'import di_effect_core\n',
    )
    _write(
        tmp_path / 'packages' / 'di-effect-core' / 'src' / 'di_effect_core' / '__init__.py',
        '__all__ = []\n',
    )
    monkeypatch.setattr(
        module,
        '_ORDERED_SCOPE_ROWS',
        [
            SimpleNamespace(
                module_scope='di-effect-tooling.mcp.runtime',
                module_scope_id='mod:di-effect-tooling.mcp.runtime',
                assembly='di-effect-tooling',
                owned_paths=('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/',),
            ),
        ],
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_TARGET_IDS_BY_SCOPE_ID',
        {'mod:di-effect-tooling.mcp.runtime': set()},
    )

    violations = module._collect_module_scope_violations(tmp_path)  # noqa: SLF001

    assert violations == []


def test_main_emits_failure_report_when_violations_are_found(monkeypatch, tmp_path: Path):
    reports = []
    violations = [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: violation'
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_module_scope_violations', lambda root: violations)
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert rendered == rendering_module.render_check_failure_report(
        'Module dependency contracts',
        issues=violations,
        hint='update module_dependency_contracts.toml [module_scope] or move imports to an allowed scope',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Module dependency contracts'
    assert [section['title'] for section in kwargs['report_sections']] == [
        'Summary',
        'Issues',
        'Hint',
    ]


def test_main_emits_success_when_no_violations_are_found(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_module_scope_violations', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Module dependency contracts passed.']
