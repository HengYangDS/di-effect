"""Tests for command-surface policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.compliance.reporting.sources as compliance_report
import di_effect_tooling.repo.policy.checks.governance.semantic_identifier_review.runtime.cache as identifier_review_cache
import di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.literals as command_literals
import di_effect_tooling.repo.policy.checks.surfaces.governance.convergence.shape as convergence_shape
import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.fingerprint as agent_directives
import di_effect_tooling.repo.policy.checks.surfaces.governance.language.ai_signature_residue as ai_signature_residue
import di_effect_tooling.repo.policy.checks.surfaces.governance.policy.boundaries.public_private_alias as public_private_alias
import di_effect_tooling.repo.policy.runtime.preflight.governance as module
import di_effect_tooling.repo.policy.runtime.preflight.governance_surface_checks as surface_module
from tests._policy_preflight_cache_fixtures import fail_if_called
from tests._policy_preflight_cache_fixtures import preflight_cache_env
from tests._policy_preflight_cache_fixtures import write_preflight_cache_hit

# ============================================================================
# Tests
# ============================================================================


def test_command_literals_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'command_literals.json'
    write_preflight_cache_hit(
        cache_path,
        version=command_literals.CACHE_VERSION,
        key=command_literals.CACHE_KEY,
    )
    monkeypatch.setattr(
        command_literals,
        'compute_command_literal_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.COMMAND_LITERALS_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=command_literals.CACHE_ENV,
            path_env=command_literals.CACHE_PATH_ENV,
        ),
    )


def test_command_literals_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'command_literals.json'
    repo_state = {'head': 'abc', 'dirty': 'def'}
    write_preflight_cache_hit(
        cache_path,
        version=command_literals.CACHE_VERSION,
        key=command_literals.CACHE_KEY,
        entry_extra={'repo_state': repo_state},
    )
    monkeypatch.setattr(
        command_literals,
        'compute_command_literal_repo_state',
        lambda _root, env=None: repo_state,
    )
    monkeypatch.setattr(
        command_literals,
        'compute_command_literal_fingerprint',
        fail_if_called('command literal fingerprint should not run on repo-state hit'),
    )

    assert module.COMMAND_LITERALS_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=command_literals.CACHE_ENV,
            path_env=command_literals.CACHE_PATH_ENV,
        ),
    )


def test_command_literals_preflight_miss_for_scoped_payload(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(
        command_literals,
        'compute_command_literal_fingerprint',
        lambda _root: 'fresh',
    )

    assert not module.COMMAND_LITERALS_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.command_surfaces.literals',
                '--changed-only',
            ],
        },
        {command_literals.CACHE_ENV: '1'},
    )


def test_compliance_report_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'compliance_report.json'
    outputs = {'report.json': 'digest'}
    write_preflight_cache_hit(
        cache_path,
        version=compliance_report.CACHE_VERSION,
        key=compliance_report.CACHE_KEY,
        entry_extra={'outputs': outputs},
    )
    monkeypatch.setattr(
        compliance_report,
        'compute_compliance_report_fingerprint',
        lambda _root: 'fresh',
    )
    monkeypatch.setattr(
        compliance_report,
        'compute_compliance_report_output_fingerprint',
        lambda _root, _output=compliance_report.DEFAULT_OUTPUT_REL: outputs,
    )

    assert module.compliance_report_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.compliance.reporting.control',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=compliance_report.CACHE_ENV,
            path_env=compliance_report.CACHE_PATH_ENV,
        ),
    )


def test_compliance_report_preflight_repo_state_hit_avoids_full_fingerprint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'compliance_report.json'
    outputs = {'report.json': 'digest'}
    repo_state = {'head': 'abc', 'dirty': 'def'}
    write_preflight_cache_hit(
        cache_path,
        version=compliance_report.CACHE_VERSION,
        key=compliance_report.CACHE_KEY,
        entry_extra={'outputs': outputs, 'repo_state': repo_state},
    )
    monkeypatch.setattr(
        compliance_report,
        'compute_compliance_report_repo_state',
        lambda _root, env=None: repo_state,
    )
    monkeypatch.setattr(
        compliance_report,
        'compute_compliance_report_output_fingerprint',
        lambda _root, _output=compliance_report.DEFAULT_OUTPUT_REL: outputs,
    )
    monkeypatch.setattr(
        compliance_report,
        'compute_compliance_report_fingerprint',
        fail_if_called('full compliance fingerprint should not run on repo-state hit'),
    )

    assert module.compliance_report_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.compliance.reporting.control',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=compliance_report.CACHE_ENV,
            path_env=compliance_report.CACHE_PATH_ENV,
        ),
    )


def test_semantic_identifier_review_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'semantic_identifier_review.json'
    write_preflight_cache_hit(
        cache_path,
        version=identifier_review_cache.CACHE_VERSION,
        key=identifier_review_cache.CACHE_KEY,
    )
    monkeypatch.setattr(
        identifier_review_cache,
        'compute_semantic_identifier_review_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.SEMANTIC_IDENTIFIER_REVIEW_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.language.identifier_review',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=identifier_review_cache.CACHE_ENV,
            path_env=identifier_review_cache.CACHE_PATH_ENV,
        ),
    )


def test_ai_signature_residue_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'ai_signature_residue.json'
    write_preflight_cache_hit(
        cache_path,
        version=ai_signature_residue.CACHE_VERSION,
        key=ai_signature_residue.CACHE_KEY,
    )
    monkeypatch.setattr(
        ai_signature_residue,
        'compute_ai_signature_residue_fingerprint',
        lambda _root: 'fresh',
    )

    assert surface_module.AI_SIGNATURE_RESIDUE_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.language.ai_signature_residue',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=ai_signature_residue.CACHE_ENV,
            path_env=ai_signature_residue.CACHE_PATH_ENV,
        ),
    )


def test_public_private_alias_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'public_private_alias.json'
    write_preflight_cache_hit(
        cache_path,
        version=public_private_alias.CACHE_VERSION,
        key=public_private_alias.CACHE_KEY,
    )
    monkeypatch.setattr(
        public_private_alias,
        'compute_public_private_alias_fingerprint',
        lambda _root: 'fresh',
    )

    assert surface_module.PUBLIC_PRIVATE_ALIAS_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=public_private_alias.CACHE_ENV,
            path_env=public_private_alias.CACHE_PATH_ENV,
        ),
    )


def test_convergence_shape_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'convergence_shape.json'
    write_preflight_cache_hit(
        cache_path,
        version=convergence_shape.CACHE_VERSION,
        key=convergence_shape.CACHE_KEY,
    )
    monkeypatch.setattr(
        convergence_shape,
        'compute_convergence_shape_fingerprint',
        lambda *_args, **_kwargs: 'fresh',
    )

    assert module.convergence_shape_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.convergence.shape',
                '--max-cache-protocol-copies',
                '0',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=convergence_shape.CACHE_ENV,
            path_env=convergence_shape.CACHE_PATH_ENV,
        ),
    )


def test_agent_directives_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'agent_directives.json'
    write_preflight_cache_hit(
        cache_path,
        version=agent_directives.CACHE_VERSION,
        key=agent_directives.CACHE_KEY,
    )
    monkeypatch.setattr(
        agent_directives,
        'compute_agent_directives_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.directives',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=agent_directives.CACHE_ENV,
            path_env=agent_directives.CACHE_PATH_ENV,
        ),
    )


def test_agent_directives_preflight_cache_hit_uses_default_root_cache_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    write_preflight_cache_hit(
        tmp_path / agent_directives.DEFAULT_CACHE_PATH,
        version=agent_directives.CACHE_VERSION,
        key=agent_directives.CACHE_KEY,
    )
    monkeypatch.setattr(
        agent_directives,
        'compute_agent_directives_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.AGENT_DIRECTIVES_PREFLIGHT_CACHE_HIT(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.directives',
            ],
        },
        {agent_directives.CACHE_ENV: '1'},
    )
