"""Tests for ``di_effect_tooling.docs.build.control``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.build.control as build_control
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


class _FakeEvidenceSession:
    """Minimal evidence-session test double."""

    def __init__(self, args: TestNamespace) -> None:
        self.evidence_dir = None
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


def test_run_docs_build_delegates_to_package_planning_and_guard(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    args = TestNamespace(
        builder='html',
        source_dir='docs',
        output_dir='var/artifacts/docs/html',
        doctree_dir='var/tmp/docs/doctrees',
        copy_source=True,
        copy_source_is_default=True,
        no_ssot_counts=False,
        verbose_output=True,
        evidence_dir=None,
        evidence_tag=None,
    )
    evidence = _FakeEvidenceSession(args)
    captured = {}

    monkeypatch.setattr(build_control, 'validate_evidence_options', lambda *_args: None)
    monkeypatch.setattr(build_control, 'apply_pythonpath', lambda: {'PYTHONPATH': 'x'})
    monkeypatch.setattr(
        build_control.EvidenceSession,
        'from_args',
        lambda **kwargs: captured.update({'evidence_kwargs': kwargs}) or evidence,
    )
    monkeypatch.setattr(
        build_control,
        'resolve_copy_source',
        lambda *_args, **_kwargs: (False, True, 260, 320),
    )
    monkeypatch.setattr(
        build_control,
        'build_docs_build_steps',
        lambda **kwargs: (
            captured.update({'steps_kwargs': kwargs}) or [{'label': 'build', 'command': ['python']}]
        ),
    )
    monkeypatch.setattr(build_control, 'make_evidence_execute', lambda _evidence: 'EXEC')
    monkeypatch.setattr(
        build_control,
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

    exit_code = build_control.run_docs_build(args, root=tmp_path)

    assert exit_code == 0
    assert captured['evidence_kwargs']['root'] == tmp_path
    assert captured['steps_kwargs']['copy_source'] is False
    assert captured['steps_kwargs']['include_ssot_counts'] is True
    assert captured['cwd'] == tmp_path
    assert captured['env'] == {'PYTHONPATH': 'x'}
    assert captured['execute'] == 'EXEC'
    assert evidence.latest['extra']['copy_source'] is False
    assert evidence.closed == {'status': 'success', 'exit_code': 0}
    assert evidence.emitted[0].startswith('source_dir=')
