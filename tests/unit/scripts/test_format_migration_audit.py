"""Tests for scripts.maintenance.format_migration_audit."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import format_migration_audit as audit

# ============================================================================
# Tests
# ============================================================================


def test_resolve_owner_entries_prefers_registry(tmp_path):
    registry = tmp_path / '.config' / 'tooling' / 'repo' / 'owners.toml'
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(
        '\n'.join(
            [
                '[[rules]]',
                'pattern = "packages/**"',
                'owners = ["core-team"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    entries, source, issues = audit._resolve_owner_entries(tmp_path)  # noqa: SLF001
    assert issues == []
    assert source == '.config/tooling/repo/owners.toml'
    assert entries == [('packages/**', ['core-team'])]


def test_build_report_applies_owner_mapping(tmp_path, monkeypatch):
    monkeypatch.setattr(
        audit, 'collect_json_allowlist_violations', lambda _root: ['packages/x.json']
    )
    monkeypatch.setattr(audit, 'collect_json_violations', lambda _root: [])

    report = audit._build_report(  # noqa: SLF001
        tmp_path,
        path_filters=[],
        owner_filters=[],
        owner_entries=[('packages/**', ['core-team'])],
        owners_source='.config/tooling/repo/owners.toml',
        owner_source_issues=[],
    )

    assert report['owners_source'] == '.config/tooling/repo/owners.toml'
    assert report['counts_by_owner']['core-team'] == 1
    assert report['candidates'][0]['owners'] == ['core-team']
