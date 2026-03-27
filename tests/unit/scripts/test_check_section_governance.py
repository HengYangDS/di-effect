"""Tests for scripts.checks.check_section_governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional
from typing import Tuple

from scripts.checks import check_section_governance as module
from scripts.checks import section_governance_policy as governance_policy

# ============================================================================
# Helpers
# ============================================================================


def _rules() -> module.RuleSet:
    return module.RuleSet(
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
    patterns: Tuple[str, ...] = (),
    files: Tuple[str, ...] = (),
    divider_char: Optional[str] = None,
    divider_length: Optional[int] = None,
    min_section_blocks: int = 0,
) -> module.Profile:
    return module.Profile(
        name=name,
        patterns=patterns,
        files=files,
        divider_char=divider_char,
        divider_length=divider_length,
        min_section_blocks=min_section_blocks,
        required_sections=(),
        section_order=(),
        bootstrap_sections=(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_normalize_lines_fixes_header_spacing_blank_lines_and_trailing_whitespace():
    lines = [
        '# ============',
        '',
        '#   Sample Section   ',
        '# ============',
        'value = 1   ',
    ]
    normalized = module._normalize_lines(lines, _rules(), _profile())  # noqa: SLF001
    assert normalized == [
        '# ============',
        '# Sample Section',
        '# ============',
        'value = 1',
    ]


def test_collect_issues_reports_min_section_blocks():
    issues = module._collect_issues(  # noqa: SLF001
        ['value = 1'],
        _rules(),
        _profile(min_section_blocks=1),
    )
    assert any('expected at least 1 section block' in issue for issue in issues)


def test_collect_issues_reports_profile_divider_length_violation():
    issues = module._collect_issues(  # noqa: SLF001
        ['# ============', '# Section', '# ============'],
        _rules(),
        _profile(divider_char='=', divider_length=20),
    )
    assert any('divider length should be 20' in issue for issue in issues)


def test_resolve_profile_prefers_specific_file_match():
    specific = _profile(name='specific', files=('scripts/checks/check_section_governance.py',))
    generic = _profile(name='generic', patterns=('**/*.py',))
    policy = module.Policy(
        include_globs=('*', '**/*'),
        exclude_globs=(),
        markdown_suffixes=('.md',),
        rules=_rules(),
        profiles=(specific, generic),
        fallback_profile=module._FALLBACK_PROFILE,  # noqa: SLF001
    )
    resolved = module._resolve_profile(  # noqa: SLF001
        'scripts/checks/check_section_governance.py',
        policy,
        set(),
    )
    assert resolved is specific


def test_filter_targets_excludes_markdown(tmp_path: Path):
    py_path = tmp_path / 'demo.py'
    md_path = tmp_path / 'README.md'
    py_path.write_text('print(1)\n', encoding='utf-8')
    md_path.write_text('# docs\n', encoding='utf-8')

    policy = module.Policy(
        include_globs=('*', '**/*'),
        exclude_globs=(),
        markdown_suffixes=('.md', '.markdown', '.mdx'),
        rules=_rules(),
        profiles=(),
        fallback_profile=module._FALLBACK_PROFILE,  # noqa: SLF001
    )
    filtered = module._filter_targets(tmp_path, [py_path, md_path], policy)  # noqa: SLF001
    assert [path.name for path in filtered] == ['demo.py']


def test_analyze_file_fix_rewrites_content(tmp_path: Path):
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

    result = module._analyze_file(  # noqa: SLF001
        path,
        tmp_path,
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


def test_build_atlas_summary_counts():
    results = [
        module._FileResult(  # noqa: SLF001
            path='a.py',
            profile='python',
            section_blocks=2,
            issues=(),
            updated=False,
        ),
        module._FileResult(  # noqa: SLF001
            path='b.py',
            profile='python',
            section_blocks=1,
            issues=('1: trailing whitespace',),
            updated=True,
        ),
    ]
    atlas = module._build_atlas(  # noqa: SLF001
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


def test_normalize_lines_bootstraps_missing_sections():
    profile = module.Profile(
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
    normalized = module._normalize_lines(  # noqa: SLF001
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


def test_apply_exceptions_suppresses_matching_rule():
    result = module._FileResult(  # noqa: SLF001
        path='demo.py',
        profile='python',
        section_blocks=1,
        issues=('1: trailing whitespace',),
        issue_codes=('trailing_whitespace',),
        updated=False,
    )
    exception = module.SectionException(
        path='demo.py',
        owner='owner',
        reason='reason',
        expires_on=module.datetime.now(module.timezone.utc).date(),  # noqa: DTZ005
        profiles=('python',),
        rules=('trailing_whitespace',),
    )
    filtered, suppressed = module._apply_exceptions([result], [exception])  # noqa: SLF001
    assert suppressed == 1
    assert filtered[0].issues == ()


def test_compare_baseline_detects_regression():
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
    compare, issues = module._compare_baseline(summary, baseline)  # noqa: SLF001
    assert compare['has_regression'] is True
    assert any('violating_files' in issue for issue in issues)


def test_parse_args_defaults_use_policy_paths():
    args, code = module._parse_args([])  # noqa: SLF001
    assert code == 0
    assert args.config == module.SECTION_GOVERNANCE_CONFIG_DEFAULT_PATH
    assert args.exceptions == module.SECTION_GOVERNANCE_EXCEPTIONS_DEFAULT_PATH
    assert args.trend_baseline is None


def test_load_exceptions_tolerates_missing_default_registry(tmp_path: Path):
    default_path = tmp_path / '.config' / 'tooling' / 'repo' / 'section_governance_exceptions.toml'

    entries, issues = governance_policy._load_exceptions(  # noqa: SLF001
        default_path,
        default_path=default_path,
    )

    assert entries == ()
    assert issues == ()


def test_load_exceptions_reports_missing_custom_registry(tmp_path: Path):
    default_path = tmp_path / '.config' / 'tooling' / 'repo' / 'section_governance_exceptions.toml'
    custom_path = tmp_path / 'custom' / 'exceptions.toml'

    entries, issues = governance_policy._load_exceptions(  # noqa: SLF001
        custom_path,
        default_path=default_path,
    )

    assert entries == ()
    assert any('missing exception registry' in issue for issue in issues)


def test_main_fail_on_regression_requires_baseline_without_policy_default(monkeypatch):
    monkeypatch.setattr(
        module,
        '_parse_args',
        lambda _argv: (
            SimpleNamespace(
                dry_run=False,
                fix=False,
                init_missing_sections=False,
                fail_on_regression=True,
                trend_baseline=None,
            ),
            0,
        ),
    )
    monkeypatch.setattr(module, 'SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH', None)

    assert module.main([]) == 2


def test_main_fail_on_regression_uses_policy_default_baseline(monkeypatch, tmp_path: Path):
    baseline_rel = 'resources/locks/section-governance.baseline.json'
    baseline_path = tmp_path / baseline_rel
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        '{"summary": {"violating_files": 0, "violations": 0}}\n', encoding='utf-8'
    )

    args = SimpleNamespace(
        dry_run=False,
        fix=False,
        init_missing_sections=False,
        fail_on_regression=True,
        trend_baseline=None,
        changed_only=False,
        base=None,
        head=None,
        config='dummy.toml',
        exceptions='dummy-exceptions.toml',
        atlas_out=None,
        profile=[],
        warn_only=False,
        paths=[],
    )
    monkeypatch.setattr(module, '_parse_args', lambda _argv: (args, 0))
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'SECTION_GOVERNANCE_TREND_BASELINE_DEFAULT_PATH', baseline_rel)
    monkeypatch.setattr(
        module,
        '_load_policy',
        lambda _path: module.Policy(
            include_globs=('**/*',),
            exclude_globs=(),
            markdown_suffixes=('.md',),
            rules=_rules(),
            profiles=(),
            fallback_profile=module._FALLBACK_PROFILE,  # noqa: SLF001
        ),
    )
    monkeypatch.setattr(module, '_load_exceptions', lambda _path, default_path=None: ((), ()))
    monkeypatch.setattr(module, '_resolve_candidates', lambda _root, _args: ([], False))
    monkeypatch.setattr(module, '_filter_targets', lambda _root, _cands, _policy: [])
    monkeypatch.setattr(
        module, '_apply_exceptions', lambda results, _exceptions: (list(results), 0)
    )
    monkeypatch.setattr(module, '_compare_baseline', lambda _summary, _payload: ({}, []))

    captured = {}

    def _fake_load_trend_baseline(path: Path):  # noqa: ANN001
        captured['path'] = path
        return {'summary': {'violating_files': 0, 'violations': 0}}, ()

    monkeypatch.setattr(module, '_load_trend_baseline', _fake_load_trend_baseline)

    assert module.main([]) == 0
    assert captured['path'] == baseline_path
