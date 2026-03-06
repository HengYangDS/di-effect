"""Tests for scripts.maintenance.run_destructive_refactor_lane."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from di_effect_tooling.cli.runtime import typer

from scripts.maintenance import run_destructive_refactor_lane as lane

# ============================================================================
# Tests
# ============================================================================


def test_workflow_command_includes_required_hard_gates():
    args = SimpleNamespace(
        profile='hardening',
        git_config='.config/tooling/agents/profiles/unattended.toml',
        evidence_tag='tag-1',
        mcp_profile='agentic-memory',
        continue_on_failure=False,
        verbose_output=False,
    )
    command = lane._workflow_command(args)  # noqa: SLF001
    assert '--enforce-mcp-gates' in command
    assert '--mcp-gate-strict' in command
    assert '--commit-plan' in command
    assert '--no-commit-execute' in command


def test_resolve_charter_uses_default_evidence_path(tmp_path: Path):
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    charter = evidence_dir / 'creative_charter.md'
    charter.write_text('# Charter\n', encoding='utf-8')
    evidence = SimpleNamespace(
        evidence_dir=evidence_dir,
        emit=lambda *_args, **_kwargs: None,
    )
    args = SimpleNamespace(charter_path=None)
    resolved = lane._resolve_charter(args, evidence=evidence)  # noqa: SLF001
    assert resolved == charter.resolve()


def test_resolve_mcp_profile_requires_explicit_value():
    with pytest.raises(typer.BadParameter, match='--mcp-profile is required'):
        lane._resolve_mcp_profile(None)  # noqa: SLF001


def test_resolve_mcp_profile_accepts_alias():
    assert lane._resolve_mcp_profile('agentic-core') == 'default'  # noqa: SLF001
