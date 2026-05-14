"""Tests for shared decision-record implementation-link checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.decisions.decision_code_links as module
from di_effect_tooling.docs.quality.decisions.dec_code_links import decision_code_link_spec
from tests._docs_reporting_checks_support import assert_check_success
from tests._docs_reporting_checks_support import assert_failure_metadata
from tests._docs_reporting_checks_support import capture_lines
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================

DEC_CODE_LINK_SPEC = decision_code_link_spec()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_decision_code_links_run_validates_bidirectional_registry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', '# DEC-001: Demo\n')
    _write(tmp_path / 'tools' / 'demo' / 'README.md', '# Demo\n')
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-code-links.md',
        '\n'.join(
            [
                '# DEC Implementation Link Registry',
                '',
                '## DEC to Implementation Mapping',
                '',
                '| DEC     | Implementation Paths | Impact |',
                '| ------- | -------------------- | ------ |',
                '| DEC-001 | [`tools/demo`](../../tools/demo) | Governs demo tooling. |',
                '',
                '## Implementation to DEC Mapping',
                '',
                '| Implementation Path | DECs    |',
                '| ------------------- | ------- |',
                '| [`tools/demo`](../../tools/demo) | DEC-001 |',
                '',
                '## Maintenance Notes',
                '',
            ]
        ),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_decision_code_links(
        TestNamespace(),
        spec=DEC_CODE_LINK_SPEC,
    )

    assert exit_code == 0
    assert_check_success(
        messages,
        'DEC implementation links',
        detail='1 DEC row(s), 1 implementation row(s) checked',
    )


def test_decision_code_links_requires_canonical_derived_reverse_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', '# DEC-001: Demo\n')
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-002-demo.md', '# DEC-002: Demo\n')
    _write(tmp_path / 'tools' / 'a' / 'README.md', '# A\n')
    _write(tmp_path / 'tools' / 'b' / 'README.md', '# B\n')
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-code-links.md',
        '\n'.join(
            [
                '# DEC Implementation Link Registry',
                '',
                '## DEC to Implementation Mapping',
                '',
                '| DEC     | Implementation Paths | Impact |',
                '| ------- | -------------------- | ------ |',
                '| DEC-001 | [`tools/b`](../../tools/b) | Governs B. |',
                '| DEC-002 | [`tools/a`](../../tools/a) | Governs A. |',
                '',
                '## Implementation to DEC Mapping',
                '',
                '| Implementation Path | DECs    |',
                '| ------------------- | ------- |',
                '| [`tools/b`](../../tools/b) | DEC-001 |',
                '| [`tools/a`](../../tools/a) | DEC-002 |',
                '',
                '## Maintenance Notes',
                '',
            ]
        ),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_decision_code_links(
        TestNamespace(update_derived=False),
        spec=DEC_CODE_LINK_SPEC,
    )

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'DEC implementation links')
    assert 'canonical path order' in report
    assert '--update-derived' in report


def test_decision_code_links_update_derived_rewrites_reverse_mapping(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', '# DEC-001: Demo\n')
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-002-demo.md', '# DEC-002: Demo\n')
    _write(tmp_path / 'tools' / 'a' / 'README.md', '# A\n')
    _write(tmp_path / 'tools' / 'b' / 'README.md', '# B\n')
    registry = _write(
        tmp_path / 'docs' / 'dec' / 'dec-code-links.md',
        '\n'.join(
            [
                '# DEC Implementation Link Registry',
                '',
                '## DEC to Implementation Mapping',
                '',
                '| DEC     | Implementation Paths | Impact |',
                '| ------- | -------------------- | ------ |',
                '| DEC-001 | [`tools/b`](../../tools/b), [`tools/a`](../../tools/a) | Governs A and B. |',
                '| DEC-002 | [`tools/a`](../../tools/a) | Governs A. |',
                '',
                '## Implementation to DEC Mapping',
                '',
                '| Implementation Path | DECs    |',
                '| ------------------- | ------- |',
                '| [`tools/stale`](../../tools/stale) | DEC-001 |',
                '',
                '## Maintenance Notes',
                '',
                '- Keep generated rows current.',
                '',
            ]
        ),
    )
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_decision_code_links(
        TestNamespace(update_derived=True),
        spec=DEC_CODE_LINK_SPEC,
    )

    assert exit_code == 0
    assert_check_success(
        messages,
        'DEC implementation links',
        detail='2 DEC row(s), 2 derived implementation row(s) updated',
    )
    updated = registry.read_text(encoding='utf-8')
    assert '| [`tools/a`](../../tools/a) | DEC-001, DEC-002 |' in updated
    assert '[`tools/b`](../../tools/b) | DEC-001' in updated
    assert 'tools/stale' not in updated
    assert updated.index('tools/a') < updated.index('tools/b', updated.index('## Implementation'))


def test_decision_code_links_require_forward_impact_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', '# DEC-001: Demo\n')
    _write(tmp_path / 'tools' / 'demo' / 'README.md', '# Demo\n')
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-code-links.md',
        '\n'.join(
            [
                '# DEC Implementation Link Registry',
                '',
                '## DEC to Implementation Mapping',
                '',
                '| DEC     | Implementation Paths | Impact |',
                '| ------- | -------------------- | ------ |',
                '| DEC-001 | [`tools/demo`](../../tools/demo) | - |',
                '',
                '## Implementation to DEC Mapping',
                '',
                '| Implementation Path | DECs    |',
                '| ------------------- | ------- |',
                '| [`tools/demo`](../../tools/demo) | DEC-001 |',
                '',
                '## Maintenance Notes',
                '',
            ]
        ),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_decision_code_links(
        TestNamespace(),
        spec=DEC_CODE_LINK_SPEC,
    )

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'DEC implementation links')
    assert 'forward row for DEC-001 must include concrete impact text' in report


def test_decision_code_links_reject_generic_impact_placeholder(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write(tmp_path / 'docs' / 'dec' / 'accepted' / 'dec-001-demo.md', '# DEC-001: Demo\n')
    _write(tmp_path / 'tools' / 'demo' / 'README.md', '# Demo\n')
    _write(
        tmp_path / 'docs' / 'dec' / 'dec-code-links.md',
        '\n'.join(
            [
                '# DEC Implementation Link Registry',
                '',
                '## DEC to Implementation Mapping',
                '',
                '| DEC     | Implementation Paths | Impact |',
                '| ------- | -------------------- | ------ |',
                '| DEC-001 | [`tools/demo`](../../tools/demo) | Governs DEC-001 implementation paths. |',
                '',
                '## Implementation to DEC Mapping',
                '',
                '| Implementation Path | DECs    |',
                '| ------------------- | ------- |',
                '| [`tools/demo`](../../tools/demo) | DEC-001 |',
                '',
                '## Maintenance Notes',
                '',
            ]
        ),
    )
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run_decision_code_links(
        TestNamespace(),
        spec=DEC_CODE_LINK_SPEC,
    )

    assert exit_code == 1
    report = assert_failure_metadata(reports, 'DEC implementation links')
    assert 'forward row for DEC-001 must include concrete impact text' in report
