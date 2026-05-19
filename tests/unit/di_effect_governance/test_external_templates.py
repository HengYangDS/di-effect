"""Tests for external governance profile templates."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

import pytest

import di_effect_governance.kernel.external.template_cli as template_cli
from di_effect_governance.kernel.external.profiles import external_governance_profile_from_mapping
from di_effect_governance.kernel.external.templates import (
    EXTERNAL_GOVERNANCE_AGENTIC_CONTEXT_SCHEMA_VERSION,
)
from di_effect_governance.kernel.external.templates import (
    EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION,
)
from di_effect_governance.kernel.external.templates import (
    build_external_governance_profile_template,
)

# ============================================================================
# Tests
# ============================================================================


def test_external_governance_profile_template_is_loadable(tmp_path: Path) -> None:
    payload = build_external_governance_profile_template(
        profile_id='external-quant',
        subject_ids=['project.quant.model'],
        owner_surfaces=['src'],
        commands=['pytest tests'],
    )

    profile = external_governance_profile_from_mapping(payload, base_dir=tmp_path)

    assert payload['metadata']['template.schema_version'] == (
        EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION
    )
    assert profile.project.profile_id == 'external-quant'
    assert profile.subjects.subject_ids == ('project.quant.model',)
    assert profile.proof.commands == ('pytest tests',)
    assert profile.evidence_sink.refs == ('var/evidence/external-governance',)
    assert payload['agentic_context']['schema_version'] == (
        EXTERNAL_GOVERNANCE_AGENTIC_CONTEXT_SCHEMA_VERSION
    )
    assert payload['agentic_context']['surface'] == 'transition-workcell-capsule'
    assert '--kind external-governance' in payload['agentic_context']['recommended_command']
    assert '--capsule' in payload['agentic_context']['recommended_command']


def test_external_governance_template_cli_emits_json(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = template_cli.main(
        [
            '--profile-id',
            'external-quant',
            '--subject',
            'project.quant.model',
            '--command',
            'pytest tests',
        ]
    )

    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['project']['profile_id'] == 'external-quant'
    assert payload['subjects']['subject_ids'] == ['project.quant.model']
    assert payload['proof']['commands'] == ['pytest tests']
    assert payload['agentic_context']['subject_refs'] == ['project.quant.model']


def test_external_governance_template_cli_emits_summary(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = template_cli.main(['--output', 'summary'])

    assert exit_code == 0
    output = capsys.readouterr().out
    assert f'schema: {EXTERNAL_GOVERNANCE_TEMPLATE_SCHEMA_VERSION}' in output
    assert 'profile: external-project repo_kind=python mode=observe' in output
    assert 'agentic_context: transition-workcell-capsule' in output
    assert 'unsupported: provider_execution,provider_persistence,mutation' in output
