"""Tests for scripts.checks.check_section_headers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_section_headers as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_blank_between_header_and_divider():
    lines = [
        '# ============',
        '# Sample Section',
        '',
        '# ============',
        'value = 1',
    ]
    issues = module._collect_issues(lines)  # noqa: SLF001
    assert any('blank line between section header and divider' in issue for issue in issues)


def test_collect_issues_reports_blank_between_divider_and_header():
    lines = [
        '# ============',
        '',
        '# Sample Section',
        '# ============',
        'value = 1',
    ]
    issues = module._collect_issues(lines)  # noqa: SLF001
    assert any('blank line between divider and section header' in issue for issue in issues)


def test_normalize_lines_fixes_header_spacing_and_trailing_space():
    lines = [
        '# ============',
        '#   Sample Section   ',
        '# ============',
        'value = 1   ',
    ]
    normalized = module._normalize_lines(lines)  # noqa: SLF001
    assert normalized == [
        '# ============',
        '# Sample Section',
        '# ============',
        'value = 1',
    ]


def test_validate_file_fix_rewrites_content(tmp_path: Path):
    path = tmp_path / 'justfile'
    path.write_text(
        '\n'.join(
            [
                '# ============',
                '# Section',
                '',
                '# ============',
                'target:',
                '    @echo ok',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    issues, updated = module._validate_file(path, tmp_path, fix=True)  # noqa: SLF001
    assert updated
    assert any('blank line between section header and divider' in issue for issue in issues)
    assert path.read_text(encoding='utf-8').splitlines() == [
        '# ============',
        '# Section',
        '# ============',
        'target:',
        '    @echo ok',
    ]


def test_default_targets_include_known_root_configs(tmp_path: Path):
    (tmp_path / 'justfile').write_text('target:\n', encoding='utf-8')
    (tmp_path / 'tox.ini').write_text('[tox]\n', encoding='utf-8')
    targets = module._default_targets(tmp_path)  # noqa: SLF001
    names = [path.name for path in targets]
    assert names == ['justfile', 'tox.ini']


def test_default_targets_can_be_overridden_by_section_governance(tmp_path: Path):
    config_dir = tmp_path / '.config' / 'tooling' / 'automation'
    config_dir.mkdir(parents=True)
    (tmp_path / 'pyproject.toml').write_text('[project]\nname="x"\n', encoding='utf-8')
    (tmp_path / 'tox.ini').write_text('[tox]\n', encoding='utf-8')
    (tmp_path / 'justfile').write_text('default:\n    @echo ok\n', encoding='utf-8')
    (config_dir / 'section-governance.toml').write_text(
        '\n'.join(
            [
                '[[profiles]]',
                'name = "root-critical"',
                'files = ["pyproject.toml", "tox.ini"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    targets = module._default_targets(tmp_path)  # noqa: SLF001
    names = [path.name for path in targets]
    assert names == ['pyproject.toml', 'tox.ini']
