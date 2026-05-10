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
from typing import Dict
from typing import List
from typing import NoReturn
from typing import Optional
from typing import Tuple
from typing import cast

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
from di_effect_compat.runtime.attrs import evolve
from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_usage_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports

# ============================================================================
# Test Data
# ============================================================================


@frozen
class RootIssueCliCase:
    """One declared root-issue CLI surface."""

    name: str
    module_path: str
    check_attr: str = 'CLI_CHECK'
    issues: Tuple[str, ...] = ('sample root issue',)
    argv: Tuple[str, ...] = ()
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

    issues: Tuple[str, ...] = field(factory=tuple, converter=tuple)
    scope_notice: Optional[str] = None


CASES = (
    RootIssueCliCase(
        'artifacts.backup_residue',
        'di_effect_tooling.repo.policy.checks.cli.artifacts.backup_residue',
    ),
    RootIssueCliCase(
        'boundaries.generic_private_slabs',
        'di_effect_tooling.repo.policy.checks.cli.boundaries.privacy.generic_slabs',
    ),
    RootIssueCliCase(
        'boundaries.require_callable',
        'di_effect_tooling.repo.policy.checks.cli.boundaries.callables.requirements',
    ),
    RootIssueCliCase(
        'boundaries.text',
        'di_effect_tooling.repo.policy.checks.cli.boundaries.content.text',
    ),
    RootIssueCliCase(
        'boundaries.execution',
        'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.boundary',
    ),
    RootIssueCliCase(
        'boundaries.execution_surface_private_access',
        'di_effect_tooling.repo.policy.checks.cli.boundaries.execution.surface_private_access',
        argv=('packages/demo/src/demo.py',),
    ),
    RootIssueCliCase(
        'command_surfaces.entrypoint_bootstrap',
        'di_effect_tooling.repo.policy.checks.cli.command_surfaces.entrypoint_bootstrap',
    ),
    RootIssueCliCase(
        'command_surfaces.tool_shells',
        'di_effect_tooling.repo.policy.checks.cli.command_surfaces.tool_shells',
    ),
    RootIssueCliCase(
        'dependencies.lock_markers',
        'di_effect_tooling.repo.policy.checks.cli.dependencies.lock_markers',
    ),
    RootIssueCliCase(
        'governance.access.facts',
        'di_effect_tooling.repo.policy.checks.cli.governance.access.facts',
    ),
    RootIssueCliCase(
        'governance.authority.tooling_core',
        'di_effect_tooling.repo.policy.checks.cli.governance.authority.tooling_core',
    ),
    RootIssueCliCase(
        'governance.language.phase_selector_residue',
        'di_effect_tooling.repo.policy.checks.cli.governance.language.phase_selector_residue',
    ),
    RootIssueCliCase(
        'governance.language.stage_markers',
        'di_effect_tooling.repo.policy.checks.cli.governance.language.stage_markers',
    ),
    RootIssueCliCase(
        'governance.language.work_tracking_convergence',
        'di_effect_tooling.repo.policy.checks.cli.governance.language.work_tracking_convergence',
    ),
    RootIssueCliCase(
        'governance.migration.allowlist',
        'di_effect_tooling.repo.policy.checks.cli.governance.migration.allowlist',
    ),
    RootIssueCliCase(
        'governance.migration.closure',
        'di_effect_tooling.repo.policy.checks.cli.governance.migration.closure',
    ),
    RootIssueCliCase(
        'governance.policy.authority.directives',
        'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.directives',
    ),
    RootIssueCliCase(
        'governance.policy.authority.action_profiles',
        'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.action_profiles',
    ),
    RootIssueCliCase(
        'governance.policy.authority.ssot',
        'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.ssot',
    ),
    RootIssueCliCase(
        'governance.policy.boundaries.public_private_alias',
        'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias',
    ),
    RootIssueCliCase(
        'governance.scope.access',
        'di_effect_tooling.repo.policy.checks.cli.governance.scope.access',
    ),
    RootIssueCliCase(
        'paths.glob_selectors',
        'di_effect_tooling.repo.policy.checks.cli.paths.glob_selectors',
    ),
    RootIssueCliCase(
        'paths.resolution_wrappers',
        'di_effect_tooling.repo.policy.checks.cli.paths.resolution_wrappers',
    ),
    RootIssueCliCase(
        'imports.public',
        'di_effect_tooling.repo.policy.checks.cli.imports.public',
        argv=('demo.py',),
    ),
    RootIssueCliCase(
        'imports.style',
        'di_effect_tooling.repo.policy.checks.cli.imports.style',
        argv=('demo.py',),
    ),
    RootIssueCliCase(
        'portability.capability_authority',
        'di_effect_tooling.repo.policy.checks.cli.portability.capability_authority',
    ),
    RootIssueCliCase(
        'portability.module_boundary',
        'di_effect_tooling.repo.policy.checks.cli.portability.module_boundary',
    ),
    RootIssueCliCase(
        'portability.public_api',
        'di_effect_tooling.repo.policy.checks.cli.portability.public_api',
    ),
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


def _declared_check(module: object, check_attr: str = 'CLI_CHECK') -> RootIssueCheck:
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


def _expected_hint(check: RootIssueCheck) -> Optional[str]:
    if check.hint is not None:
        return check.hint
    if check.hint_provider is None:
        return None
    return check.hint_provider()


def _expected_rows(check: RootIssueCheck, root: Path) -> Tuple[Tuple[str, object], ...]:
    if check.rows_provider is not None:
        return tuple(check.rows_provider(root))
    return tuple(check.rows)


def _patch_check_runtime(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    check_attr: str,
    tmp_path: Path,
    issues: Optional[List[str]],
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


def _run_declared_check(module: object, check_attr: str, argv: Tuple[str, ...]) -> int:
    """Invoke a declared root-issue check through its declaration."""
    check = _declared_check(module, check_attr)
    return check.run(list(argv))


def _check_report_module(module: object, check_attr: str) -> SimpleNamespace:
    return SimpleNamespace(CLI_CHECK=getattr(module, check_attr))


def _patch_scoped_runtime(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    tmp_path: Path,
    result: ScopedIssueCliResult,
    *,
    captured: Optional[Dict[str, object]] = None,
) -> ScopedIssueCheck:
    """Patch one scoped issue CLI declaration while preserving the public module surface."""
    check = vars(module)['CLI_CHECK']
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
    monkeypatch.setattr(module, 'CLI_CHECK', patched)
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
    typed_entries = cast(Dict[str, object], entries)
    assert typed_entries['demo'] == {'fingerprint': 'fresh', 'repo_state': repo_state}


@pytest.mark.parametrize('case', SCOPED_CASES, ids=lambda case: case.name)
def test_declared_scoped_issue_cli_binds_changed_scope_arguments(
    case: ScopedIssueCliCase,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """A declared scoped issue check receives the standard changed-scope arguments once."""
    module = import_module(case.module_path)
    captured: Dict[str, object] = {}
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

    monkeypatch.setattr(
        module, 'CLI_CHECK', evolve(module.CLI_CHECK, collect_result=_blocked_collect)
    )

    assert module.main(['--help']) == 0

    assert_usage_report(reports, module)
    assert '--changed-only' in reports[0][0]
