"""Tests for di_effect_tooling.repo.policy.checks.governance.gitlab.branch."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.governance.gitlab.branch as gitlab_branch_governance_policy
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
    assert 'di-effect repo branch gitlab-governance' in rendered
    assert 'di-effect repo branch gitlab-admin' in rendered
    assert '`task/*`' in rendered
    assert '`integration/*`' in rendered
    assert '`submit/*`' in rendered
    assert '`dev`' in rendered
    assert '`master`' in rendered
    assert '`required_or_strongly_preferred`' in rendered


def test_build_gitlab_admin_baseline_payload_exposes_local_export_surface() -> None:
    payload = gitlab_branch_governance_policy.build_gitlab_admin_baseline_payload()

    assert payload['meta']['policy_path'] == '.config/tooling/repo/gitlab_branch_governance.toml'
    assert payload['meta']['validation_command'] == 'di-effect repo branch gitlab-governance'
    assert payload['meta']['export_command'] == 'di-effect repo branch gitlab-admin'
    assert payload['local_only']['task_patterns'] == ['task/*']
    assert payload['review']['patterns'] == ['submit/*']
    assert payload['integration']['allowed_source_patterns'] == ['submit/*']
    assert payload['integration']['maintainer_closeout_push_allowed'] is True
    assert payload['release']['allowed_source_branches'] == ['dev', 'develop']
    assert payload['project_surface']['default_branch'] == 'master'
    assert payload['project_surface']['license_key'] == 'apache-2.0'
    assert payload['remote_observation']['developer_access_level_max'] == 30


def test_render_gitlab_admin_checklist_markdown_includes_sections() -> None:
    rendered = gitlab_branch_governance_policy.render_gitlab_admin_checklist_markdown()

    assert rendered.startswith('# GitLab Branch Governance Admin Checklist\n')
    assert '## Review Surface' in rendered
    assert '## Merge Checks' in rendered
    assert '## Project Surface Observation' in rendered
    assert 'developer push = yes' in rendered
    assert 'developer direct push = no' in rendered
    assert 'maintainer closeout push = yes' in rendered


def test_validate_gitlab_remote_observation_accepts_current_project_surface() -> None:
    project_payload = {
        'default_branch': 'master',
        'merge_requests_enabled': True,
        'wiki_enabled': True,
        'jobs_enabled': True,
        'readme_url': 'http://gitlab/project/-/blob/master/README.md',
        'license_url': 'http://gitlab/project/-/blob/master/LICENSE',
        'license': {'key': 'apache-2.0'},
    }
    protected_branches_payload = [
        {
            'name': 'dev',
            'allow_force_push': False,
            'push_access_levels': [{'access_level': 40}],
            'merge_access_levels': [{'access_level': 40}],
        },
        {
            'name': 'develop',
            'allow_force_push': False,
            'push_access_levels': [{'access_level': 40}],
            'merge_access_levels': [{'access_level': 40}],
        },
        {
            'name': 'master',
            'allow_force_push': False,
            'push_access_levels': [{'access_level': 40}],
            'merge_access_levels': [{'access_level': 40}],
        },
    ]
    signature_payload = {'verification_status': 'verified', 'signature_type': 'SSH'}

    issues = gitlab_branch_governance_policy.validate_gitlab_remote_observation(
        project_payload=project_payload,
        protected_branches_payload=protected_branches_payload,
        commit_signature_payload=signature_payload,
        require_observation=True,
    )

    assert issues == []


def test_validate_gitlab_remote_observation_classifies_unverified_surfaces() -> None:
    project_payload = {
        'default_branch': 'dev',
        'merge_requests_enabled': True,
        'wiki_enabled': False,
        'jobs_enabled': True,
        'readme_url': '',
        'license_url': '',
        'license': {'key': 'other'},
    }
    protected_branches_payload = [
        {
            'name': 'dev',
            'allow_force_push': True,
            'push_access_levels': [{'access_level': 30}],
            'merge_access_levels': [{'access_level': 30}],
        },
        {
            'name': 'develop',
            'allow_force_push': False,
            'push_access_levels': [{'access_level': 40}],
            'merge_access_levels': [{'access_level': 40}],
        },
        {
            'name': 'master',
            'allow_force_push': False,
            'push_access_levels': [],
            'merge_access_levels': [{'access_level': 40}],
        },
    ]
    signature_payload = {'verification_status': 'unverified', 'signature_type': 'unknown'}

    issues = gitlab_branch_governance_policy.validate_gitlab_remote_observation(
        project_payload=project_payload,
        protected_branches_payload=protected_branches_payload,
        commit_signature_payload=signature_payload,
    )

    assert "project_metadata.default_branch must equal 'master', got 'dev'" in issues
    assert 'project_metadata.wiki_enabled must be true' in issues
    assert 'project_metadata.readme_url must be present' in issues
    assert "license_detection.key must equal 'apache-2.0', got 'other'" in issues
    assert 'branch_protection.dev.allow_force_push must be false' in issues
    assert any('ordinary developer direct push' in issue for issue in issues)
    assert any('master' in issue and 'maintainer closeout push' in issue for issue in issues)
    assert "commit_signature.verification_status must equal 'verified', got 'unverified'" in issues
    assert any('commit_signature.signature_type' in issue for issue in issues)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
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
                'maintainer_closeout_push_allowed = true',
                'allowed_source_prefixes = ["review/"]',
                'merge_authority = "maintainer"',
                'approval_required = true',
                '',
                '[release]',
                'branches = ["main"]',
                'direct_push_allowed = false',
                'maintainer_closeout_push_allowed = true',
                'allowed_source_branches = ["dev"]',
                'merge_authority = "maintainer"',
                'approval_required = true',
                '',
                '[merge_checks]',
                'pipeline_must_pass = true',
                'discussions_must_be_resolved = true',
                'squash_policy = "required"',
                'delete_source_branch_policy = "always"',
                '',
                '[project_surface]',
                'default_branch = "main"',
                'required_feature_flags = ["merge_requests_enabled"]',
                'required_url_fields = ["readme_url", "license_url"]',
                'license_key = "apache-2.0"',
                'commit_signature_status = "verified"',
                'accepted_signature_types = ["SSH"]',
                'unverified_triage_surfaces = ["commit_signature"]',
                '',
                '[remote_observation]',
                'developer_access_level_max = 30',
                'maintainer_access_level = 40',
                'force_push_allowed = false',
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
        assert module.GITLAB_BRANCH_GOVERNANCE_PROJECT_DEFAULT_BRANCH == 'main'
        assert module.GITLAB_BRANCH_GOVERNANCE_PROJECT_ACCEPTED_SIGNATURE_TYPES == ('SSH',)
        assert '`review/*`' in module.render_gitlab_admin_baseline_markdown()
        assert module.build_gitlab_admin_baseline_payload()['review']['patterns'] == ['review/*']
    finally:
        monkeypatch.delenv('DI_EFFECT_GITLAB_BRANCH_GOVERNANCE_POLICY_PATH', raising=False)
        importlib.reload(module)
