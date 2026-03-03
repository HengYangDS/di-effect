"""Tests for scripts.maintenance.style_opportunity_autopilot."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.root import repo_root
from scripts.maintenance import style_opportunity_autopilot

# ============================================================================
# Tests
# ============================================================================


def test_classify_config_issues_extracts_inline_array_opportunity():
    root = repo_root()
    scope = [root / '.config/lint']
    issues = [
        '.config/lint/toml/taplo.toml:8 inline arrays with >= 2 items must be multiline',
        'taplo trailing_comma must match .config/lint/toml/format-style.toml [trailing_comma]',
    ]
    opportunities, blockers = style_opportunity_autopilot._classify_config_issues(  # noqa: SLF001
        issues,
        scope,
    )
    assert len(opportunities) == 1
    assert opportunities[0]['kind'] == 'lint-toml-inline-array'
    assert opportunities[0]['path'] == '.config/lint/toml/taplo.toml'
    assert len(blockers) == 1


def test_parse_mdformat_unformatted_files_filters_scope():
    root = repo_root()
    scope = [root / '.config/lint']
    inside = root / '.config/lint/toml/README.md'
    outside = root / 'README.md'
    stdout = '\n'.join(
        [
            f'File "{inside}" is not formatted.',
            f'File "{outside}" is not formatted.',
        ]
    )
    opportunities = style_opportunity_autopilot._parse_mdformat_unformatted_files(  # noqa: SLF001
        stdout,
        '',
        root=root,
        scope_paths=scope,
    )
    assert len(opportunities) == 1
    assert opportunities[0]['path'] == '.config/lint/toml/README.md'
    assert opportunities[0]['kind'] == 'markdown-not-formatted'


def test_resolve_scope_paths_deduplicates_entries():
    root = repo_root()
    scopes = style_opportunity_autopilot._resolve_scope_paths(  # noqa: SLF001
        root,
        ['.config/lint', '.config/lint', str(root / '.config/lint')],
    )
    assert len(scopes) == 1
    assert scopes[0] == (root / '.config/lint').resolve()


def test_path_in_scope_matches_nested_file():
    root = repo_root()
    scope = [root / '.config/lint']
    assert style_opportunity_autopilot._path_in_scope(  # noqa: SLF001
        root,
        Path('.config/lint/toml/taplo.toml'),
        scope,
    )
    assert not style_opportunity_autopilot._path_in_scope(  # noqa: SLF001
        root,
        Path('README.md'),
        scope,
    )
