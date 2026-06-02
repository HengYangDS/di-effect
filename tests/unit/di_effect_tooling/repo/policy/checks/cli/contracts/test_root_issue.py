"""Contract tests for declarative root-issue CLI checks.

Responsibility: verify the shared root-issue CLI protocol once for every declared check.
Boundary: protocol only; scanner-specific behavior stays in each semantic owner test.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import NoReturn
from typing import cast

import pytest
from attrs import evolve
from attrs import field
from attrs import frozen

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._policy_check_cli_reporting_support import assert_failure_report
from tests._policy_check_cli_reporting_support import assert_usage_report
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Test Data
# ============================================================================


@frozen
class RootIssueCliCase:
    """One declared root-issue CLI surface."""

    name: str
    module_path: str
    check_attr: str = 'main'
    issues: tuple[str, ...] = ('sample root issue',)
    argv: tuple[str, ...] = ()
    require_sections: bool = True


@frozen
class ScopedIssueCliCase:
    """One declared changed-scope issue CLI surface."""

    name: str
    module_path: str
    issue: str
    path_arg: str
    notice: str = 'unable to resolve git changed files; falling back to full policy scope'


@frozen
class ScopedIssueCliResult:
    """Minimal result shape consumed by the scoped issue CLI contract."""

    issues: tuple[str, ...] = field(factory=tuple, converter=tuple)
    scope_notice: str | None = None


_CLI_ROOT = 'di_effect_tooling.repo.policy.checks.cli'
_ROOT_CASE_ROWS = (
    ('artifacts.backup_residue', 'artifacts.backup_residue', ()),
    ('boundaries.generic_private_slabs', 'boundaries.privacy.generic_slabs', (), '_CHECK'),
    ('boundaries.require_callable', 'boundaries.callables.requirements', (), '_CHECK'),
    ('boundaries.text', 'boundaries.content.text', (), '_CHECK'),
    ('boundaries.execution', 'boundaries.execution.boundary', (), '_CHECK'),
    (
        'boundaries.execution_surface_private_access',
        'boundaries.execution.surface_private_access',
        ('packages/demo/src/demo.py',),
        '_CHECK',
    ),
    ('governance.access.facts', 'governance.access.facts', ()),
    ('governance.authority.tooling_core', 'governance.authority.tooling_core', ()),
    (
        'governance.language.phase_selector_residue',
        'governance.language.phase_selector_residue',
        (),
        '_CHECK',
    ),
    ('governance.language.stage_markers', 'governance.language.stage_markers', (), '_CHECK'),
    (
        'governance.language.work_tracking_convergence',
        'governance.language.work_tracking_convergence',
        (),
        '_CHECK',
    ),
    ('governance.migration.allowlist', 'governance.migration.allowlist', ()),
    ('governance.migration.closure', 'governance.migration.closure', ()),
    ('governance.policy.authority.directives', 'governance.policy.authority.directives', ()),
    (
        'governance.policy.authority.action_profiles',
        'governance.policy.authority.action_profiles',
        (),
    ),
    ('governance.policy.authority.ssot', 'governance.policy.authority.ssot', ()),
    (
        'governance.policy.boundaries.public_private_alias',
        'governance.policy.boundaries.public_private_alias',
        (),
    ),
    ('governance.scope.access', 'governance.scope.access', ()),
    ('imports.public', 'imports.public', ('demo.py',)),
    ('imports.style', 'imports.style', ('demo.py',)),
    ('portability.capability_authority', 'portability.capability_authority', ()),
    ('portability.module_boundary', 'portability.module_boundary', ()),
    ('portability.public_api', 'portability.public_api', ()),
)
CASES = tuple(
    RootIssueCliCase(
        row[0],
        f'{_CLI_ROOT}.{row[1]}',
        check_attr=(
            row[3]
            if len(row) > 3
            else ('_CHECK' if row[1] == 'artifacts.backup_residue' else 'main')
        ),
        argv=row[2],
    )
    for row in _ROOT_CASE_ROWS
)
SCOPED_CASES = (
    ScopedIssueCliCase(
        'command_surfaces.literals',
        'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals',
        "demo.py:1 contains hard-coded 'sql script path'",
        'packages/demo.py',
    ),
    ScopedIssueCliCase(
        'governance.scope.guidance',
        'di_effect_tooling.repo.policy.checks.cli.governance.scope.guidance',
        'docs/guide.md:1 publishes bare changed-scope guidance',
        'docs/guide.md',
        notice='unable to resolve git changed files; falling back to full changed-scope guidance scope',
    ),
    ScopedIssueCliCase(
        'rendering.json',
        'di_effect_tooling.repo.policy.checks.cli.rendering.json',
        'demo.py:1: explicit ensure_ascii=False disables canonical JSON escaping',
        'packages/demo.py',
    ),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _declared_check(module: object, check_attr: str = 'main') -> RootIssueCheck:
    check = getattr(module, check_attr)
    assert isinstance(check, RootIssueCheck)
    assert check.collect_issues or check.collect_issues_with_args
    assert check.usage
    assert check.description
    return check


def _expected_title(check: RootIssueCheck) -> str:
    if check.title_provider is not None:
        return check.title_provider()
    assert check.title is not None
    return check.title


def _expected_hint(check: RootIssueCheck) -> str | None:
    if check.hint is not None:
        return check.hint
    if check.hint_provider is None:
        return None
    return check.hint_provider()


def _expected_rows(check: RootIssueCheck, root: Path) -> tuple[tuple[str, object], ...]:
    if check.rows_provider is not None:
        return tuple(check.rows_provider(root))
    return tuple(check.rows)


def _patch_check_runtime(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    check_attr: str,
    tmp_path: Path,
    issues: list[str] | None,
) -> None:
    check = _declared_check(module, check_attr)
    if issues is None:
        collector = lambda *args: (_ for _ in ()).throw(AssertionError(args))
    else:
        collector = lambda *args: issues
    if check.collect_issues_with_args is not None:
        patched = evolve(
            check,
            collect_issues=None,
            collect_issues_with_args=collector,
            resolve_root=lambda: tmp_path,
        )
    else:
        patched = evolve(
            check,
            collect_issues=collector,
            resolve_root=lambda: tmp_path,
        )
    monkeypatch.setattr(module, check_attr, patched)


def _run_declared_check(module: object, check_attr: str, argv: tuple[str, ...]) -> int:
    """Invoke a declared root-issue check through its declaration."""
    check = _declared_check(module, check_attr)
    return check.run(list(argv))


def _check_report_module(module: object, check_attr: str) -> SimpleNamespace:
    return SimpleNamespace(main=getattr(module, check_attr))


def _patch_scoped_runtime(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    tmp_path: Path,
    result: ScopedIssueCliResult,
    *,
    captured: dict[str, object] | None = None,
) -> ScopedIssueCheck:
    """Patch one scoped issue CLI declaration while preserving the public module surface."""
    check = vars(module)['main']
    assert isinstance(check, ScopedIssueCheck)

    def _collect(root: object, **kwargs: object) -> object:  # noqa: ANN001, ANN003
        assert root == tmp_path
        if captured is not None:
            captured.update(kwargs)
        return result

    patched = cast(
        ScopedIssueCheck,
        evolve(check, collect_result=_collect, resolve_root=lambda: tmp_path),
    )
    monkeypatch.setattr(module, 'main', patched)
    return patched


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('case', CASES, ids=lambda case: case.name)
def test_declared_root_issue_cli_emits_failure_report(
    case: RootIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared check emits the standard failure report when its collector finds issues."""
    module = import_module(case.module_path)
    check = _declared_check(module, case.check_attr)
    reports = capture_reports(monkeypatch)
    issues = list(case.issues)

    _patch_check_runtime(monkeypatch, module, case.check_attr, tmp_path, issues)

    assert _run_declared_check(module, case.check_attr, case.argv) == 1
    assert_failure_report(
        reports,
        _check_report_module(module, case.check_attr),
        issues,
        hint=_expected_hint(check),
        require_sections=case.require_sections,
        rows=_expected_rows(check, tmp_path),
    )


@pytest.mark.parametrize('case', CASES, ids=lambda case: case.name)
def test_declared_root_issue_cli_emits_success(
    case: RootIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared check emits the standard success line when its collector is clean."""
    module = import_module(case.module_path)
    check = _declared_check(module, case.check_attr)
    messages = capture_lines(monkeypatch)

    _patch_check_runtime(monkeypatch, module, case.check_attr, tmp_path, [])

    assert _run_declared_check(module, case.check_attr, case.argv) == 0
    assert messages == [
        rendering_module.render_check_success(
            check.success_title or _expected_title(check),
            detail=check.success_detail,
        )
    ]


@pytest.mark.parametrize('case', CASES, ids=lambda case: case.name)
def test_declared_root_issue_cli_emits_usage_without_scanning(
    case: RootIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared check handles help before root resolution or scanning."""
    module = import_module(case.module_path)
    reports = capture_reports(monkeypatch)

    _patch_check_runtime(monkeypatch, module, case.check_attr, tmp_path, None)

    assert _run_declared_check(module, case.check_attr, ('--help',)) == 0
    assert_usage_report(reports, _check_report_module(module, case.check_attr))


@pytest.mark.parametrize('case', CASES, ids=lambda case: case.name)
def test_declared_root_issue_cli_rejects_unexpected_arguments_without_scanning(
    case: RootIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared check rejects unsupported options before root resolution or scanning."""
    module = import_module(case.module_path)
    check = _declared_check(module, case.check_attr)
    messages = capture_lines(monkeypatch)

    _patch_check_runtime(monkeypatch, module, case.check_attr, tmp_path, None)

    assert _run_declared_check(module, case.check_attr, ('--unknown',)) == 2
    assert messages == [
        rendering_module.render_check_error(
            _expected_title(check),
            reason='unsupported option(s): --unknown',
        )
    ]


def test_execution_surface_private_access_cyclopts_main_passes_positional_paths(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The Cyclopts wrapper preserves the RootIssueCheck positional path contract."""
    module = import_module(f'{_CLI_ROOT}.boundaries.execution.surface_private_access')
    check = _declared_check(module, '_CHECK')
    messages = capture_lines(monkeypatch)
    captured: dict[str, object] = {}

    def _collect(root: Path, paths: tuple[str, ...]) -> list[str]:
        captured['root'] = root
        captured['paths'] = paths
        return []

    patched = evolve(
        check,
        collect_issues=None,
        collect_issues_with_args=_collect,
        resolve_root=lambda: tmp_path,
    )
    monkeypatch.setattr(module, '_CHECK', patched)

    assert module.main(('packages/demo/src/demo.py', 'tests/demo/test_demo.py')) == 0
    assert captured == {
        'root': tmp_path,
        'paths': ('packages/demo/src/demo.py', 'tests/demo/test_demo.py'),
    }
    assert messages == [
        rendering_module.render_check_success(
            check.success_title or _expected_title(check),
            detail=check.success_detail,
        )
    ]


def test_execution_surface_private_access_cyclopts_main_rejects_path_option_alias(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The path scope remains positional and does not grow a PATH option alias."""
    module = import_module(f'{_CLI_ROOT}.boundaries.execution.surface_private_access')

    assert module.main(('--PATH', 'packages/demo/src/demo.py')) == 2

    captured = capsys.readouterr()
    assert 'Unknown option: --PATH' in f'{captured.out}\n{captured.err}'


def test_root_issue_check_cache_skips_collector(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """RootIssueCheck owns fingerprint cache skip handling for declarative checks."""
    cache_path = tmp_path / 'cache.json'
    write_json_document(
        cache_path,
        {
            'version': 1,
            'entries': {'demo': {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE', '1')
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE_PATH', str(cache_path))
    messages = capture_lines(monkeypatch)

    def _blocked_collect(_root: Path) -> NoReturn:
        raise AssertionError('collector should not run on cache hit')

    check = RootIssueCheck(
        'Demo',
        collect_issues=_blocked_collect,
        resolve_root=lambda: tmp_path,
        usage='di-effect demo',
        description='Demo check.',
        cache=FingerprintIssueCheckCache(
            cache_env='DI_EFFECT_DEMO_CACHE',
            cache_path_env='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/demo.json'),
            version=1,
            key='demo',
            fingerprint_provider=lambda _root: 'fresh',
        ),
    )

    assert check.run() == 0
    assert messages == [rendering_module.render_check_skip('Demo', reason='cache hit')]


def test_scoped_issue_check_cache_skips_collector(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """ScopedIssueCheck owns fingerprint cache skip handling for declared scoped checks."""
    cache_path = tmp_path / 'cache.json'
    write_json_document(
        cache_path,
        {
            'version': 1,
            'entries': {'demo': {'fingerprint': 'fresh'}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE', '1')
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE_PATH', str(cache_path))
    messages = capture_lines(monkeypatch)

    def _blocked_collect(*_args: object, **_kwargs: object) -> NoReturn:  # noqa: ANN002, ANN003
        raise AssertionError('collector should not run on cache hit')

    check = ScopedIssueCheck(
        'Demo',
        collect_result=_blocked_collect,
        resolve_root=lambda: tmp_path,
        cache_provider=lambda _args: FingerprintIssueCheckCache(
            cache_env='DI_EFFECT_DEMO_CACHE',
            cache_path_env='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/demo.json'),
            version=1,
            key='demo',
            fingerprint_provider=lambda _root: 'fresh',
        ),
    )

    assert check.run(TestNamespace(paths=None, changed_only=False, base=None, head=None)) == 0
    assert messages == [rendering_module.render_check_skip('Demo', reason='cache hit')]


def test_scoped_issue_check_persists_cache_extra_on_success(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """ScopedIssueCheck preserves repo-state extras for hot preflight cache hits."""
    cache_path = tmp_path / 'cache.json'
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE', '1')
    monkeypatch.setenv('DI_EFFECT_DEMO_CACHE_PATH', str(cache_path))
    capture_lines(monkeypatch)
    repo_state = {'head': 'abc', 'dirty': 'def'}
    check = ScopedIssueCheck(
        'Demo',
        collect_result=lambda *_args, **_kwargs: ScopedIssueCliResult(),
        resolve_root=lambda: tmp_path,
        cache_provider=lambda _args: FingerprintIssueCheckCache(
            cache_env='DI_EFFECT_DEMO_CACHE',
            cache_path_env='DI_EFFECT_DEMO_CACHE_PATH',
            default_path=Path('var/cache/demo.json'),
            version=1,
            key='demo',
            fingerprint_provider=lambda _root: 'fresh',
            save_extra_provider=lambda _root: {'repo_state': repo_state},
        ),
    )

    assert check.run(TestNamespace(paths=None, changed_only=False, base=None, head=None)) == 0

    payload = load_json_mapping_file(cache_path)
    entries = payload['entries']
    assert isinstance(entries, dict)
    typed_entries = cast(dict[str, object], entries)
    assert typed_entries['demo'] == {'fingerprint': 'fresh', 'repo_state': repo_state}


@pytest.mark.parametrize('case', SCOPED_CASES, ids=lambda case: case.name)
def test_declared_scoped_issue_cli_binds_changed_scope_arguments(
    case: ScopedIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared scoped issue check receives the standard changed-scope arguments once."""
    module = import_module(case.module_path)
    captured: dict[str, object] = {}
    _patch_scoped_runtime(
        monkeypatch,
        module,
        tmp_path,
        ScopedIssueCliResult(),
        captured=captured,
    )

    assert (
        module.main(['--changed-only', '--base', 'origin/main', '--head', 'HEAD', case.path_arg])
        == 0
    )
    assert captured == {
        'explicit_paths': (case.path_arg,),
        'changed_only': True,
        'base': 'origin/main',
        'head': 'HEAD',
    }


@pytest.mark.parametrize('case', SCOPED_CASES, ids=lambda case: case.name)
def test_declared_scoped_issue_cli_emits_failure_report(
    case: ScopedIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared scoped issue check emits the standard scoped failure report."""
    module = import_module(case.module_path)
    reports = capture_reports(monkeypatch)

    _patch_scoped_runtime(
        monkeypatch,
        module,
        tmp_path,
        ScopedIssueCliResult(issues=(case.issue,)),
    )

    assert module.main([]) == 1
    assert_failure_report(reports, module, [case.issue])


@pytest.mark.parametrize('case', SCOPED_CASES, ids=lambda case: case.name)
def test_declared_scoped_issue_cli_emits_notice_then_success(
    case: ScopedIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared scoped issue check emits scope notice before the success line."""
    module = import_module(case.module_path)
    check = _patch_scoped_runtime(
        monkeypatch,
        module,
        tmp_path,
        ScopedIssueCliResult(scope_notice=case.notice),
    )
    messages = capture_lines(monkeypatch)

    assert module.main(['--changed-only']) == 0
    assert messages == [
        f'{check.title} notice: {case.notice}.',
        f'{check.title} passed.',
    ]


@pytest.mark.parametrize('case', SCOPED_CASES, ids=lambda case: case.name)
def test_declared_scoped_issue_cli_emits_help_without_scanning(
    case: ScopedIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A declared scoped issue check emits usage before invoking the collector."""
    module = import_module(case.module_path)
    reports = capture_reports(monkeypatch)

    def _blocked_collect(*_args: object, **_kwargs: object) -> NoReturn:  # noqa: ANN002, ANN003
        raise AssertionError('collector should not run for help')

    patched_check = evolve(module.main, collect_result=_blocked_collect)
    monkeypatch.setattr(module, 'main', patched_check)

    assert module.main(['--help']) == 0

    assert_usage_report(reports, module)
    assert '--changed-only' in reports[0][0]
