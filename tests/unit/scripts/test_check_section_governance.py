"""Tests for scripts.checks.check_section_governance."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from scripts.checks import check_section_governance as module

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
