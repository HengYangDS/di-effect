"""Tests for shared decision-record metadata checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_records as module
from di_effect_tooling.docs.quality.decisions.dec_metadata import DEC_METADATA_SPEC
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import capture_lines
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


def _complete_dec() -> str:
    return '\n'.join(
        [
            '---',
            'id: DEC-001-demo',
            'kind: DEC',
            'status: accepted',
            'owner: architecture-committee',
            'date: 2026-05-12',
            'decision_version: 1.0',
            'decision_changed: 2026-05-12',
            'record_reviewed: 2026-05-13',
            'summary: Demo decision.',
            'supersedes:',
            'superseded_by:',
            'links: []',
            '---',
            '',
            '# DEC-001: Demo',
            '',
            '- **Record Review Date**: 2026-05-13',
            '- **Decision Makers**: Architecture Committee | Repository Steward',
            '- **Status**: Accepted',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Scope**: Demo',
            '- **Reference map**: [DEC Index](../README.md)',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Evidence      |',
            '| ------- | ---------- | ------------ | --------------- | ------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Decision body |',
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_change_ledger_requires_latest_row_first() -> None:
    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        '\n'.join(
            [
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Evidence      |',
                '| ------- | ---------- | ------------ | --------------- | ------------- |',
                '| 1.0     | 2026-05-01 | Accepted     | Initial ruling  | Decision body |',
                '| 1.1     | 2026-05-12 | Amended      | Update ruling   | Decision body |',
            ]
        ),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.1',
            'Status': 'Accepted',
        },
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Decision Version 1.1 does not match '
        'Decision Change Ledger latest row 1.0',
        'docs/dec/accepted/dec-001-demo.md: Decision Change Date 2026-05-12 does not match '
        'Decision Change Ledger latest row date 2026-05-01',
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger must list newest versions first; '
        '1.1 follows 1.0',
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger dates must be newest first; '
        '2026-05-12 follows 2026-05-01',
    ]


def test_dependency_map_accepts_slugged_first_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _write(
        tmp_path / 'docs' / 'adr' / 'adr-dependency-map.md',
        '\n'.join(
            [
                '| ADR                  | References |',
                '| -------------------- | ---------- |',
                '| adr-001-immutability | ADR-002    |',
                '| ADR-002-DEMO         | -          |',
            ]
        ),
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    findings = module._dependency_map_findings(  # noqa: SLF001
        path,
        ['ADR-001', 'ADR-002'],
        prefix='ADR',
    )

    assert findings == []


def test_decision_metadata_run_passes_complete_dec_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', _complete_dec())
    _write(
        tmp_path / 'docs' / 'dec' / 'README.md',
        '# DEC Index\n\n[DEC-001](accepted/dec-001-demo.md)\n',
    )
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-dependency-map.md',
        '| DEC     | References |\n| ------- | ---------- |\n| DEC-001 | -          |\n',
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'selected_markdown_paths', lambda *args, **kwargs: [record])

    exit_code = module.run_decision_record_metadata(
        TestNamespace(paths=[]),
        spec=DEC_METADATA_SPEC,
        title='DEC metadata',
    )

    assert exit_code == 0
    assert_check_success(messages, 'DEC metadata', detail='1 DEC primary file(s) checked')
