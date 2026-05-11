"""Tests for import boundary contract policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.contracts.imports.boundary.policy.state as import_boundary_contracts_policy
import di_effect_tooling.repo.runtime.changed_scope.governance_facts.payload as governance_facts
from di_effect_tooling.process.control_plane_env import CHANGED_SCOPE_AUTHORITY_ENV
from di_effect_tooling.process.control_plane_env import GOVERNANCE_FACTS_MANIFEST_ENV
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.files import (
    resolve_boundary_files as resolve_import_boundary_files,
)
from di_effect_tooling.repo.policy.contracts.imports.boundary.scope.fingerprint import (
    compute_fingerprint as compute_import_boundary_fingerprint,
)
from tests._json import write_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'packages' in import_boundary_contracts_policy.IMPORT_BOUNDARY_SCAN_ROOTS
    assert (
        'di_effect_core.injector.plan_ops'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES
    )
    assert (
        'Result'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
    )
    assert (
        import_boundary_contracts_policy.IMPORT_BOUNDARY_CONTRACTS_TARGET_ASSET_KIND == 'Assembly'
    )
    assert (
        import_boundary_contracts_policy.IMPORT_BOUNDARY_CONTRACTS_TARGET_SURFACE_ROLE
        == 'assemblies'
    )
    assert any(
        row.path_prefix == 'tests/' and row.source_scope_id == 'prf:repo-tests'
        for row in import_boundary_contracts_policy.IMPORT_BOUNDARY_SOURCE_SCOPE_ROWS
    )
    assert (
        'di-effect-tooling'
        in import_boundary_contracts_policy.IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/'
        ]
    )
    assert any(
        row.module == 'di_effect_tooling.repo.host_env.runtime.commands'
        and row.allowed_path_prefixes == ()
        for row in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS
    )
    assert any(
        row.module == 'di_effect_tooling.mcp.runtime.configuration.schema'
        and row.allowed_path_prefixes == ()
        for row in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS
    )
    forbidden_modules = {
        row.module
        for row in import_boundary_contracts_policy.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS
        if row.allowed_path_prefixes == ()
    }
    assert {
        'di_effect_tooling.mcp.runtime.configuration.schema_normalization',
        'di_effect_tooling.mcp.runtime.configuration.schema_requirements',
        'di_effect_tooling.mcp.runtime.configuration.schema_validation',
        'di_effect_tooling.mcp.runtime.assembly.normalize.profiles.names',
        'di_effect_tooling.mcp.runtime.assembly.normalize.profiles.requirements',
        'di_effect_tooling.mcp.runtime.assembly.normalize.profiles.values',
    } <= forbidden_modules


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'import_boundary_contracts.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["packages/di-effect-tooling/src/di_effect_tooling/repo/commands"]',
                'internal_module_exempt_path_prefixes = ["packages/di-effect-core/"]',
                '',
                '[rules]',
                'forbidden_internal_module_prefixes = ["di_effect_core.injector.plan_ops"]',
                'forbidden_core_primitive_class_names = ["Result", "Injector"]',
                '',
                '[contracts]',
                'target_asset_kind = "Assembly"',
                'target_surface_role = "assemblies"',
                '',
                '[[source_scope]]',
                'source_scope_id = "act:demo-scripts"',
                'source_asset_kind = "Action"',
                'source_surface_role = "actions"',
                'path_prefix = "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/"',
                'allowed_target_ids = ["pkg:di-effect-tooling"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH', str(policy_path))
    module = importlib.reload(import_boundary_contracts_policy)
    try:
        assert module.IMPORT_BOUNDARY_SCAN_ROOTS == (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands',
        )
        assert module.IMPORT_BOUNDARY_INTERNAL_MODULE_EXEMPT_PATH_PREFIXES == (
            'packages/di-effect-core/',
        )
        assert module.IMPORT_BOUNDARY_FORBIDDEN_INTERNAL_MODULE_PREFIXES == (
            'di_effect_core.injector.plan_ops',
        )
        assert {'Result', 'Injector'} == module.IMPORT_BOUNDARY_FORBIDDEN_CORE_PRIMITIVE_CLASS_NAMES
        assert any(
            row.module == 'di_effect_tooling.repo.host_env.runtime.commands'
            and row.allowed_path_prefixes == ()
            for row in module.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS
        )
        assert any(
            row.module == 'di_effect_tooling.mcp.runtime.configuration.schema'
            and row.allowed_path_prefixes == ()
            for row in module.IMPORT_BOUNDARY_FORBIDDEN_MODULE_IMPORT_ROWS
        )
        assert module.IMPORT_BOUNDARY_ALLOWED_TARGET_IDS_BY_PATH_PREFIX[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/'
        ] == ('pkg:di-effect-tooling',)
        assert module.IMPORT_BOUNDARY_ALLOWED_TARGET_PACKAGES_BY_PATH_PREFIX[
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/'
        ] == ('di-effect-tooling',)
    finally:
        monkeypatch.delenv('DI_EFFECT_IMPORT_BOUNDARY_CONTRACTS_PATH', raising=False)
        importlib.reload(module)


def test_resolve_boundary_files_scopes_to_manifest(tmp_path: Path) -> None:
    manifest = tmp_path / 'governance-facts.json'
    scoped_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    )
    ignored_file = tmp_path / 'tools' / 'ignored.py'
    scoped_file.parent.mkdir(parents=True, exist_ok=True)
    ignored_file.parent.mkdir(parents=True, exist_ok=True)
    scoped_file.write_text('VALUE = 1\n', encoding='utf-8')
    ignored_file.write_text('VALUE = 2\n', encoding='utf-8')
    write_json_mapping_file(
        manifest,
        governance_facts.build_governance_facts_payload(
            paths=[
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/runner.py',
                'tools/ignored.py',
            ]
        ),
        indent=2,
    )

    files = resolve_import_boundary_files(
        tmp_path,
        env={GOVERNANCE_FACTS_MANIFEST_ENV: str(manifest)},
        scan_roots=('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
    )

    assert files == [scoped_file]


def test_resolve_boundary_files_rejects_missing_governance_facts_when_authority_is_required(
    tmp_path: Path,
) -> None:
    scoped_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    )
    scoped_file.parent.mkdir(parents=True, exist_ok=True)
    scoped_file.write_text('VALUE = 1\n', encoding='utf-8')

    with pytest.raises(RuntimeError, match='governance-facts authority is required'):
        resolve_import_boundary_files(
            tmp_path,
            env={
                CHANGED_SCOPE_AUTHORITY_ENV: 'governance_facts',
            },
            scan_roots=('packages/di-effect-tooling/src/di_effect_tooling/repo/commands',),
        )


def test_compute_fingerprint_tracks_import_boundary_policy_file(tmp_path: Path) -> None:
    boundary_file = (
        tmp_path / 'packages/di-effect-tooling/src/di_effect_tooling/repo/commands' / 'runner.py'
    )
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'import_boundary_contracts.toml'
    boundary_file.parent.mkdir(parents=True, exist_ok=True)
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    boundary_file.write_text('VALUE = 1\n', encoding='utf-8')
    write_toml_mapping_text_file(
        policy_path,
        '[scan]\nroots = ["packages/di-effect-tooling/src/di_effect_tooling/repo/commands"]\n',
    )

    first = compute_import_boundary_fingerprint(tmp_path, [boundary_file])

    write_toml_mapping_text_file(policy_path, '[scan]\nroots = ["tools"]\n')

    second = compute_import_boundary_fingerprint(tmp_path, [boundary_file])

    assert first is not None
    assert second is not None
    assert first != second
