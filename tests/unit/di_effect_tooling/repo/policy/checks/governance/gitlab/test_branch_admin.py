"""Tests for GitLab branch-governance admin export runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.governance.gitlab.branch as module
from tests._json import parse_json_mapping_text

# ============================================================================
# Tests
# ============================================================================


def test_render_gitlab_admin_export_json_is_machine_readable() -> None:
    rendered = module.render_gitlab_admin_export('json')
    payload = parse_json_mapping_text(rendered)

    assert payload['meta']['policy_path'] == '.config/tooling/repo/gitlab_branch_governance.toml'
    assert payload['review']['patterns'] == ['submit/*']
    assert payload['integration']['canonical_branch'] == 'dev'
    assert payload['merge_checks']['pipeline_must_pass'] is True
    assert payload['project_surface']['license_key'] == 'apache-2.0'
    assert payload['remote_observation']['maintainer_access_level'] == 40


def test_render_gitlab_admin_export_markdown_includes_admin_checklist_title() -> None:
    rendered = module.render_gitlab_admin_export('markdown')

    assert rendered.startswith('# GitLab Branch Governance Admin Checklist\n')
    assert 'Export command:' in rendered
    assert '## Integration Branches' in rendered
    assert '## Project Surface Observation' in rendered


def test_resolve_gitlab_admin_output_path_resolves_relative_to_repo_root(tmp_path: Path) -> None:
    resolved = module.resolve_gitlab_admin_output_path(tmp_path, Path('gitlab-admin.md'))

    assert resolved == (tmp_path / 'gitlab-admin.md').resolve()
