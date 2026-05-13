"""Tests for generated ADR/DEC index and dependency-map artifacts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as module
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _record(record_id: str, title: str, *, status: str, reference: str = '') -> str:
    return '\n'.join(
        [
            '# {}: {}'.format(record_id, title),
            '',
            '- **Status**: {}'.format(status),
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Record Review Date**: 2026-05-13',
            '',
            reference,
            '',
        ]
    )


def _seed_family(root: Path, prefix: str, readme_tail: str, map_head: str, map_tail: str) -> None:
    lower = prefix.lower()
    base = root / 'docs' / lower
    _write(
        base / 'accepted' / '{}-001-alpha.md'.format(lower),
        _record(
            '{}-001'.format(prefix),
            'Alpha',
            status='Accepted',
            reference='See {}-002.'.format(prefix),
        ),
    )
    _write(
        base / 'archive' / '{}-002-beta.md'.format(lower),
        _record('{}-002'.format(prefix), 'Beta', status='Superseded'),
    )
    _write(
        base / 'README.md',
        '\n'.join(['# {} Index'.format(prefix), '', '## Index', '', 'stale', '', readme_tail]),
    )
    _write(
        base / '{}-dependency-map.md'.format(lower),
        '\n'.join([map_head, '', 'stale', '', map_tail]),
    )


def _seed_artifact_tree(root: Path) -> None:
    _seed_family(root, 'ADR', '---\n\n## How to Read', 'By ADR:', '[ref-1]: target.md')
    _seed_family(
        root, 'DEC', '---\n\n## Boundary', '## Reference Map', '---\n\n## Maintenance Notes'
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_artifacts_update_rewrites_indexes_and_maps(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_artifact_tree(tmp_path)
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=True))

    assert exit_code == 0
    assert_check_success(messages, 'Decision artifacts', detail='4 derived artifact(s) updated')
    adr_readme = (tmp_path / 'docs' / 'adr' / 'README.md').read_text(encoding='utf-8')
    dec_map = (tmp_path / 'docs' / 'dec' / 'dec-dependency-map.md').read_text(encoding='utf-8')
    assert '## Index\n\n<!-- decision-record-index:begin -->' in adr_readme
    assert '[ADR-001](accepted/adr-001-alpha.md)' in adr_readme
    assert 'Alpha | 1.0     | 2026-05-12 | 2026-05-13' in adr_readme
    assert '[ADR-002](archive/adr-002-beta.md)' in adr_readme
    assert 'Beta  | 1.0     | 2026-05-12 | 2026-05-13' in adr_readme
    assert '## Reference Map\n\n<!-- decision-dependency-map:begin -->' in dec_map
    assert '[DEC-001](accepted/dec-001-alpha.md) | DEC-002' in dec_map


def test_decision_artifacts_check_reports_stale_generated_blocks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _seed_artifact_tree(tmp_path)
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(TestNamespace(update_derived=False))

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'Decision artifacts')
    assert 'docs/adr/README.md: generated decision index is out of date' in report
    assert 'docs/dec/dec-dependency-map.md: generated dependency map is out of date' in report
