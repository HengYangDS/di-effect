"""Tests for di_effect_tooling.repo.tool_stack.compose.execution."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.repo.tool_stack.compose.execution as module
from tests._json import load_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_activation_contract(root: Path) -> None:
    skill_dir = root / 'skills' / 'di-effect-code-change-implementation'
    (skill_dir / 'agents').mkdir(parents=True, exist_ok=True)
    (skill_dir / 'SKILL.md').write_text(
        (
            '---\n'
            'name: di-effect-code-change-implementation\n'
            'description: Demo code-change skill. Use when testing compose governance facts.\n'
            '---\n\n'
            '# Code Change Implementation\n\n'
            '## References\n\n'
            'No bundled references.\n'
        ),
        encoding='utf-8',
    )
    (skill_dir / 'agents' / 'interface.yaml').write_text(
        (
            'interface:\n'
            '  display_name: "Code Change"\n'
            '  short_description: "Implement code changes."\n'
            '  default_prompt: "Use $di-effect-code-change-implementation"\n'
        ),
        encoding='utf-8',
    )
    policy_path = root / '.config' / 'tooling' / 'repo' / 'skill_activation_contracts.toml'
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-28"',
                '',
                '[coverage]',
                'required_roots = ["packages"]',
                '',
                '[[skill]]',
                'name = "di-effect-code-change-implementation"',
                'priority = 10',
                'intent_tokens = ["code"]',
                'path_globs = ["packages/**", "README.md"]',
                'pre_reads = ["skills/di-effect-code-change-implementation/SKILL.md"]',
                'during_rules = ["keep owner package and tests together"]',
                'post_checks = [',
                '  "di-effect repo normalize module-layout --apply --changed-only",',
                '  "di-effect repo check layout governed-python --changed-only",',
                '  "di-effect repo check layout python-blank-lines --changed-only",',
                '  "di-effect repo check layout module-layout --changed-only --no-cache",',
                '  "pytest",',
                ']',
                'broadcast_targets = ["build"]',
                'closure_artifacts = ["validation evidence"]',
                '',
            ]
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_governance_facts_env_args_writes_repo_relative_manifest(
    tmp_path: Path,
) -> None:
    _write_activation_contract(tmp_path)
    governance_manifest_rel = Path('var') / 'tmp' / 'docker-gate' / 'governance-facts.json'

    env_args = module.build_governance_facts_env_args(
        root=tmp_path,
        output_path=governance_manifest_rel,
        git_changed_files_fn=lambda *_args, **_kwargs: [
            'packages/demo/module.py',
            'README.md',
            'packages/demo/module.py',
        ],
    )

    assert env_args == [
        '-e',
        'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST=var/tmp/docker-gate/governance-facts.json',
        '-e',
        'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts',
    ]
    payload = load_json_mapping_file(tmp_path / governance_manifest_rel)
    obligations = {
        'broadcast_targets': ['build'],
        'closure_artifacts': ['validation evidence'],
        'during_rules': ['keep owner package and tests together'],
        'post_checks': [
            'di-effect repo normalize module-layout --apply --changed-only',
            'di-effect repo check layout governed-python --changed-only',
            'di-effect repo check layout python-blank-lines --changed-only',
            'di-effect repo check layout module-layout --changed-only --no-cache',
            'pytest',
        ],
        'pre_reads': ['skills/di-effect-code-change-implementation/SKILL.md'],
    }
    assert payload['schema_version'] == 1
    assert payload['paths'] == ['packages/demo/module.py', 'README.md']
    assert payload['activation']['obligations'] == obligations
    assert payload['activation_obligations'] == obligations
    assert payload['active_skill_names'] == ['di-effect-code-change-implementation']
    assert payload['summary'] == {
        'path_count': 2,
        'activation_pre_read_count': 1,
        'activation_during_rule_count': 1,
        'activation_post_check_count': 5,
        'activation_broadcast_target_count': 1,
        'activation_closure_artifact_count': 1,
        'activation_skill_count': 1,
        'activation_unmatched_path_count': 0,
    }


def test_build_governance_facts_env_args_ignores_stale_manifest_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    manifest_rel = Path('var') / 'tmp' / 'docker-gate' / 'governance-facts.json'
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST', 'var/tmp/stale-manifest.txt')
    monkeypatch.setenv('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST', 'var/tmp/stale-governance.json')
    monkeypatch.setenv('DI_EFFECT_CHANGED_SCOPE_AUTHORITY', 'governance_facts')
    seen = {}

    def _fake_git_changed_files(*_args: object, **_kwargs: object) -> None:  # noqa: ANN001
        seen['manifest_env'] = os.environ.get('DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST')
        seen['governance_manifest_env'] = os.environ.get('DI_EFFECT_GOVERNANCE_FACTS_MANIFEST')
        seen['authority_env'] = os.environ.get('DI_EFFECT_CHANGED_SCOPE_AUTHORITY')
        return

    env_args = module.build_governance_facts_env_args(
        root=tmp_path,
        output_path=manifest_rel,
        git_changed_files_fn=_fake_git_changed_files,
    )

    assert env_args == []
    assert seen['manifest_env'] is None
    assert seen['governance_manifest_env'] is None
    assert seen['authority_env'] is None
    assert os.environ['DI_EFFECT_CHANGED_SCOPE_INPUT_MANIFEST'] == 'var/tmp/stale-manifest.txt'
    assert os.environ['DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'] == 'var/tmp/stale-governance.json'
    assert os.environ['DI_EFFECT_CHANGED_SCOPE_AUTHORITY'] == 'governance_facts'
    assert not (tmp_path / manifest_rel).exists()


def test_build_governance_facts_env_args_uses_resolved_governance_helper(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    manifest_rel = Path('var') / 'tmp' / 'docker-gate' / 'governance-facts.json'
    captured = {}

    def _fake_materialize(
        env: object,
        *,
        root: Path,
        paths: object,
        output_path: object,
    ) -> object:  # noqa: ANN001
        captured['env'] = dict(env)
        captured['root'] = root
        captured['paths'] = tuple(paths)
        captured['output_path'] = output_path
        return ({'schema_version': 1, 'paths': list(paths)}, output_path.as_posix())

    monkeypatch.setattr(
        module,
        'materialize_resolved_governance_facts_and_bind_env',
        _fake_materialize,
    )

    env_args = module.build_governance_facts_env_args(
        root=tmp_path,
        output_path=manifest_rel,
        git_changed_files_fn=lambda *_args, **_kwargs: ['packages/demo/module.py', 'README.md'],
    )

    assert env_args == [
        '-e',
        'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST=var/tmp/docker-gate/governance-facts.json',
        '-e',
        'DI_EFFECT_CHANGED_SCOPE_AUTHORITY=governance_facts',
    ]
    assert captured == {
        'env': {},
        'root': tmp_path,
        'paths': ('packages/demo/module.py', 'README.md'),
        'output_path': Path('var/tmp/docker-gate/governance-facts.json'),
    }
