"""Tests for section governance helpers and CLI orchestration."""

# ============================================================================
# Imports
# ============================================================================

import warnings
from datetime import UTC
from datetime import datetime
from pathlib import Path
from typing import NoReturn

import pytest
from click.testing import CliRunner

import di_effect_tooling.repo.section_governance.cli.sections as cli_module
import di_effect_tooling.repo.section_governance.policy.loading as governance_policy
import di_effect_tooling.repo.section_governance.runtime.exceptions as governance_exceptions
import di_effect_tooling.repo.section_governance.runtime.governed_file as governed_file
import di_effect_tooling.repo.section_governance.runtime.reporting as governance_reporting
import di_effect_tooling.repo.section_governance.runtime.targets as governance_targets
from di_effect_tooling.cli.runtime_support.entrypoint import get_typer_command
from di_effect_tooling.repo.section_governance.model.candidates import CandidateFile
from di_effect_tooling.repo.section_governance.model.exception import SectionException
from di_effect_tooling.repo.section_governance.model.policy import Policy
from di_effect_tooling.repo.section_governance.model.results import FileResult
from di_effect_tooling.repo.section_governance.model.rules import Profile
from di_effect_tooling.repo.section_governance.model.rules import RuleSet
from tests._cli_output import invoke_with_stable_terminal
from tests._cli_output import unwrapped_plain_output
from tests._factories import capture_write_text_path
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _rules() -> RuleSet:
    return RuleSet(
        trim_trailing_whitespace=True,
        normalize_header_prefix_space=True,
        forbid_blank_between_divider_and_header=True,
        forbid_blank_between_header_and_divider=True,
        normalize_final_newline=True,
        enforce_consistent_divider_style=True,
        min_divider_length=10,
        allowed_divider_chars=('=', '-'),
    )


def _profile(
    *,
    name: str = 'test',
    patterns: tuple[str, ...] = (),
    files: tuple[str, ...] = (),
    exclude_files: tuple[str, ...] = (),
    exclude_patterns: tuple[str, ...] = (),
    route_exclusive: bool = False,
    divider_char: str | None = None,
    divider_length: int | None = None,
    min_section_blocks: int = 0,
) -> Profile:
    return Profile(
        name=name,
        patterns=patterns,
        files=files,
        exclude_files=exclude_files,
        exclude_patterns=exclude_patterns,
        route_exclusive=route_exclusive,
        divider_char=divider_char,
        divider_length=divider_length,
        min_section_blocks=min_section_blocks,
        required_sections=(),
        section_order=(),
        bootstrap_sections=(),
    )


def _fallback_profile() -> Profile:
    return _profile(name='fallback')


def _policy(
    *,
    profiles: tuple[Profile, ...] = (),
    markdown_suffixes: tuple[str, ...] = ('.md',),
    trend_baseline_path: str | None = None,
) -> Policy:
    return Policy(
        include_globs=('*', '**/*'),
        exclude_globs=(),
        markdown_suffixes=markdown_suffixes,
        rules=_rules(),
        profiles=profiles,
        fallback_profile=_fallback_profile(),
        trend_baseline_path=trend_baseline_path,
    )


def _options(**overrides: object) -> cli_module.SectionGovernanceOptions:
    defaults = {
        'fix': False,
        'changed_only': False,
        'base': None,
        'head': None,
        'config': 'dummy.toml',
        'exceptions': 'dummy-exceptions.toml',
        'atlas_out': None,
        'profile': (),
        'warn_only': False,
        'dry_run': False,
        'init_missing_sections': False,
        'trend_baseline': None,
        'fail_on_regression': False,
        'paths': (),
    }
    defaults.update(overrides)
    return cli_module.SectionGovernanceOptions(**defaults)


# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_fixes_header_spacing_blank_lines_and_trailing_whitespace() -> None:
    lines = [
        '# ============',
        '',
        '#   Sample Section   ',
        '# ============',
        'value = 1   ',
    ]
    normalized = governed_file.normalize_lines(lines, _rules(), _profile())
    assert normalized == [
        '# ============',
        '# Sample Section',
        '# ============',
        'value = 1',
    ]


def test_collect_issues_reports_min_section_blocks() -> None:
    issues = governed_file.collect_issues(
        ['value = 1'],
        _rules(),
        _profile(min_section_blocks=1),
    )
    assert any('expected at least 1 section block' in issue for issue in issues)


def test_collect_issues_reports_profile_divider_length_violation() -> None:
    issues = governed_file.collect_issues(
        ['# ============', '# Section', '# ============'],
        _rules(),
        _profile(divider_char='=', divider_length=20),
    )
    assert any('divider length should be 20' in issue for issue in issues)


def test_resolve_profile_prefers_specific_file_match() -> None:
    specific = _profile(
        name='specific',
        files=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py',
        ),
    )
    generic = _profile(name='generic', patterns=('**/*.py',))
    policy = _policy(profiles=(specific, generic))
    resolved = governance_targets.resolve_profile(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py',
        policy,
        set(),
    )
    assert resolved is specific


def test_collect_exclusive_profile_issues_flags_shadowed_special_surface() -> None:
    generic = _profile(name='python', patterns=('**/*.py',))
    dedicated = _profile(name='special', patterns=('special/**/*.py',), route_exclusive=True)
    policy = _policy(profiles=(generic, dedicated))

    issues = governance_targets.collect_exclusive_profile_issues(
        ('special/nested/demo.py',),
        policy,
        set(),
    )

    assert issues == [
        (
            'special/nested/demo.py: expected section-governance profile "special" '
            'but resolved "python"'
        )
    ]


def test_collect_exclusive_profile_issues_respects_selected_profiles() -> None:
    generic = _profile(name='python', patterns=('**/*.py',))
    dedicated = _profile(name='special', patterns=('special/**/*.py',), route_exclusive=True)
    policy = _policy(profiles=(generic, dedicated))

    assert (
        governance_targets.collect_exclusive_profile_issues(
            ('special/nested/demo.py',),
            policy,
            {'python'},
        )
        == []
    )


def test_collect_exclusive_profile_issues_flags_overlapping_exclusive_profiles() -> None:
    first = _profile(name='special-a', patterns=('special/**/*.py',), route_exclusive=True)
    second = _profile(name='special-b', patterns=('special/**/*.py',), route_exclusive=True)
    policy = _policy(profiles=(first, second))

    issues = governance_targets.collect_exclusive_profile_issues(
        ('special/nested/demo.py',),
        policy,
        set(),
    )

    assert issues == [
        (
            'special/nested/demo.py: matches multiple exclusive '
            'section-governance profiles "special-a", "special-b"'
        )
    ]


def test_collect_exclusive_profile_issues_respects_profile_excludes() -> None:
    packages = _profile(
        name='packages',
        patterns=('pkg/**/__init__.py',),
        route_exclusive=True,
    )
    modules = _profile(
        name='modules',
        patterns=('pkg/**/*.py',),
        exclude_patterns=('pkg/**/__init__.py',),
        route_exclusive=True,
    )
    policy = _policy(profiles=(packages, modules))

    assert (
        governance_targets.collect_exclusive_profile_issues(
            ('pkg/nested/__init__.py', 'pkg/nested/module.py'),
            policy,
            set(),
        )
        == []
    )


def test_collect_missing_profile_file_issues_flags_stale_explicit_files(tmp_path: Path) -> None:
    existing = tmp_path / 'packages/demo.py'
    existing.parent.mkdir(parents=True)
    existing.write_text('value = 1\n', encoding='utf-8')
    policy = _policy(
        profiles=(
            _profile(
                name='special',
                files=('packages/demo.py', 'packages/missing.py'),
            ),
        ),
    )

    assert governance_targets.collect_missing_profile_file_issues(tmp_path, policy, set()) == [
        'profile "special" references missing explicit file: packages/missing.py'
    ]


def test_collect_missing_profile_file_issues_respects_selected_profiles(tmp_path: Path) -> None:
    policy = _policy(
        profiles=(
            _profile(name='selected', files=('selected/missing.py',)),
            _profile(name='ignored', files=('ignored/missing.py',)),
        ),
    )

    assert governance_targets.collect_missing_profile_file_issues(
        tmp_path,
        policy,
        {'selected'},
    ) == ['profile "selected" references missing explicit file: selected/missing.py']


def test_filter_targets_excludes_markdown(tmp_path: Path) -> None:
    py_path = tmp_path / 'demo.py'
    md_path = tmp_path / 'README.md'
    py_path.write_text('print(1)\n', encoding='utf-8')
    md_path.write_text('# docs\n', encoding='utf-8')

    policy = _policy(markdown_suffixes=('.md', '.markdown', '.mdx'))
    filtered = governance_targets.filter_targets(
        [
            CandidateFile(path=py_path, rel_path='demo.py'),
            CandidateFile(path=md_path, rel_path='README.md'),
        ],
        policy,
    )
    assert [entry.rel_path for entry in filtered] == ['demo.py']


def test_filter_targets_avoids_resolve_for_repo_candidates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    py_path = tmp_path / 'demo.py'
    py_path.write_text('print(1)\n', encoding='utf-8')
    policy = _policy(markdown_suffixes=('.md', '.markdown', '.mdx'))
    calls = []

    def _unexpected_resolve(self: Path, *args: object, **kwargs: object) -> NoReturn:
        calls.append(str(self))
        raise AssertionError('resolve should not be called')

    monkeypatch.setattr(type(py_path), 'resolve', _unexpected_resolve)

    filtered = governance_targets.filter_targets(
        [CandidateFile(path=py_path, rel_path='demo.py')],
        policy,
    )

    assert [entry.path for entry in filtered] == [py_path]
    assert calls == []


def test_run_prepares_cli_args_before_building_options(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    ctx = TestNamespace()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return TestNamespace(**kwargs)

    def _fake_run(options: object) -> int:
        calls['options'] = options
        return 17

    monkeypatch.setattr(cli_module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(cli_module, '_run', _fake_run)

    exit_code = cli_module.run(
        ctx=ctx,
        fix=True,
        changed_only=True,
        base='origin/dev',
        head='HEAD',
        policy_config='policy.toml',
        exceptions='exceptions.toml',
        atlas_out='var/atlas.json',
        profile=['python', 'hooks'],
        warn_only=True,
        dry_run=True,
        init_missing_sections=True,
        trend_baseline='var/trend.json',
        fail_on_regression=True,
        paths=[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py'
        ],
        config_path='tooling.toml',
        config_section='di_effect_tooling.repo.section_governance.cli.sections',
        log_json=True,
    )

    assert exit_code == 17
    assert calls['ctx'] is ctx
    assert calls['prepare_kwargs']['script_path'] == Path(cli_module.__file__)
    assert calls['options'] == cli_module.SectionGovernanceOptions(
        fix=True,
        changed_only=True,
        base='origin/dev',
        head='HEAD',
        config='policy.toml',
        exceptions='exceptions.toml',
        atlas_out='var/atlas.json',
        profile=('python', 'hooks'),
        warn_only=True,
        dry_run=True,
        init_missing_sections=True,
        trend_baseline='var/trend.json',
        fail_on_regression=True,
        paths=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py',
        ),
    )


def test_analyze_file_fix_rewrites_content(tmp_path: Path) -> None:
    path = tmp_path / 'sample.py'
    path.write_text(
        '\n'.join(
            [
                '# ============',
                '#   Section   ',
                '',
                '# ============',
                'value = 1   ',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    result = governed_file.analyze_file(
        path,
        'sample.py',
        _rules(),
        _profile(),
        fix=True,
    )
    assert result.updated is True
    assert result.issues == ()
    assert path.read_text(encoding='utf-8').splitlines() == [
        '# ============',
        '# Section',
        '# ============',
        'value = 1',
    ]


def test_analyze_file_fix_uses_write_text_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / 'sample.py'
    path.write_text(
        '\n'.join(
            [
                '# ============',
                '#   Section   ',
                '',
                '# ============',
                'value = 1   ',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    captured = {}

    monkeypatch.setattr(
        governed_file,
        'write_text_path',
        capture_write_text_path(captured, content_key='payload', coerce_path=True),
    )

    result = governed_file.analyze_file(
        path,
        'sample.py',
        _rules(),
        _profile(),
        fix=True,
    )

    assert result.updated is True
    assert captured['path'] == path
    assert captured['payload'] == '# ============\n# Section\n# ============\nvalue = 1\n'
    assert captured['kwargs'] == {'encoding': 'utf-8'}


def test_analyze_file_check_skips_normalization(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / 'sample.py'
    path.write_text('# ============\n#  Imports\n# ============\n', encoding='utf-8')

    def _unexpected_normalize(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('normalize_lines should not run during check-only analysis')

    monkeypatch.setattr(governed_file, 'normalize_lines', _unexpected_normalize)

    result = governed_file.analyze_file(
        path,
        'sample.py',
        _rules(),
        _profile(),
        fix=False,
    )

    assert result.updated is False
    assert any(
        'header text must use single-space comment prefix' in issue for issue in result.issues
    )


def test_build_atlas_summary_counts() -> None:
    results = [
        FileResult(
            path='a.py',
            profile='python',
            section_blocks=2,
            issues=(),
            updated=False,
        ),
        FileResult(
            path='b.py',
            profile='python',
            section_blocks=1,
            issues=('1: trailing whitespace',),
            updated=True,
        ),
    ]
    atlas = governance_reporting.build_atlas(
        config_path=Path('.config/tooling/repo/section_governance.toml'),
        exceptions_path=Path('.config/tooling/repo/section_governance_exceptions.toml'),
        changed_only=False,
        fallback_from_changed_only=False,
        selected_profiles=[],
        results=results,
        trend_baseline_path=None,
        trend_compare=None,
    )
    assert atlas['summary']['files'] == 2
    assert atlas['summary']['sectioned_files'] == 2
    assert atlas['summary']['violating_files'] == 1
    assert atlas['summary']['violations'] == 1
    assert atlas['summary']['updated_files'] == 1


def test_normalize_lines_bootstraps_missing_sections() -> None:
    profile = Profile(
        name='python',
        patterns=('**/*.py',),
        files=(),
        divider_char='=',
        divider_length=12,
        min_section_blocks=0,
        required_sections=(),
        section_order=(),
        bootstrap_sections=('Imports', 'Main'),
    )
    normalized = governed_file.normalize_lines(
        ['value = 1'],
        _rules(),
        profile,
        init_missing_sections=True,
    )
    assert normalized[:7] == [
        '# ============',
        '# Imports',
        '# ============',
        '',
        '# ============',
        '# Main',
        '# ============',
    ]


def test_apply_exceptions_suppresses_matching_rule() -> None:
    result = FileResult(
        path='demo.py',
        profile='python',
        section_blocks=1,
        issues=('1: trailing whitespace',),
        issue_codes=('trailing_whitespace',),
        updated=False,
    )
    exception = SectionException(
        path='demo.py',
        owner='owner',
        reason='reason',
        expires_on=datetime.now(UTC).date(),  # noqa: DTZ005
        profiles=('python',),
        rules=('trailing_whitespace',),
    )
    filtered, suppressed = governance_exceptions.apply_exceptions([result], [exception])
    assert suppressed == 1
    assert filtered[0].issues == ()


def test_compare_baseline_detects_regression() -> None:
    summary = {
        'violating_files': 2,
        'violations': 5,
    }
    baseline = {
        'summary': {
            'violating_files': 1,
            'violations': 5,
        }
    }
    compare, issues = governance_reporting.compare_baseline(summary, baseline)
    assert compare['has_regression'] is True
    assert any('violating_files' in issue for issue in issues)


def test_resolve_candidates_avoids_resolve_for_tracked_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / 'tracked.py'
    path.write_text('value = 1\n', encoding='utf-8')
    calls = []

    def _unexpected_resolve(self: Path, *args: object, **kwargs: object) -> NoReturn:
        calls.append(str(self))
        raise AssertionError('resolve should not be called')

    monkeypatch.setattr(
        governance_targets,
        'git_ls_files',
        lambda _root, _pathspecs, include_untracked=False, suffixes=None: [path],
    )
    monkeypatch.setattr(type(path), 'resolve', _unexpected_resolve)

    candidates, fallback = governance_targets.resolve_candidates(
        tmp_path,
        TestNamespace(paths=[], changed_only=False),
    )

    assert len(candidates) == 1
    assert candidates[0].path == path
    assert candidates[0].rel_path == 'tracked.py'
    assert fallback is False
    assert calls == []


def test_resolve_candidates_avoids_relative_to_for_tracked_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / 'tracked.py'
    path.write_text('value = 1\n', encoding='utf-8')
    calls = []

    def _unexpected_relative_to(self: Path, *args: object, **kwargs: object) -> NoReturn:
        calls.append(str(self))
        raise AssertionError('relative_to should not be called')

    monkeypatch.setattr(
        governance_targets,
        'git_ls_files',
        lambda _root, _pathspecs, include_untracked=False, suffixes=None: [path],
    )
    monkeypatch.setattr(type(path), 'relative_to', _unexpected_relative_to)

    candidates, fallback = governance_targets.resolve_candidates(
        tmp_path,
        TestNamespace(paths=[], changed_only=False),
    )

    assert len(candidates) == 1
    assert candidates[0].path == path
    assert candidates[0].rel_path == 'tracked.py'
    assert fallback is False
    assert calls == []


def test_load_exceptions_tolerates_missing_default_registry(tmp_path: Path) -> None:
    default_path = tmp_path / '.config' / 'tooling' / 'repo' / 'section_governance_exceptions.toml'

    entries, issues = governance_policy.load_exceptions(
        default_path,
        default_path=default_path,
    )

    assert entries == ()
    assert issues == ()


def test_load_exceptions_reports_missing_custom_registry(tmp_path: Path) -> None:
    default_path = tmp_path / '.config' / 'tooling' / 'repo' / 'section_governance_exceptions.toml'
    custom_path = tmp_path / 'custom' / 'exceptions.toml'

    entries, issues = governance_policy.load_exceptions(
        custom_path,
        default_path=default_path,
    )

    assert entries == ()
    assert any('missing exception registry' in issue for issue in issues)


def test_help_uses_distinct_policy_config_option_without_duplicate_warning() -> None:
    runner = CliRunner()
    command = get_typer_command(cli_module.app)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        result = invoke_with_stable_terminal(runner, command, ['--help'])

    assert result.exit_code == 0
    output = unwrapped_plain_output(result.output)
    assert '--policy-config' in output
    assert '--config ' in output
    assert '--check' not in output
    assert not any(
        'parameter --config is used more than once' in str(item.message).lower() for item in caught
    )


def test_retired_check_option_is_rejected() -> None:
    runner = CliRunner()
    command = get_typer_command(cli_module.app)

    result = invoke_with_stable_terminal(runner, command, ['--check'])

    assert result.exit_code != 0
    assert 'No such option' in unwrapped_plain_output(result.output)


def test_run_fail_on_regression_requires_baseline_without_policy_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        cli_module,
        'load_policy',
        lambda _path: _policy(),
    )

    assert cli_module._run(_options(fail_on_regression=True)) == 2  # noqa: SLF001


def test_run_fail_on_regression_uses_policy_default_baseline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    baseline_rel = 'resources/locks/section-governance.baseline.json'
    baseline_path = tmp_path / baseline_rel
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        '{"summary": {"violating_files": 0, "violations": 0}}\n', encoding='utf-8'
    )

    monkeypatch.setattr(cli_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        cli_module,
        'load_policy',
        lambda _path: _policy(trend_baseline_path=baseline_rel),
    )
    monkeypatch.setattr(cli_module, 'load_exceptions', lambda _path, default_path=None: ((), ()))
    monkeypatch.setattr(cli_module, 'resolve_candidates', lambda _root, _args: ([], False))
    monkeypatch.setattr(cli_module, 'filter_targets', lambda _cands, _policy: [])
    monkeypatch.setattr(
        cli_module,
        'apply_exceptions',
        lambda results, _exceptions: (list(results), 0),
    )
    monkeypatch.setattr(cli_module, 'compare_baseline', lambda _summary, _payload: ({}, []))

    captured = {}

    def _fake_load_trend_baseline(path: Path) -> object:  # noqa: ANN001
        captured['path'] = path
        return {'summary': {'violating_files': 0, 'violations': 0}}, ()

    monkeypatch.setattr(cli_module, 'load_trend_baseline', _fake_load_trend_baseline)

    assert cli_module._run(_options(fail_on_regression=True)) == 0  # noqa: SLF001
    assert captured['path'] == baseline_path
