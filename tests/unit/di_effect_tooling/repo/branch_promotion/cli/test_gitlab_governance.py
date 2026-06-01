"""Tests for GitLab governance CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.branch_promotion.cli.gitlab_governance as module
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_main_applies_config_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: dict[str, object] = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.gitlab_governance]',
                'project_json = "var/gitlab/project.json"',
                'protected_branches_json = "var/gitlab/protected-branches.json"',
                'commit_signature_json = "var/gitlab/signature.json"',
                'require_remote_observation = true',
            ]
        )
        + '\n',
    )

    def _fake_run(args: RuntimeNamespace) -> int:
        calls['project_json'] = args.project_json
        calls['protected_branches_json'] = args.protected_branches_json
        calls['commit_signature_json'] = args.commit_signature_json
        calls['require_remote_observation'] = args.require_remote_observation
        return 0

    monkeypatch.setattr(module, '_run_gitlab_governance_check', _fake_run)

    code = module.main(
        ['--config', str(config_path), '--config-section', 'tools.gitlab_governance']
    )

    assert code == 0
    assert calls == {
        'project_json': 'var/gitlab/project.json',
        'protected_branches_json': 'var/gitlab/protected-branches.json',
        'commit_signature_json': 'var/gitlab/signature.json',
        'require_remote_observation': True,
    }


def test_main_preserves_explicit_cli_options_over_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls: dict[str, object] = {}
    config_path = tmp_path / 'tooling.toml'
    write_toml_text_file(
        config_path,
        '\n'.join(
            [
                '[tools.gitlab_governance]',
                'project_json = "var/gitlab/project.json"',
                'protected_branches_json = "var/gitlab/protected-branches.json"',
                'commit_signature_json = "var/gitlab/signature.json"',
                'require_remote_observation = false',
            ]
        )
        + '\n',
    )

    def _fake_run(args: RuntimeNamespace) -> int:
        calls['project_json'] = args.project_json
        calls['protected_branches_json'] = args.protected_branches_json
        calls['commit_signature_json'] = args.commit_signature_json
        calls['require_remote_observation'] = args.require_remote_observation
        return 0

    monkeypatch.setattr(module, '_run_gitlab_governance_check', _fake_run)

    code = module.main(
        [
            '--config',
            str(config_path),
            '--config-section',
            'tools.gitlab_governance',
            '--project-json',
            'var/explicit/project.json',
            '--protected-branches-json',
            'var/explicit/protected-branches.json',
            '--commit-signature-json',
            'var/explicit/signature.json',
            '--require-remote-observation',
        ]
    )

    assert code == 0
    assert calls == {
        'project_json': 'var/explicit/project.json',
        'protected_branches_json': 'var/explicit/protected-branches.json',
        'commit_signature_json': 'var/explicit/signature.json',
        'require_remote_observation': True,
    }
