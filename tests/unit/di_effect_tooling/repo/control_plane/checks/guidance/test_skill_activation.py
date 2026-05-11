"""Tests for skill-activation guidance output."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.control_plane.checks.guidance.skill_activation as module

# ============================================================================
# Tests
# ============================================================================


def test_parse_cli_tokens_accepts_verbose_aliases() -> None:
    assert module._parse_cli_tokens(['--verbose']).verbose is True  # noqa: SLF001
    assert module._parse_cli_tokens(['--details']).verbose is True  # noqa: SLF001


def test_requested_path_summary_defaults_to_brief_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = []

    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(
        module,
        'activation_brief_summary_lines',
        lambda *_args, **_kwargs: ['brief summary'],
    )
    monkeypatch.setattr(
        module,
        'activation_summary_lines',
        lambda *_args, **_kwargs: ['verbose summary'],
    )
    monkeypatch.setattr(module, '_path_match_lines', lambda *_args, **_kwargs: ['path match'])

    module._emit_requested_path_summary(  # noqa: SLF001
        Path('/repo'),
        requested_paths=('packages/demo.py',),
        activation_payload={'summary': {'path_count': 1}},
        verbose=False,
    )

    assert emitted == ['brief summary']


def test_requested_path_summary_keeps_verbose_path_and_obligation_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = []

    monkeypatch.setattr(module, 'emit_line', emitted.append)
    monkeypatch.setattr(module, '_parse_contract_payload', lambda _root: ((), ()))  # noqa: SLF001
    monkeypatch.setattr(module, '_path_match_lines', lambda *_args, **_kwargs: ['path match'])
    monkeypatch.setattr(
        module,
        'activation_summary_lines',
        lambda *_args, **_kwargs: ['verbose summary'],
    )

    module._emit_requested_path_summary(  # noqa: SLF001
        Path('/repo'),
        requested_paths=('packages/demo.py',),
        activation_payload={'summary': {'path_count': 1}},
        verbose=True,
    )

    assert emitted == ['path match', 'verbose summary']
