"""Tests for external governance profile loading helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from di_effect_governance.kernel.external.profiles import first_profile_text
from di_effect_governance.kernel.external.profiles import load_external_governance_profile
from di_effect_governance.kernel.external.profiles import resolve_external_profile_runtime_root

# ============================================================================
# Tests
# ============================================================================


def test_load_external_governance_profile_resolves_relative_roots(tmp_path: Path) -> None:
    profile_path = tmp_path / 'governance-profile.json'
    profile_path.write_text(
        json.dumps(
            {
                'project': {
                    'profile_id': 'quant-fixture',
                    'repo_kind': 'python',
                    'root_refs': ['.'],
                    'command_surfaces': ['pytest'],
                },
                'subjects': {
                    'subject_ids': ['project.quant.model'],
                    'owner_surfaces': ['src/model.py'],
                },
                'policy': {
                    'mode': 'observe',
                    'allowed_interventions': ['observe'],
                },
                'proof': {
                    'proof_set_ids': ['unit'],
                    'commands': ['pytest'],
                },
                'evidence_sink': {
                    'sink_id': 'local-json',
                    'kind': 'local',
                    'refs': ['var/evidence'],
                },
            },
            indent=2,
            sort_keys=True,
        ),
        encoding='utf-8',
    )

    profile = load_external_governance_profile(profile_path)

    assert profile.project.profile_id == 'quant-fixture'
    assert profile.project.root_refs == (str(tmp_path),)
    assert profile.subjects.subject_ids == ('project.quant.model',)
    assert profile.proof.commands == ('pytest',)
    assert resolve_external_profile_runtime_root(profile, profile_path) == tmp_path
    assert first_profile_text(['', 'value']) == 'value'
