"""Tests for ``di_effect_tooling.docs.checks.control``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.checks.control as docs_checks_control
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeEvidenceSession:
    """Minimal evidence-session test double."""

    def __init__(self, args: TestNamespace) -> None:
        self.args = args
        self.emitted = []
        self.latest = None
        self.closed = None

    def emit(self, message: str) -> None:
        """Record emitted lines."""
        self.emitted.append(message)

    def record_latest(self, name: str, *, extra: dict) -> None:
        """Record the latest summary payload."""
        self.latest = {'name': name, 'extra': extra}

    def close(self, *, status: str, exit_code: int) -> None:
        """Record the close payload."""
        self.closed = {'status': status, 'exit_code': exit_code}


# ============================================================================
# Tests
# ============================================================================


def test_run_doc_checks_delegates_to_planning_and_evidence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    args = TestNamespace(
        markdown_root='docs',
        skip_ssot=False,
        skip_docs_linkcheck=False,
        docs_linkcheck_output='var/artifacts/docs/linkcheck',
        verbose_output=False,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        doc_jobs=None,
        paths=[],
        evidence_dir=None,
        evidence_tag=None,
    )
    evidence = _FakeEvidenceSession(args)
    captured = {}

    monkeypatch.setattr(docs_checks_control, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(
        docs_checks_control, 'apply_pythonpath', lambda **_kwargs: {'PYTHONPATH': 'x'}
    )
    monkeypatch.setattr(
        docs_checks_control.EvidenceSession,
        'from_args',
        lambda **kwargs: captured.update({'evidence_kwargs': kwargs}) or evidence,
    )
    monkeypatch.setattr(
        docs_checks_control,
        'build_doc_check_steps',
        lambda request: (
            captured.update({'plan_request': request})
            or [{'label': 'build', 'command': ['python']}]
        ),
    )
    monkeypatch.setattr(docs_checks_control, 'make_evidence_execute', lambda _evidence: 'EXEC')
    monkeypatch.setattr(
        docs_checks_control,
        'run_labeled_steps_serial',
        lambda steps, *, cwd, env, emit, execute: (
            captured.update(
                {
                    'steps': steps,
                    'cwd': cwd,
                    'env': env,
                    'emit': emit,
                    'execute': execute,
                }
            )
            or 0
        ),
    )

    exit_code = docs_checks_control.run_doc_checks(args, root=tmp_path)

    assert exit_code == 0
    assert captured['evidence_kwargs']['root'] == tmp_path
    assert captured['plan_request'].markdown_root == str(tmp_path / 'docs')
    assert captured['plan_request'].docs_linkcheck_output == str(
        tmp_path / 'var' / 'artifacts' / 'docs' / 'linkcheck'
    )
    assert captured['plan_request'].include_ssot is True
    assert captured['plan_request'].include_linkcheck is True
    assert captured['cwd'] == tmp_path
    assert captured['env'] == {'PYTHONPATH': 'x'}
    assert captured['execute'] == 'EXEC'
    assert evidence.latest == {
        'name': 'doc_checks',
        'extra': {'status': 'success', 'exit_code': 0},
    }
    assert evidence.closed == {'status': 'success', 'exit_code': 0}
    assert evidence.emitted[-1] == 'Doc checks completed successfully.'
