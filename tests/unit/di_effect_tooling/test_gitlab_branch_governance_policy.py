"""Tests for di_effect_tooling.repo.gitlab_branch_governance_policy."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.gitlab_branch_governance_policy as gitlab_branch_governance_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_TASK_PREFIXES == (
        'task/',
    )
    assert gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES == (
        'integration/',
    )
    assert gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES == ('submit/',)
    assert gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES == (
        'dev',
        'develop',
    )
    assert gitlab_branch_governance_policy.GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES == ('master',)


def test_render_gitlab_admin_baseline_markdown_includes_contract_summary() -> None:
    rendered = gitlab_branch_governance_policy.render_gitlab_admin_baseline_markdown()

    assert '.config/tooling/repo/gitlab_branch_governance.toml' in rendered
    assert 'check_gitlab_branch_governance_contract' in rendered
    assert 'export_gitlab_branch_governance_admin' in rendered
    assert '`task/*`' in rendered
    assert '`integration/*`' in rendered
    assert '`submit/*`' in rendered
    assert '`dev`' in rendered
    assert '`master`' in rendered
    assert '`required_or_strongly_preferred`' in rendered


def test_build_gitlab_admin_baseline_payload_exposes_local_export_surface() -> None:
    payload = gitlab_branch_governance_policy.build_gitlab_admin_baseline_payload()

    assert payload['meta']['policy_path'] == '.config/tooling/repo/gitlab_branch_governance.toml'
    assert payload['meta']['validation_command'].endswith(
        'scripts.checks.check_gitlab_branch_governance_contract'
    )
    assert payload['meta']['export_command'].endswith(
        'scripts.generate.export_gitlab_branch_governance_admin'
    )
    assert payload['local_only']['task_patterns'] == ['task/*']
    assert payload['review']['patterns'] == ['submit/*']
    assert payload['integration']['allowed_source_patterns'] == ['submit/*']
    assert payload['release']['allowed_source_branches'] == ['dev', 'develop']


def test_render_gitlab_admin_checklist_markdown_includes_sections() -> None:
    rendered = gitlab_branch_governance_policy.render_gitlab_admin_checklist_markdown()

    assert rendered.startswith('# GitLab Branch Governance Admin Checklist\n')
    assert '## Review Surface' in rendered
    assert '## Merge Checks' in rendered
    assert 'developer push = yes' in rendered
    assert 'direct push = no' in rendered


def test_policy_can_load_external_toml(monkeypatch, tmp_path) -> None:
    policy_path = tmp_path / 'gitlab_branch_governance.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "team-a"',
                'updated = "2026-04-01"',
                '',
                '[local_only]',
                'task_prefixes = ["task/"]',
                'proof_prefixes = ["proof/"]',
                'remote_push_allowed = false',
                'remote_merge_allowed = false',
                '',
                '[review]',
                'prefixes = ["review/"]',
                'developer_push_allowed = true',
                'approval_required_into_integration = true',
                '',
                '[integration]',
                'branches = ["dev"]',
                'canonical_branch = "dev"',
                'direct_push_allowed = false',
                'allowed_source_prefixes = ["review/"]',
                'merge_authority = "maintainer"',
                'approval_required = true',
                '',
                '[release]',
                'branches = ["main"]',
                'direct_push_allowed = false',
                'allowed_source_branches = ["dev"]',
                'merge_authority = "maintainer"',
                'approval_required = true',
                '',
                '[merge_checks]',
                'pipeline_must_pass = true',
                'discussions_must_be_resolved = true',
                'squash_policy = "required"',
                'delete_source_branch_policy = "always"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_GITLAB_BRANCH_GOVERNANCE_POLICY_PATH', str(policy_path))
    module = importlib.reload(gitlab_branch_governance_policy)
    try:
        assert module.GITLAB_BRANCH_GOVERNANCE_LOCAL_ONLY_PROOF_PREFIXES == ('proof/',)
        assert module.GITLAB_BRANCH_GOVERNANCE_REVIEW_PREFIXES == ('review/',)
        assert module.GITLAB_BRANCH_GOVERNANCE_INTEGRATION_BRANCHES == ('dev',)
        assert module.GITLAB_BRANCH_GOVERNANCE_RELEASE_BRANCHES == ('main',)
        assert module.GITLAB_BRANCH_GOVERNANCE_RELEASE_ALLOWED_SOURCE_BRANCHES == ('dev',)
        assert '`review/*`' in module.render_gitlab_admin_baseline_markdown()
        assert module.build_gitlab_admin_baseline_payload()['review']['patterns'] == ['review/*']
    finally:
        monkeypatch.delenv('DI_EFFECT_GITLAB_BRANCH_GOVERNANCE_POLICY_PATH', raising=False)
        importlib.reload(module)
