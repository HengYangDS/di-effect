"""Tests for command literals policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.command_surfaces.command_literals as command_literals_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def _repo_root() -> Path:
    path = Path(__file__).resolve()
    for parent in path.parents:
        if (parent / 'repo_path_bootstrap.py').is_file():
            return parent
    message = f'Unable to locate repo root from {path}'
    raise RuntimeError(message)


def test_defaults_are_loaded() -> None:
    assert '.py' in command_literals_policy.COMMAND_LITERALS_SCAN_SUFFIXES
    assert 'justfile' in command_literals_policy.COMMAND_LITERALS_SCAN_EXACT_PATHS
    assert (
        'resources/registry/resources.json'
        in command_literals_policy.COMMAND_LITERALS_ALLOWED_PATHS
    )
    assert command_literals_policy.COMMAND_LITERALS_KEY_PATTERNS
    assert (
        command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT
        == COMMAND_PLANE_PUBLIC_ENTRYPOINT
    )
    assert ('control-plane',) in command_literals_policy.COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES
    assert (
        'tools/mcp/README.md'
        in command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS
    )
    assert 'tox.ini' in command_literals_policy.COMMAND_LITERALS_SCAN_EXACT_PATHS
    assert (
        'tox.ini'
        in command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS
    )
    assert (
        'pyproject.toml'
        in command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS
    )
    assert command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS
    noncanonical_labels = [
        item[0]
        for item in command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS
    ]
    assert 'hosted-first agentic workflow guidance' in noncanonical_labels
    assert 'agentic workflow profile without MCP profile' in noncanonical_labels
    assert 'module-layout changed-only without no-cache' in noncanonical_labels
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/'
        in command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS
    )
    assert command_literals_policy.COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS


def test_command_catalog_examples_do_not_publish_stale_agentic_workflow_forms() -> None:
    catalog_path = (
        _repo_root()
        / 'packages'
        / 'di-effect-cli'
        / 'src'
        / 'di_effect_cli'
        / 'pkgdata'
        / 'command_plane'
        / 'registry'
        / 'catalog.json'
    )
    payload = load_json_mapping_file(catalog_path)
    agentic_prefix = 'di-effect repo workflow ' + 'agentic'

    for row in payload['commands']:
        example = str(row.get('example') or '')
        assert not (example.startswith(agentic_prefix) and '--dry-run' in example)
        for profile in ('quick', 'standard'):
            profile_prefix = f'{agentic_prefix} --profile {profile}'
            assert not (example.startswith(profile_prefix) and '--mcp-profile' not in example)


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'command_literals.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'suffixes': ['.cfg'],
                'exact_paths': ['justfile'],
                'allowed_paths': ['./a/b.txt'],
            },
            'command_plane': {
                'allowed_prebuilt_prefixes': [['builtin']],
                'validated_paths': ['docs/demo.md'],
                'noncanonical_validated_paths': ['docs/entrypoints.md'],
                'derived_text_validated_paths': ['packages/demo/'],
                'noncanonical_patterns': [
                    {
                        'label': 'demo direct module',
                        'regex': 'python -m demo',
                        'guidance': 'use di-effect instead',
                    }
                ],
                'derived_text_patterns': [
                    {
                        'label': 'demo display literal',
                        'regex': 'command_name',
                        'guidance': 'derive command text',
                    }
                ],
            },
            'patterns': {
                'key': [{'label': 'k', 'regex': 'abc'}],
                'path': [{'label': 'p', 'regex': 'def'}],
            },
        },
    )
    monkeypatch.setenv('DI_EFFECT_COMMAND_LITERALS_POLICY_PATH', str(policy_path))
    module = importlib.reload(command_literals_policy)
    try:
        assert module.COMMAND_LITERALS_SCAN_SUFFIXES == ('.cfg',)
        assert module.COMMAND_LITERALS_SCAN_EXACT_PATHS == ('justfile',)
        assert module.COMMAND_LITERALS_ALLOWED_PATHS == ('a/b.txt',)
        assert module.COMMAND_LITERALS_COMMAND_PLANE_ENTRYPOINT == (COMMAND_PLANE_PUBLIC_ENTRYPOINT)
        assert module.COMMAND_LITERALS_ALLOWED_PREBUILT_PREFIXES == (('builtin',),)
        assert module.COMMAND_LITERALS_COMMAND_PLANE_VALIDATED_PATHS == ('docs/demo.md',)
        assert module.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_VALIDATED_PATHS == (
            'docs/entrypoints.md',
        )
        assert module.COMMAND_LITERALS_COMMAND_PLANE_NONCANONICAL_PATTERNS[0][0] == (
            'demo direct module'
        )
        assert module.COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_VALIDATED_PATHS == (
            'packages/demo/',
        )
        assert module.COMMAND_LITERALS_COMMAND_PLANE_DERIVED_TEXT_PATTERNS[0][0] == (
            'demo display literal'
        )
        assert [item[0] for item in module.COMMAND_LITERALS_KEY_PATTERNS] == ['k']
        assert [item[0] for item in module.COMMAND_LITERALS_PATH_PATTERNS] == ['p']
    finally:
        monkeypatch.delenv('DI_EFFECT_COMMAND_LITERALS_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_command_plane_entrypoint_residue() -> None:
    payload = {
        'scan': {
            'suffixes': ['.cfg'],
            'exact_paths': ['justfile'],
            'allowed_paths': [],
        },
        'command_plane': {
            'entrypoint': COMMAND_PLANE_PUBLIC_ENTRYPOINT,
            'allowed_prebuilt_prefixes': [['builtin']],
            'validated_paths': [],
            'noncanonical_validated_paths': [],
            'derived_text_validated_paths': [],
            'noncanonical_patterns': [],
            'derived_text_patterns': [],
        },
        'patterns': {
            'key': [],
            'path': [],
        },
    }

    with pytest.raises(
        ValueError,
        match='command_plane.entrypoint is derived from command-plane registry constants',
    ):
        command_literals_policy._apply_payload({}, payload)  # noqa: SLF001
