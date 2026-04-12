"""Tests for agent guide contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.agent_guide_contract_policy as agent_guide_contract_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert 'Canonical Surfaces' in agent_guide_contract_policy.ROOT_AGENTS_REQUIRED_SECTIONS
    assert 'rules/agents/agents.md' in agent_guide_contract_policy.ROOT_AGENTS_CANONICAL_SURFACES
    assert 'rules/README.md' in agent_guide_contract_policy.AGENT_GUIDE_REQUIRED_READING


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'agent_guide_contract.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[root_agents]',
                'sections = ["Canonical Surfaces"]',
                'canonical_surfaces = ["rules/agents/agents.md"]',
                'operating_rule_markers = ["linked `task/*` worktree"]',
                '',
                '[rules_root]',
                'sections = ["Authority Order"]',
                'authority_order = ["docs/README.md"]',
                'entry_points = ["AGENTS.md"]',
                '',
                '[agent_guide]',
                'sections = ["Authority Order"]',
                'authority_order = ["docs/README.md"]',
                'required_reading = ["rules/README.md"]',
                'baseline_markers = ["Evidence required"]',
                'reporting_markers = ["Next Steps section"]',
            ]
        )
        + '\n',
    )

    monkeypatch.setenv('DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH', str(policy_path))
    module = importlib.reload(agent_guide_contract_policy)
    try:
        assert module.ROOT_AGENTS_REQUIRED_SECTIONS == ('Canonical Surfaces',)
        assert module.ROOT_AGENTS_CANONICAL_SURFACES == ('rules/agents/agents.md',)
        assert module.RULES_ROOT_ENTRY_POINTS == ('AGENTS.md',)
        assert module.AGENT_GUIDE_REQUIRED_READING == ('rules/README.md',)
    finally:
        monkeypatch.delenv('DI_EFFECT_AGENT_GUIDE_CONTRACT_POLICY_PATH', raising=False)
        importlib.reload(module)
