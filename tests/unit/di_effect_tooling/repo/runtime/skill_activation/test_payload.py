"""Tests for skill-activation payload owners."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.skill_activation as package_boundary
import di_effect_tooling.repo.runtime.skill_activation.model.contracts as contracts_module
import di_effect_tooling.repo.runtime.skill_activation.model.payload as module
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_materialize_activation_manifest_writes_canonical_payload(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    payload, manifest_rel = module.materialize_activation_manifest(
        tmp_path,
        paths=['docs/guide.md', 'packages/demo.py'],
        output_path='var/tools/autonomy/cache/active-skills.json',
    )

    assert manifest_rel == 'var/tools/autonomy/cache/active-skills.json'
    assert payload['summary'] == {
        'path_count': 2,
        'skill_count': 2,
        'matched_path_count': 2,
        'unmatched_path_count': 0,
        'pre_read_count': 4,
        'during_rule_count': 2,
        'post_check_count': 6,
        'broadcast_target_count': 2,
        'closure_artifact_count': 2,
    }
    assert payload['skills'][0]['name'] == 'di-effect-knowledge-surface-governance'
    assert payload['skills'][1]['name'] == 'di-effect-code-change-implementation'
    assert payload['unmatched_paths'] == []
    written = load_json_mapping_file(tmp_path / manifest_rel)
    assert written == payload


def test_materialize_activation_manifest_fails_on_unmatched_scope(
    tmp_path: Path,
    write_skill: object,
    write_policy: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    write_policy(tmp_path)

    with pytest.raises(ValueError, match='no tracked skill activation contract matches'):
        module.materialize_activation_manifest(
            tmp_path,
            paths=['openspec/changes/demo/proposal.md'],
            output_path='var/tools/autonomy/cache/active-skills.json',
        )


def test_resolve_activation_payload_aggregates_phase_obligations(
    tmp_path: Path,
    write_skill: object,
) -> None:
    write_skill(tmp_path, 'di-effect-knowledge-surface-governance')
    write_skill(tmp_path, 'di-effect-code-change-implementation')
    policy_path = tmp_path / contracts_module.POLICY_PATH
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '[meta]\nversion = 1\nowner = "architecture-committee"\nupdated = "2026-04-22"\n\n[coverage]\nrequired_roots = ["docs"]\n\n[[skill]]\nname = "di-effect-knowledge-surface-governance"\npriority = 10\nintent_tokens = ["docs"]\npath_globs = ["docs/**"]\npre_reads = ["rules/README.md", "skills/docs/SKILL.md"]\nduring_rules = ["keep docs aligned"]\npost_checks = ["doc-check"]\nbroadcast_targets = ["knowledge"]\nclosure_artifacts = ["doc diff"]\n\n[[skill]]\nname = "di-effect-code-change-implementation"\npriority = 20\nintent_tokens = ["docs", "code"]\npath_globs = ["docs/**"]\npre_reads = ["rules/README.md", "rules/agents/agents.md"]\nduring_rules = ["update tests with code"]\npost_checks = ["pytest", "doc-check"]\nbroadcast_targets = ["build", "knowledge"]\nclosure_artifacts = ["validation evidence", "doc diff"]\n',
    )

    payload = module.resolve_activation_payload(tmp_path, paths=['docs/guide.md'])

    assert payload['obligations'] == {
        'pre_reads': [
            'rules/README.md',
            'skills/docs/SKILL.md',
            'rules/agents/agents.md',
        ],
        'during_rules': [
            'keep docs aligned',
            'update tests with code',
        ],
        'post_checks': [
            'doc-check',
            'pytest',
        ],
        'broadcast_targets': [
            'knowledge',
            'build',
        ],
        'closure_artifacts': [
            'doc diff',
            'validation evidence',
        ],
    }
    assert payload['summary']['pre_read_count'] == 3
    assert payload['summary']['during_rule_count'] == 2
    assert payload['summary']['post_check_count'] == 2


def test_live_contract_covers_repo_baseline_surfaces() -> None:
    payload = module.resolve_activation_payload(
        repo_root(),
        paths=[
            '.config/tooling/repo/cli_config.toml',
            '.github/workflows/ci.yml',
            'pyproject.toml',
            'system/pivots.toml',
        ],
    )

    assert payload['unmatched_paths'] == []
    assert 'di-effect-repo-infrastructure-governance' in {
        row['name'] for row in payload['skills'] if isinstance(row, dict)
    }


def test_live_contract_does_not_activate_for_removed_node_version_selector() -> None:
    payload = module.resolve_activation_payload(repo_root(), paths=['.node-version'])

    assert payload['skills'] == []
    assert payload['unmatched_paths'] == ['.node-version']


def test_package_boundary_does_not_reexport_runtime_or_transport_attrs() -> None:
    assert not hasattr(package_boundary, 'resolve_activation_payload')
    assert not hasattr(package_boundary, 'load_activation_control_plane_facts')
    assert not hasattr(package_boundary, 'ACTIVE_SKILL_MANIFEST_ENV')
    assert not hasattr(package_boundary, 'ACTIVE_SKILL_NAMES_ENV')
