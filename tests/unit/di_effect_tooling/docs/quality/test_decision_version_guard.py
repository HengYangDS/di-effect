"""Tests for diff-aware decision-record semantic version guard."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.quality.decisions.decision_version_guard.runtime as module

# ============================================================================
# Private Helpers
# ============================================================================

_INITIAL_IMPACT = 'Establishes initial decision authority for the declared scope.'
_INITIAL_EVIDENCE = '[Problem Statement](#problem-statement) + [Decision](#decision)'
_INITIAL_LEDGER_ROW = (
    f'| 1.0 | 2026-05-12 | Accepted | Initial demo ruling | '
    f'{_INITIAL_IMPACT} | {_INITIAL_EVIDENCE} |'
)
_CLARIFIED_IMPACT = 'Narrows interpretation without expanding decision authority.'


def _record(version: str, changed: str, reviewed: str, ledger_rows: str) -> str:
    return '\n'.join(
        [
            '---',
            'id: ADR-001-demo',
            'kind: ADR',
            'status: accepted',
            'owner: architecture-committee',
            'date: 2026-05-12',
            f'decision_version: {version}',
            f'decision_changed: {changed}',
            f'record_reviewed: {reviewed}',
            'summary: Demo',
            'supersedes:',
            'superseded_by:',
            'links:',
            '---',
            '',
            '# ADR-001: Demo',
            '',
            f'- **Record Review Date**: {reviewed}',
            '- **Decision Makers**: Architecture Committee | Repository Steward',
            '- **Priority**: P0',
            '- **Status**: Accepted',
            '- **Decision Date**: 2026-05-12',
            f'- **Decision Version**: {version}',
            f'- **Decision Change Date**: {changed}',
            '- **Scope**: Demo',
            '- **Constraints**: See [Constraints](#constraints)',
            '- **Reference map**: [ADR Index](../adr-index.md)',
            '',
            '## Problem Statement',
            '',
            'Problem.',
            '',
            '## Decision',
            '',
            'Decision.',
            '',
            '## Decision Change Ledger',
            '',
            '| Version | Date | Change Class | Authority Delta | Impact | Evidence |',
            '| ------- | ---- | ------------ | --------------- | ------ | -------- |',
            ledger_rows,
            '',
        ]
    )


# ============================================================================
# Tests
# ============================================================================


def test_decision_version_guard_accepts_command_shaped_update() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        _INITIAL_LEDGER_ROW,
    )
    new = _record(
        '1.1',
        '2026-05-14',
        '2026-05-14',
        '\n'.join(
            [
                (
                    f'| 1.1 | 2026-05-14 | Clarified | Clarify demo boundary | '
                    f'{_CLARIFIED_IMPACT} | '
                    '[Decision](#decision) + [Problem Statement](#problem-statement) |'
                ),
                _INITIAL_LEDGER_ROW,
            ]
        ),
    )

    assert (
        module.diff_findings_for_text('docs/decisions/adr/accepted/adr-001-demo.md', old, new) == []
    )


def test_decision_version_guard_rejects_history_rewrite() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        _INITIAL_LEDGER_ROW,
    )
    new = old.replace('Initial demo ruling', 'Edited old ruling')

    findings = module.diff_findings_for_text(
        'docs/decisions/adr/accepted/adr-001-demo.md', old, new
    )

    assert findings == [
        'docs/decisions/adr/accepted/adr-001-demo.md: Decision Version diff must advance from 1.0 to a greater version',
        'docs/decisions/adr/accepted/adr-001-demo.md: Decision Change Ledger edits must prepend exactly one new row and preserve history',
    ]


def test_decision_version_guard_allows_review_only_refresh() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        _INITIAL_LEDGER_ROW,
    )
    new = old.replace('record_reviewed: 2026-05-13', 'record_reviewed: 2026-05-14').replace(
        '- **Record Review Date**: 2026-05-13',
        '- **Record Review Date**: 2026-05-14',
    )

    assert (
        module.diff_findings_for_text('docs/decisions/adr/accepted/adr-001-demo.md', old, new) == []
    )


def test_decision_version_guard_rejects_impact_rewrite_without_semantic_update() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        _INITIAL_LEDGER_ROW,
    )
    new = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        (
            f'| 1.0 | 2026-05-12 | Accepted | Initial demo ruling | '
            f'{_CLARIFIED_IMPACT} | {_INITIAL_EVIDENCE} |'
        ),
    )

    findings = module.diff_findings_for_text(
        'docs/decisions/adr/accepted/adr-001-demo.md', old, new
    )

    assert findings == [
        'docs/decisions/adr/accepted/adr-001-demo.md: Decision Version diff must advance from 1.0 to a greater version',
        'docs/decisions/adr/accepted/adr-001-demo.md: Decision Change Ledger edits must prepend exactly one new row and preserve history',
    ]


def test_decision_version_guard_allows_evidence_reference_migration() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        '| 1.0 | 2026-05-12 | Mechanized | Mechanize demo runtime | Binds ruling to code. | packages/demo/old.py |',
    )
    new = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        '| 1.0 | 2026-05-12 | Mechanized | Mechanize demo runtime | Binds ruling to code. | packages/demo/new.py |',
    )

    assert (
        module.diff_findings_for_text('docs/decisions/adr/accepted/adr-001-demo.md', old, new) == []
    )


def test_decision_version_guard_rejects_invalid_semantic_bump() -> None:
    old = _record(
        '1.0',
        '2026-05-12',
        '2026-05-13',
        _INITIAL_LEDGER_ROW,
    )
    new = _record(
        '2.0',
        '2026-05-14',
        '2026-05-14',
        f'| 2.0 | 2026-05-14 | Clarified | Clarify demo boundary | Narrows interpretation without expanding decision authority. | [Decision](#decision) + [Problem Statement](#problem-statement) |\n{_INITIAL_LEDGER_ROW}',
    )

    findings = module.diff_findings_for_text(
        'docs/decisions/adr/accepted/adr-001-demo.md', old, new
    )

    assert findings == [
        'docs/decisions/adr/accepted/adr-001-demo.md: Clarified changes must use --bump minor; major is reserved for Amended or Superseded authority breaks',
    ]


def test_decision_version_guard_auto_base_prefers_worktree_diff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _git_lines(_root: object, command: object) -> list:
        calls.append(list(command))
        if list(command)[:4] == ['git', 'diff', '--name-only', 'HEAD']:
            return ['docs/decisions/adr/accepted/adr-001-demo.md']
        return []

    monkeypatch.setattr(module, '_git_lines', _git_lines)

    assert module._resolve_base_ref(object(), 'AUTO') == 'HEAD'  # noqa: SLF001
    assert calls == [
        ['git', 'diff', '--name-only', 'HEAD', '--', 'docs/decisions/adr', 'docs/decisions/dec'],
        [
            'git',
            'ls-files',
            '--others',
            '--exclude-standard',
            '--',
            'docs/decisions/adr',
            'docs/decisions/dec',
        ],
    ]


def test_decision_version_guard_auto_base_uses_latest_commit_when_tree_clean(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _git_lines(_root: object, command: object) -> list:
        command = list(command)
        if command[:4] == ['git', 'diff', '--name-only', 'HEAD']:
            return []
        if command[:4] == ['git', 'rev-parse', '--verify', 'HEAD^']:
            return ['deadbeef']
        if command[:4] == ['git', 'diff', '--name-only', 'HEAD^']:
            return ['docs/decisions/dec/accepted/dec-001-demo.md']
        return []

    monkeypatch.setattr(module, '_git_lines', _git_lines)

    assert module._resolve_base_ref(object(), 'AUTO') == 'HEAD^'  # noqa: SLF001


def test_decision_version_guard_maps_renamed_decision_records_to_old_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _git_lines(_root: object, command: object) -> list:
        command = list(command)
        if command[:4] == ['git', 'diff', '--name-status', '--find-renames=40%']:
            return [
                'R095\tdocs/adr/accepted/adr-001-demo.md'
                '\tdocs/decisions/adr/accepted/adr-001-demo.md'
            ]
        return []

    monkeypatch.setattr(module, '_git_lines', _git_lines)

    assert module._renamed_record_sources(object(), 'HEAD') == {  # noqa: SLF001
        'docs/decisions/adr/accepted/adr-001-demo.md': 'docs/adr/accepted/adr-001-demo.md',
    }


def test_decision_version_guard_keeps_explicit_base_ref() -> None:
    assert module._resolve_base_ref(object(), 'origin/dev') == 'origin/dev'  # noqa: SLF001
