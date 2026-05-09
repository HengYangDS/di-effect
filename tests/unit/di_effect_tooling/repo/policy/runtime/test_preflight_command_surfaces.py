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
import di_effect_tooling.repo.policy.checks.surfaces.governance.directives.policy as agent_directives
import di_effect_tooling.repo.policy.runtime.preflight.governance as module
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
)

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

    assert module.command_literals_preflight_cache_hit(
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

    assert not module.command_literals_preflight_cache_hit(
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

    assert module.semantic_identifier_review_preflight_cache_hit(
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

    assert module.agent_directives_preflight_cache_hit(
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
