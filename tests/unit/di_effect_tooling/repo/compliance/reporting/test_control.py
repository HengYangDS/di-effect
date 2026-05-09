"""Tests for compliance report runtime control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.compliance.reporting.control as module
from tests._factories import default_args
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Test Data
# ============================================================================

_COMPLIANCE_ARG_DEFAULTS = {
    'output': Path('var/reports/compliance/format-compliance.json'),
    'check': False,
    'evidence_dir': 'var/evidence/compliance',
    'evidence_tag': 'compliance',
}

# ============================================================================
# Tests
# ============================================================================


def test_run_builds_report_writes_output_and_finalizes_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    finalize_calls = []
    write_calls = []
    fake_evidence = capture_evidence_session(tmp_path / 'evidence')[0]

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module, 'build_compliance_report', lambda root: {'generated_at': '2026-04-19T00:00:00Z'}
    )
    monkeypatch.setattr(
        module,
        'write_compliance_report',
        lambda report, output, check, root, emit: (
            write_calls.append(
                {
                    'report': report,
                    'output': output,
                    'check': check,
                    'root': root,
                    'emit': emit,
                }
            )
            or 0
        ),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    output = tmp_path / 'var' / 'reports' / 'compliance.json'
    code = module.run(default_args(_COMPLIANCE_ARG_DEFAULTS, output=output), root=tmp_path)

    assert code == 0
    assert write_calls == [
        {
            'report': {'generated_at': '2026-04-19T00:00:00Z'},
            'output': output,
            'check': False,
            'root': tmp_path,
            'emit': fake_evidence.emit,
        }
    ]
    assert finalize_calls == [
        {
            'exit_code': 0,
            'extra': {'output': 'var/reports/compliance.json'},
        }
    ]


def test_run_skips_report_when_cache_matches(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    finalize_calls = []
    fake_evidence, messages = capture_evidence_session(tmp_path / 'evidence')

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(module, '_cache_outputs_match', lambda entries, root, output: True)
    monkeypatch.setattr(
        module,
        'run_fingerprint_check',
        lambda **kwargs: (
            (
                kwargs['emit_skip']('Compliance report', reason='cache hit')
                if kwargs['cache_hit_predicate'](
                    TestNamespace(hit=True, entries={module.CACHE_KEY: {}}, path=None)
                )
                else None
            )
            or 0
        ),
    )
    monkeypatch.setattr(
        module,
        'build_compliance_report',
        lambda root: (_ for _ in ()).throw(AssertionError('report should not build')),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(default_args(_COMPLIANCE_ARG_DEFAULTS), root=tmp_path)

    assert code == 0
    assert messages == ['Compliance report skipped: cache hit.']
    assert finalize_calls == [
        {
            'exit_code': 0,
            'extra': {'output': 'var/reports/compliance/format-compliance.json'},
        }
    ]
