"""Tests for di_effect_tooling.repo.repo_ontology."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.repo_ontology.api as module
import di_effect_tooling.repo.repo_ontology.catalog as catalog_module
import di_effect_tooling.repo.repo_ontology.constants as constants_module
import di_effect_tooling.repo.repo_ontology.contracts as contracts_module
import di_effect_tooling.repo.repo_ontology.surfaces as surfaces_module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_repo_meta_fixture(root: Path) -> None:
    _write(
        root / constants_module.REPO_ASSET_KINDS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Asset kinds."',
                '',
                '[[kind]]',
                'name = "Capability"',
                'id_prefix = "cap"',
                'default_plane = "truth"',
                'default_authority = "canonical"',
                'description = "Capability truth."',
                'canonical_roots = ["openspec/specs"]',
                '',
                '[[kind]]',
                'name = "Policy"',
                'id_prefix = "pol"',
                'default_plane = "rule"',
                'default_authority = "canonical"',
                'description = "Policies."',
                'canonical_roots = [".config/tooling/repo"]',
                '',
                '[[kind]]',
                'name = "Assembly"',
                'id_prefix = "pkg"',
                'default_plane = "realization"',
                'default_authority = "canonical"',
                'description = "Assemblies."',
                'canonical_roots = ["packages"]',
                '',
                '[[kind]]',
                'name = "GeneratedView"',
                'id_prefix = "view"',
                'default_plane = "realization"',
                'default_authority = "derived"',
                'description = "Generated views."',
                'canonical_roots = ["docs/_generated", "var/artifacts"]',
                '',
                '[[kind]]',
                'name = "ProofSet"',
                'id_prefix = "prf"',
                'default_plane = "proof"',
                'default_authority = "canonical"',
                'description = "Proof sets."',
                'canonical_roots = ["tests"]',
                '',
                '[[kind]]',
                'name = "StateStream"',
                'id_prefix = "st"',
                'default_plane = "state"',
                'default_authority = "canonical"',
                'description = "State."',
                'canonical_roots = ["var"]',
            ]
        )
        + '\n',
    )
    _write(
        root / constants_module.REPO_RELATION_TYPES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Relation types."',
                '',
                '[[relation]]',
                'name = "defines"',
                'description = "Defines target."',
                '',
                '[[relation]]',
                'name = "projects_to"',
                'description = "Projects target."',
            ]
        )
        + '\n',
    )
    _write(
        root / constants_module.REPO_SURFACE_ROLES_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Surface roles."',
                '',
                '[[surface]]',
                'path = "openspec/specs"',
                'plane = "truth"',
                'role = "capability_truth"',
                'primary_asset_kind = "Capability"',
                'notes = "Capability truth."',
                '',
                '[[surface]]',
                'path = ".config/tooling/repo/meta"',
                'plane = "rule"',
                'role = "repo_meta_control"',
                'primary_asset_kind = "Policy"',
                'notes = "Repo meta."',
                '',
                '[[surface]]',
                'path = "packages"',
                'plane = "realization"',
                'role = "assemblies"',
                'primary_asset_kind = "Assembly"',
                'notes = "Assemblies."',
                '',
                '[[surface]]',
                'path = "docs/_generated"',
                'plane = "realization"',
                'role = "generated_views"',
                'primary_asset_kind = "GeneratedView"',
                'notes = "Generated docs."',
                '',
                '[[surface]]',
                'path = "tests"',
                'plane = "proof"',
                'role = "proof_sets"',
                'primary_asset_kind = "ProofSet"',
                'notes = "Proof."',
                '',
                '[[surface]]',
                'path = "var"',
                'plane = "state"',
                'role = "runtime_state"',
                'primary_asset_kind = "StateStream"',
                'notes = "State."',
            ]
        )
        + '\n',
    )
    _write(
        root / constants_module.REPO_PROJECTION_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-03-26"',
                'status = "active"',
                'description = "Projection contracts."',
                '',
                '[[projection]]',
                'name = "architecture_views"',
                'owner = "architecture-committee"',
                'canonical_inputs = [".config/tooling/repo/meta", "openspec/specs"]',
                'outputs = ["docs/_generated", "var/artifacts"]',
                'authority = "derived"',
                'rule = "Derived views only."',
            ]
        )
        + '\n',
    )
    _write(
        root / constants_module.REPO_AUTHORITY_CONTRACTS_PATH,
        '\n'.join(
            [
                '[meta]',
                'version = 1',
                'owner = "architecture-committee"',
                'updated = "2026-04-01"',
                'status = "active"',
                'description = "Authority contracts."',
                '',
                '[[authority]]',
                'name = "repo_meta.principles"',
                'owner = "architecture-committee"',
                'owner_path = ".config/tooling/repo/meta/principles.toml"',
                'realization_paths = []',
                'derived_paths = ["docs/_generated/repo_ontology_summary.md"]',
                'exception_policy = "central_registry_only"',
                'notes = "Principles authority."',
            ]
        )
        + '\n',
    )


# ============================================================================
# Tests
# ============================================================================


def test_load_repo_ontology_reads_canonical_rows(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)

    ontology = module.load_repo_ontology(tmp_path)

    assert ontology.root == tmp_path.resolve().as_posix()
    assert tuple(entry.name for entry in ontology.asset_kinds) == (
        'Capability',
        'Policy',
        'Assembly',
        'GeneratedView',
        'ProofSet',
        'StateStream',
    )
    assert ontology.surface_roles[1].path == '.config/tooling/repo/meta'
    assert ontology.projection_contracts[0].outputs == ('docs/_generated', 'var/artifacts')
    assert ontology.authority_contracts[0].owner_path == '.config/tooling/repo/meta/principles.toml'


def test_validate_repo_ontology_reports_cross_record_issues() -> None:
    ontology = contracts_module.RepoOntology(
        root='/repo',
        asset_kinds=(
            catalog_module.RepoAssetKind(
                name='Capability',
                id_prefix='cap',
                default_plane='truth',
                default_authority='canonical',
                description='Capability.',
                canonical_roots=('openspec/specs',),
            ),
            catalog_module.RepoAssetKind(
                name='Assembly',
                id_prefix='pkg',
                default_plane='realization',
                default_authority='canonical',
                description='Assembly.',
                canonical_roots=('packages',),
            ),
            catalog_module.RepoAssetKind(
                name='GeneratedView',
                id_prefix='cap',
                default_plane='realization',
                default_authority='derived',
                description='Generated.',
                canonical_roots=('docs/_generated',),
            ),
            catalog_module.RepoAssetKind(
                name='Policy',
                id_prefix='pol',
                default_plane='rule',
                default_authority='canonical',
                description='Policy.',
                canonical_roots=('.config/tooling/repo',),
            ),
            catalog_module.RepoAssetKind(
                name='ProofSet',
                id_prefix='prf',
                default_plane='proof',
                default_authority='canonical',
                description='Proof.',
                canonical_roots=('tests',),
            ),
            catalog_module.RepoAssetKind(
                name='StateStream',
                id_prefix='st',
                default_plane='state',
                default_authority='canonical',
                description='State.',
                canonical_roots=('var',),
            ),
        ),
        relation_types=(catalog_module.RepoRelationType(name='defines', description='Defines.'),),
        surface_roles=(
            surfaces_module.RepoSurfaceRole(
                path='openspec/specs',
                plane='truth',
                role='capability_truth',
                primary_asset_kind='Capability',
                notes='Truth.',
            ),
            surfaces_module.RepoSurfaceRole(
                path='.config/tooling/repo/meta',
                plane='rule',
                role='repo_meta_control',
                primary_asset_kind='Policy',
                notes='Rule.',
            ),
            surfaces_module.RepoSurfaceRole(
                path='packages',
                plane='realization',
                role='assemblies',
                primary_asset_kind='Assembly',
                notes='Assemblies.',
            ),
            surfaces_module.RepoSurfaceRole(
                path='docs/_generated',
                plane='truth',
                role='generated_views',
                primary_asset_kind='GeneratedView',
                notes='Wrong plane.',
            ),
            surfaces_module.RepoSurfaceRole(
                path='tests',
                plane='proof',
                role='proof_sets',
                primary_asset_kind='ProofSet',
                notes='Proof.',
            ),
            surfaces_module.RepoSurfaceRole(
                path='var',
                plane='state',
                role='runtime_state',
                primary_asset_kind='StateStream',
                notes='State.',
            ),
        ),
        projection_contracts=(
            surfaces_module.RepoProjectionContract(
                name='architecture_views',
                owner='architecture-committee',
                canonical_inputs=('.config/tooling/repo/meta',),
                outputs=('docs/_generated',),
                authority='derived',
                rule='Derived only.',
            ),
        ),
        authority_contracts=(
            contracts_module.RepoAuthorityContract(
                name='repo_meta.principles',
                owner='architecture-committee',
                owner_path='.config/tooling/repo/meta/principles.toml',
                realization_paths=(),
                derived_paths=('docs/_generated',),
                exception_policy='central_registry_only',
                notes='Principles.',
            ),
            contracts_module.RepoAuthorityContract(
                name='repo_meta.shadow',
                owner='architecture-committee',
                owner_path='.config/tooling/repo/meta/principles.toml',
                realization_paths=(),
                derived_paths=(),
                exception_policy='central_registry_only',
                notes='Shadow.',
            ),
        ),
    )

    issues = module.validate_repo_ontology(ontology)

    assert 'duplicate asset kind id_prefix `cap`' in issues
    assert (
        'surface `docs/_generated` plane `truth` does not match asset kind `GeneratedView` plane `realization`'
        in issues
    )
    assert (
        'projection `architecture_views` output `docs/_generated` resolves to non-derived plane `truth`'
        in issues
    )
    assert 'duplicate authority owner path `.config/tooling/repo/meta/principles.toml`' in issues
    assert 'repo ontology is missing a surface for plane `realization`' not in issues


def test_compile_repo_ontology_view_resolves_projection_surfaces(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)

    ontology = module.load_repo_ontology_strict(tmp_path)
    view = module.compile_repo_ontology_view(ontology)

    assert view['meta']['root'] == '.'
    assert view['summary']['asset_kind_count'] == 6
    assert view['planes'][2]['name'] == 'realization'
    assert view['surface_roles'][3]['primary_asset_kind_prefix'] == 'view'
    projection = view['projection_contracts'][0]
    authority = view['authority_contracts'][0]
    assert projection['canonical_inputs'][0]['surface_path'] == '.config/tooling/repo/meta'
    assert projection['outputs'][1]['surface_path'] == 'var'
    assert authority['owner_path']['surface_path'] == '.config/tooling/repo/meta'
