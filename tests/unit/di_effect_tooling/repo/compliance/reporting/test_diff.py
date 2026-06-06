"""Tests for compliance-diff report runtime and CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.compliance.reporting.diff as module
from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._factories import capture_run_local_prepared_command
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file
from tests._tooling_reporting_support import capture_emit_lines
from tests._tooling_reporting_support import capture_message_sink

# ============================================================================
# Tests
# ============================================================================


def test_write_compliance_diff_report_preserves_generated_at_when_checking(
    tmp_path: Path,
) -> None:
    output = tmp_path / 'var' / 'reports' / 'compliance' / 'diff.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        output,
        {
            'generated_at': '2026-04-22T00:00:00Z',
            'added_counts': {'json_allowlist_violations': 0, 'extension_violations': 0},
            'ok': True,
        },
        indent=2,
        sort_keys=True,
    )
    messages, emit = capture_message_sink()

    code = module.write_compliance_diff_report(
        {
            'generated_at': '2026-04-23T00:00:00Z',
            'added_counts': {'json_allowlist_violations': 0, 'extension_violations': 0},
            'ok': True,
        },
        output,
        check=True,
        root=tmp_path,
        emit=emit,
    )

    assert code == 0
    assert messages == ['Compliance diff report is up to date.']


def test_run_fails_on_new_violations_even_when_report_writes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reference = tmp_path / 'var' / 'reports' / 'compliance' / 'reference.json'
    current = tmp_path / 'var' / 'reports' / 'compliance' / 'current.json'
    reference.parent.mkdir(parents=True, exist_ok=True)
    reference.write_text(
        '{"format_selection":{"json_allowlist_violations":[],"extension_violations":[]}}\n',
        encoding='utf-8',
    )
    current.write_text(
        (
            '{"format_selection":{"json_allowlist_violations":["docs/demo.json"],'
            '"extension_violations":[]}}\n'
        ),
        encoding='utf-8',
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(
        RuntimeNamespace(
            reference=reference,
            current=current,
            output=tmp_path / 'var' / 'reports' / 'compliance' / 'diff.json',
            check=False,
            fail_on_new=True,
        ),
        root=tmp_path,
        clock=FrozenClock(wall_time=1_700_000_000.5, monotonic_time=7.0),
    )

    payload = load_json_mapping_file(tmp_path / 'var' / 'reports' / 'compliance' / 'diff.json')

    assert exit_code == 1
    assert payload == {
        'generated_at': '2023-11-14T22:13:20Z',
        'reference': str(reference),
        'current': str(current),
        'added_json_allowlist_violations': ['docs/demo.json'],
        'added_extension_violations': [],
        'added_counts': {
            'json_allowlist_violations': 1,
            'extension_violations': 0,
        },
        'ok': False,
    }
    assert messages == ['Compliance diff report: var/reports/compliance/diff.json']


def test_command_dispatches_through_local_prepared_command(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(captured, return_code=0),
    )

    result = CliRunner().invoke(
        module.app,
        ['--reference', 'reference.json', '--check', '--fail-on-new'],
    )

    assert result.exit_code == 0
    assert captured['command_locals']['reference'] == Path('reference.json')
    assert captured['command_locals']['check'] is True
    assert captured['command_locals']['fail_on_new'] is True
    assert captured['kwargs']['runner'] is module.run
