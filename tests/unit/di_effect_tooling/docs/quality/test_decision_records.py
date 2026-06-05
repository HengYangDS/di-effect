"""Tests for shared decision-record metadata checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_records as module
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    require_decision_record_metadata_spec,
)
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================

ADR_METADATA_SPEC = require_decision_record_metadata_spec('ADR')
DEC_METADATA_SPEC = require_decision_record_metadata_spec('DEC')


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
            '- **Decision Makers**: Architecture Committee | Repository Steward',
            '- **Status**: Accepted',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Record Review Date**: 2026-05-13',
            '- **Scope**: Demo',
            '- **Reference map**: [DEC Index](../dec-index.md)',
            '',
            '## Context',
            '',
            'Why this decision exists.',
            '',
            '## Decision',
            '',
            'What this decision requires.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Context](#context) + [Decision](#decision) |',
            '',
        ]
    )


def _adr_without_frontmatter() -> str:
    return '\n'.join(
        [
            '# ADR-001: Demo',
            '',
            '- **Record Review Date**: 2026-05-13',
            '- **Decision Makers**: Architecture Committee | Tech Lead',
            '- **Priority**: P0',
            '- **Status**: Accepted',
            '- **Decision Date**: 2026-05-12',
            '- **Decision Version**: 1.0',
            '- **Decision Change Date**: 2026-05-12',
            '- **Scope**: Demo',
            '- **Constraints**: See [Constraints](#constraints)',
            '- **Reference map**: [ADR Index](../adr-index.md)',
            '',
            '## Problem Statement',
            '',
            'Why this decision exists.',
            '',
            '## Decision',
            '',
            'What this decision requires.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                                        |',
            '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | --------------------------------------------------------------- |',
            '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |',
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
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
                '| 1.0     | 2026-05-01 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Context](#context) + [Decision](#decision) |',
                '| 1.1     | 2026-05-12 | Amended      | Update ruling   | Changes active ruling while preserving the decision identity.  | [Context](#context) + [Decision](#decision) |',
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


def test_decision_change_ledger_rejects_generic_evidence() -> None:
    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        '\n'.join(
            [
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence      |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------- |',
                '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | Decision body |',
            ]
        ),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.0',
            'Status': 'Accepted',
        },
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger evidence must identify '
        'concrete body, spec, proof, registry, or review evidence',
    ]


def test_decision_change_ledger_rejects_five_cell_rows() -> None:
    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        '\n'.join(
            [
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact | Evidence |',
                '| ------- | ---------- | ------------ | --------------- | ------ | -------- |',
                (
                    '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | '
                    '[Context](#context) + [Decision](#decision) |'
                ),
            ]
        ),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.0',
            'Status': 'Accepted',
        },
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: malformed Decision Change Ledger row',
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger must contain at least one version row',
    ]


def test_decision_change_ledger_rejects_underspecific_evidence() -> None:
    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        '\n'.join(
            [
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence              |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | --------------------- |',
                '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Decision](#decision) |',
            ]
        ),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.0',
            'Status': 'Accepted',
        },
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger evidence must not point only '
        'at a broad record section',
    ]


def test_decision_change_ledger_rejects_unresolved_evidence_reference(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        '\n'.join(
            [
                '## Context',
                '',
                'Context text.',
                '',
                '## Decision',
                '',
                'Decision text.',
                '',
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
                '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Missing](#missing) + docs/missing-proof.md |',
            ]
        ),
    )

    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        record.read_text(encoding='utf-8'),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.0',
            'Status': 'Accepted',
        },
        root=tmp_path,
        record_path=record,
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger evidence reference '
        '[Missing](#missing) anchor #missing does not exist',
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger evidence reference '
        'docs/missing-proof.md does not exist',
    ]


def test_decision_change_ledger_rejects_generic_authority_delta() -> None:
    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        '\n'.join(
            [
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
                '| 1.0     | 2026-05-12 | Accepted     | record update   | Establishes initial decision authority for the declared scope. | [Context](#context) + [Decision](#decision) |',
            ]
        ),
        {
            'Decision Change Date': '2026-05-12',
            'Decision Version': '1.0',
            'Status': 'Accepted',
        },
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Decision Change Ledger authority delta must describe '
        'the concrete authority change',
    ]


def test_decision_change_ledger_requires_mechanized_evidence_kind(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        '\n'.join(
            [
                '## Context',
                '',
                'Context text.',
                '',
                '## Decision',
                '',
                'Decision text.',
                '',
                '## Decision Change Ledger',
                '',
                '| Version | Date       | Change Class | Authority Delta | Impact                                                         | Evidence                                    |',
                '| ------- | ---------- | ------------ | --------------- | -------------------------------------------------------------- | ------------------------------------------- |',
                '| 1.1     | 2026-05-13 | Mechanized   | Mechanize guard | Binds the ruling to enforcement, generated surfaces, or proof. | [Context](#context) + [Decision](#decision) |',
                '| 1.0     | 2026-05-12 | Accepted     | Initial ruling  | Establishes initial decision authority for the declared scope. | [Context](#context) + [Decision](#decision) |',
            ]
        ),
    )

    findings = module.decision_change_ledger_findings(
        'docs/dec/accepted/dec-001-demo.md',
        record.read_text(encoding='utf-8'),
        {
            'Decision Change Date': '2026-05-13',
            'Decision Version': '1.1',
            'Status': 'Accepted',
        },
        root=tmp_path,
        record_path=record,
    )

    assert findings == [
        'docs/dec/accepted/dec-001-demo.md: Mechanized ledger evidence must include code, spec, proof, registry, generated-artifact, or specific body evidence',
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
        '# DEC Records\n\n[DEC Index](dec-index.md)\n',
    )
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-index.md',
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


def test_decision_metadata_requires_complete_frontmatter_schema(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec().replace('superseded_by:\n', ''),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert 'docs/dec/accepted/dec-001-demo.md: frontmatter superseded_by must be declared' in (
        findings
    )


def test_decision_metadata_requires_canonical_frontmatter_order(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec().replace(
            'id: DEC-001-demo\nkind: DEC\n',
            'kind: DEC\nid: DEC-001-demo\n',
        ),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert any('frontmatter fields must appear in canonical order' in item for item in findings)


def test_decision_metadata_requires_canonical_body_metadata_order(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec()
        .replace(
            '- **Decision Makers**: Architecture Committee | Repository Steward\n',
            '- **Record Review Date**: 2026-05-13\n'
            '- **Decision Makers**: Architecture Committee | Repository Steward\n',
        )
        .replace(
            '- **Record Review Date**: 2026-05-13\n- **Scope**: Demo\n', '- **Scope**: Demo\n'
        ),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert (
        'docs/dec/accepted/dec-001-demo.md: body metadata fields must appear in canonical order: '
        'Decision Makers, Status, Decision Date, Decision Version, Decision Change Date, '
        'Record Review Date, Supersedes, Superseded By, Scope, Reference map'
    ) in findings


def test_decision_metadata_requires_frontmatter_h1_gap(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec().replace(
            'links: []\n---\n\n# DEC-001: Demo', 'links: []\n---\n# DEC-001: Demo'
        ),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert (
        'docs/dec/accepted/dec-001-demo.md: frontmatter block must be followed by one blank line before H1'
        in findings
    )


def test_decision_metadata_frontmatter_must_mirror_body_date(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec().replace('date: 2026-05-12', 'date: 2026-05-11'),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert (
        'docs/dec/accepted/dec-001-demo.md: frontmatter date 2026-05-11 does not match '
        'Decision Date 2026-05-12'
    ) in findings


def test_decision_metadata_rejects_legacy_frontmatter_casing(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec().replace('status: accepted', 'Status: accepted'),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert (
        'docs/dec/accepted/dec-001-demo.md: frontmatter field Status must be lowercase status'
        in (findings)
    )


def test_decision_metadata_normalizes_frontmatter_supersession_paths(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec()
        .replace('supersedes:', 'supersedes: docs/dec/archive/dec-002-old.md')
        .replace('- **Scope**: Demo', '- **Supersedes**: DEC-002\n- **Scope**: Demo'),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert not any(
        'frontmatter supersedes must match metadata Supersedes' in item for item in findings
    )


def test_decision_metadata_rejects_frontmatter_supersession_drift(tmp_path: Path) -> None:
    record = _write(
        tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md',
        _complete_dec()
        .replace('supersedes:', 'supersedes: DEC-003')
        .replace('- **Scope**: Demo', '- **Supersedes**: DEC-002\n- **Scope**: Demo'),
    )

    findings = module._primary_record_findings(  # noqa: SLF001
        tmp_path,
        DEC_METADATA_SPEC,
        record,
    )

    assert (
        'docs/dec/accepted/dec-001-demo.md: frontmatter supersedes must match metadata Supersedes'
        in findings
    )


def test_adr_metadata_requires_canonical_frontmatter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = _write(
        tmp_path / 'docs' / 'adr' / 'accepted' / 'adr-001-demo.md',
        _adr_without_frontmatter(),
    )
    _write(
        tmp_path / 'docs' / 'adr' / 'README.md',
        '# ADR Index\n\n[ADR-001](accepted/adr-001-demo.md)\n',
    )
    _write(
        tmp_path / 'docs' / 'adr' / 'adr-index.md',
        '# ADR Index\n\n[ADR-001](accepted/adr-001-demo.md)\n',
    )
    _write(
        tmp_path / 'docs' / 'adr' / 'adr-dependency-map.md',
        '| ADR     | References |\n| ------- | ---------- |\n| ADR-001 | -          |\n',
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'selected_markdown_paths', lambda *args, **kwargs: [record])

    exit_code = module.run_decision_record_metadata(
        TestNamespace(paths=[]),
        spec=ADR_METADATA_SPEC,
        title='ADR metadata',
    )

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'ADR metadata')
    assert 'docs/adr/accepted/adr-001-demo.md: frontmatter id must be ADR-001-demo' in report
    assert 'frontmatter decision_version must be declared' in report
