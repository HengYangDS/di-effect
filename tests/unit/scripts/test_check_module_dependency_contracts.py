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


def test_collect_module_scope_violations_scopes_to_requested_paths(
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
        / 'mcp'
        / 'runtime'
        / 'safe.py',
        'value = 1\n',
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

    violations = module._collect_module_scope_violations(  # noqa: SLF001
        tmp_path,
        [Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py')],
    )

    assert violations == []


def test_main_emits_failure_report_when_violations_are_found(monkeypatch, tmp_path: Path):
    reports = []
    violations = [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: violation'
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_collect_module_scope_violations',
        lambda root, paths=None: violations,
    )
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module.main()

    assert exit_code == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Module dependency contracts',
        issues=violations,
        hint='update module_dependency_contracts.toml [module_scope] or move imports to an allowed scope',
    )
    assert kwargs['level'] == 'error'


def test_main_emits_success_when_no_violations_are_found(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_module_scope_violations', lambda root, paths=None: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Module dependency contracts passed.']


def test_main_passes_requested_paths_to_violation_collection(monkeypatch, tmp_path: Path):
    captured = {}
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_collect(root, paths=None):  # noqa: ANN001
        captured['root'] = root
        captured['paths'] = list(paths or [])
        return []

    monkeypatch.setattr(module, '_collect_module_scope_violations', _fake_collect)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(
        ['packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py']
    )

    assert exit_code == 0
    assert captured['root'] == tmp_path
    assert captured['paths'] == [
        Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py')
    ]
    assert messages == ['Module dependency contracts passed.']


def test_main_skips_on_cache_hit(monkeypatch, tmp_path: Path):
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
    _write(target, 'value = 1\n')
    messages = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_governed_python_files', lambda *args, **kwargs: [target])
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        module,
        'load_cache_entries',
        lambda *args, **kwargs: {module._cache_key([target]): {'fingerprint': 'abc'}},
    )
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        module,
        '_collect_module_scope_violations',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_collect_module_scope_violations should not run')
        ),
    )

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Module dependency contracts skipped: cache hit.']


def test_main_only_saves_cache_after_success(monkeypatch, tmp_path: Path):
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
    _write(target, 'value = 1\n')
    saved = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_governed_python_files', lambda *args, **kwargs: [target])
    monkeypatch.setattr(module, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(module, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(module, 'save_cache_entries', lambda **kwargs: saved.append(kwargs))
    monkeypatch.setattr(
        module,
        '_collect_module_scope_violations',
        lambda *args, **kwargs: ['packages/demo.py:1: violation'],
    )
    monkeypatch.setattr(reporting_module, 'emit_report', lambda *args, **kwargs: None)

    exit_code = module.main()

    assert exit_code == 1
    assert saved == []

    monkeypatch.setattr(module, '_collect_module_scope_violations', lambda *args, **kwargs: [])

    exit_code = module.main()

    assert exit_code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][module._cache_key([target])] == {'fingerprint': 'abc'}


def test_compute_fingerprint_tracks_governed_file_changes(tmp_path: Path):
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
    _write(target, 'value = 1\n')

    first = module._compute_fingerprint(tmp_path, [target])  # noqa: SLF001

    _write(target, 'value = 2\n')

    second = module._compute_fingerprint(tmp_path, [target])  # noqa: SLF001

    assert first is not None
    assert second is not None
    assert first != second
