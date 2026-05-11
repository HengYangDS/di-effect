"""Tests for di_effect_tooling.repo.repo_ontology loading, validation, and view modules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.repo_ontology.loading as loading_module
import di_effect_tooling.repo.repo_ontology.model.authority as authority_module
import di_effect_tooling.repo.repo_ontology.model.catalog as catalog_module
import di_effect_tooling.repo.repo_ontology.model.constants as constants_module
import di_effect_tooling.repo.repo_ontology.model.coverage as coverage_module
import di_effect_tooling.repo.repo_ontology.model.ontology as ontology_module
import di_effect_tooling.repo.repo_ontology.model.projections as projections_module
import di_effect_tooling.repo.repo_ontology.model.surfaces as surfaces_module
import di_effect_tooling.repo.repo_ontology.validation.core as validation_module
import di_effect_tooling.repo.repo_ontology.view as view_module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_repo_meta_fixture(root: Path) -> None:
    write_text_fixture(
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
    write_text_fixture(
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
    write_text_fixture(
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
                '[coverage_taxonomy]',
                'contract_kinds = ["capability_truth", "machine_policy", "package_policy", "projection_policy", "proof_policy", "repo_meta", "state_record"]',
                'evidence_kinds = ["command_gate", "directory_record"]',
                'transition_kinds = ["projection_transition", "proof_transition", "realization_transition", "rule_transition", "state_transition", "truth_transition"]',
                'stop_kinds = ["evidence_gap", "projection_drift", "schema_drift", "state_truth_leak"]',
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
                '',
                '[[coverage]]',
                'surface_path = "openspec/specs"',
                'subject = "repo.capability"',
                'contracts = ["openspec/specs"]',
                'contract_kinds = ["capability_truth"]',
                'transition = "spec edit -> proof"',
                'transition_kind = "truth_transition"',
                'evidence = ["openspec validate --strict"]',
                'evidence_kinds = ["command_gate"]',
                'stop = "missing proof"',
                'stop_kind = "evidence_gap"',
                '',
                '[[coverage]]',
                'surface_path = ".config/tooling/repo/meta"',
                'subject = "repo.policy"',
                'contracts = [".config/tooling/repo/meta"]',
                'contract_kinds = ["repo_meta"]',
                'transition = "meta edit -> ontology check"',
                'transition_kind = "rule_transition"',
                'evidence = ["di-effect repo ontology generate --check"]',
                'evidence_kinds = ["command_gate"]',
                'stop = "invalid ontology"',
                'stop_kind = "schema_drift"',
                '',
                '[[coverage]]',
                'surface_path = "packages"',
                'subject = "repo.capability"',
                'contracts = ["packages"]',
                'contract_kinds = ["package_policy"]',
                'transition = "package edit -> tests"',
                'transition_kind = "realization_transition"',
                'evidence = ["python -m pytest"]',
                'evidence_kinds = ["command_gate"]',
                'stop = "missing tests"',
                'stop_kind = "evidence_gap"',
                '',
                '[[coverage]]',
                'surface_path = "docs/_generated"',
                'subject = "repo.docs"',
                'contracts = ["docs/_generated"]',
                'contract_kinds = ["projection_policy"]',
                'transition = "input edit -> generated view"',
                'transition_kind = "projection_transition"',
                'evidence = ["di-effect repo ontology generate --check"]',
                'evidence_kinds = ["command_gate"]',
                'stop = "stale generated view"',
                'stop_kind = "projection_drift"',
                '',
                '[[coverage]]',
                'surface_path = "tests"',
                'subject = "repo.proof"',
                'contracts = ["tests"]',
                'contract_kinds = ["proof_policy"]',
                'transition = "proof edit -> gate"',
                'transition_kind = "proof_transition"',
                'evidence = ["python -m pytest"]',
                'evidence_kinds = ["command_gate"]',
                'stop = "hidden waiver"',
                'stop_kind = "evidence_gap"',
                '',
                '[[coverage]]',
                'surface_path = "var"',
                'subject = "repo.runtime"',
                'contracts = ["var"]',
                'contract_kinds = ["state_record"]',
                'transition = "runtime event -> evidence"',
                'transition_kind = "state_transition"',
                'evidence = ["var/evidence/"]',
                'evidence_kinds = ["directory_record"]',
                'stop = "manual state truth"',
                'stop_kind = "state_truth_leak"',
            ]
        )
        + '\n',
    )
    write_text_fixture(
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
    write_text_fixture(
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

    ontology = loading_module.load_repo_ontology(tmp_path)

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
    assert ontology.surface_coverages[1].surface_path == '.config/tooling/repo/meta'
    assert ontology.surface_coverages[1].contract_kinds == ('repo_meta',)
    assert ontology.surface_coverages[1].transition_kind == 'rule_transition'
    assert ontology.projection_contracts[0].outputs == ('docs/_generated', 'var/artifacts')
    assert ontology.authority_contracts[0].owner_path == '.config/tooling/repo/meta/principles.toml'


def test_load_repo_ontology_infers_coverage_types_when_rows_omit_them(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    surface_roles_path = tmp_path / constants_module.REPO_SURFACE_ROLES_PATH
    text = surface_roles_path.read_text(encoding='utf-8')
    head, marker, tail = text.partition('[[coverage]]\n')
    omitted_prefixes = (
        'contract_kinds = ',
        'transition_kind = ',
        'evidence_kinds = ',
        'stop_kind = ',
    )
    compact_tail = '\n'.join(
        line for line in tail.splitlines() if not line.startswith(omitted_prefixes)
    )
    surface_roles_path.write_text(head + marker + compact_tail + '\n', encoding='utf-8')

    ontology = loading_module.load_repo_ontology_strict(tmp_path)
    coverages = {entry.surface_path: entry for entry in ontology.surface_coverages}

    assert coverages['tests'].contract_kinds == ('proof_policy',)
    assert coverages['packages'].evidence_kinds == ('command_gate',)
    assert coverages['docs/_generated'].transition_kind == 'projection_transition'
    assert coverages['.config/tooling/repo/meta'].stop_kind == 'schema_drift'


def test_validate_repo_ontology_reports_cross_record_issues() -> None:
    ontology = ontology_module.RepoOntology(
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
            projections_module.RepoProjectionContract(
                name='architecture_views',
                owner='architecture-committee',
                canonical_inputs=('.config/tooling/repo/meta',),
                outputs=('docs/_generated',),
                authority='derived',
                rule='Derived only.',
            ),
        ),
        authority_contracts=(
            authority_module.RepoAuthorityContract(
                name='repo_meta.principles',
                owner='architecture-committee',
                owner_path='.config/tooling/repo/meta/principles.toml',
                realization_paths=(),
                derived_paths=('docs/_generated',),
                exception_policy='central_registry_only',
                notes='Principles.',
            ),
            authority_module.RepoAuthorityContract(
                name='repo_meta.shadow',
                owner='architecture-committee',
                owner_path='.config/tooling/repo/meta/principles.toml',
                realization_paths=(),
                derived_paths=(),
                exception_policy='central_registry_only',
                notes='Shadow.',
            ),
        ),
        coverage_taxonomy=coverage_module.RepoCoverageTaxonomy(
            contract_kinds=(
                'capability_truth',
                'machine_policy',
                'package_policy',
                'projection_policy',
                'proof_policy',
                'repo_meta',
                'state_record',
            ),
            evidence_kinds=('command_gate', 'directory_record'),
            transition_kinds=(
                'projection_transition',
                'proof_transition',
                'realization_transition',
                'rule_transition',
                'state_transition',
                'truth_transition',
            ),
            stop_kinds=(
                'evidence_gap',
                'projection_drift',
                'schema_drift',
                'state_truth_leak',
            ),
        ),
        surface_coverages=(
            surfaces_module.RepoSurfaceCoverage(
                surface_path='openspec/specs',
                subject='repo.capability',
                contracts=('openspec/specs',),
                contract_kinds=('capability_truth',),
                transition='spec edit -> proof',
                transition_kind='truth_transition',
                evidence=('openspec validate --strict',),
                evidence_kinds=('command_gate',),
                stop='missing proof',
                stop_kind='evidence_gap',
            ),
            surfaces_module.RepoSurfaceCoverage(
                surface_path='.config/tooling/repo/meta',
                subject='repo.policy',
                contracts=('.config/tooling/repo/meta',),
                contract_kinds=('repo_meta',),
                transition='meta edit -> ontology check',
                transition_kind='rule_transition',
                evidence=('di-effect repo ontology generate --check',),
                evidence_kinds=('command_gate',),
                stop='invalid ontology',
                stop_kind='schema_drift',
            ),
            surfaces_module.RepoSurfaceCoverage(
                surface_path='packages',
                subject='repo.capability',
                contracts=('packages',),
                contract_kinds=('package_policy',),
                transition='package edit -> tests',
                transition_kind='realization_transition',
                evidence=('python -m pytest',),
                evidence_kinds=('command_gate',),
                stop='missing tests',
                stop_kind='evidence_gap',
            ),
            surfaces_module.RepoSurfaceCoverage(
                surface_path='docs/_generated',
                subject='repo.docs',
                contracts=('docs/_generated',),
                contract_kinds=('projection_policy',),
                transition='input edit -> generated view',
                transition_kind='projection_transition',
                evidence=('di-effect repo ontology generate --check',),
                evidence_kinds=('command_gate',),
                stop='stale generated view',
                stop_kind='projection_drift',
            ),
            surfaces_module.RepoSurfaceCoverage(
                surface_path='tests',
                subject='repo.proof',
                contracts=('tests',),
                contract_kinds=('proof_policy',),
                transition='proof edit -> gate',
                transition_kind='proof_transition',
                evidence=('python -m pytest',),
                evidence_kinds=('command_gate',),
                stop='hidden waiver',
                stop_kind='evidence_gap',
            ),
            surfaces_module.RepoSurfaceCoverage(
                surface_path='var',
                subject='repo.runtime',
                contracts=('var',),
                contract_kinds=('state_record',),
                transition='runtime event -> evidence',
                transition_kind='state_transition',
                evidence=('var/evidence/',),
                evidence_kinds=('directory_record',),
                stop='manual state truth',
                stop_kind='state_truth_leak',
            ),
        ),
    )

    issues = validation_module.validate_repo_ontology(ontology)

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

    ontology = loading_module.load_repo_ontology_strict(tmp_path)
    view = view_module.compile_repo_ontology_view(ontology)

    assert view['summary']['asset_kind_count'] == 6
    assert view['summary']['surface_coverage_count'] == 6
    assert view['planes'][2]['name'] == 'realization'
    assert view['surface_roles'][3]['primary_asset_kind_prefix'] == 'view'
    assert view['surface_coverage'][1]['subject'] == 'repo.policy'
    assert view['surface_coverage'][1]['contract_kinds'] == ['repo_meta']
    assert view['coverage_taxonomy']['transition_kinds'][0] == 'projection_transition'
    assert view['indexes']['coverage_subject_by_surface']['tests'] == 'repo.proof'
    assert view['indexes']['projection_coverage_surfaces']['architecture_views']['inputs'] == [
        '.config/tooling/repo/meta',
        'openspec/specs',
    ]
    assert view['indexes']['authority_coverage_surfaces']['repo_meta.principles'] == [
        '.config/tooling/repo/meta',
        'docs/_generated',
    ]
    projection = view['projection_contracts'][0]
    authority = view['authority_contracts'][0]
    assert projection['canonical_inputs'][0]['surface_path'] == '.config/tooling/repo/meta'
    assert projection['outputs'][1]['surface_path'] == 'var'
    assert authority['owner_path']['surface_path'] == '.config/tooling/repo/meta'


def test_validate_repo_ontology_rejects_unknown_coverage_subject(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    write_text_fixture(
        tmp_path / constants_module.REPO_PRINCIPLES_PATH,
        '\n'.join(
            [
                '[coverage]',
                'required_subject_ids = ["repo.capability"]',
            ]
        )
        + '\n',
    )
    surface_roles_path = tmp_path / constants_module.REPO_SURFACE_ROLES_PATH
    surface_roles_path.write_text(
        surface_roles_path.read_text(encoding='utf-8').replace(
            'subject = "repo.capability"',
            'subject = "repo.unknown"',
            1,
        ),
        encoding='utf-8',
    )

    ontology = loading_module.load_repo_ontology(tmp_path)
    issues = validation_module.validate_repo_ontology(ontology, root=tmp_path)

    assert (
        'surface coverage `openspec/specs` subject `repo.unknown` is not declared in '
        '.config/tooling/repo/meta/principles.toml'
    ) in issues


def test_validate_repo_ontology_cross_binds_projection_paths_to_coverage(tmp_path: Path) -> None:
    _write_repo_meta_fixture(tmp_path)
    surface_roles_path = tmp_path / constants_module.REPO_SURFACE_ROLES_PATH
    surface_roles_text = surface_roles_path.read_text(encoding='utf-8')
    start = surface_roles_text.index('[[coverage]]\nsurface_path = "packages"')
    end = surface_roles_text.index('\n[[coverage]]\nsurface_path = "docs/_generated"', start)
    surface_roles_path.write_text(
        surface_roles_text[:start] + surface_roles_text[end + 1 :],
        encoding='utf-8',
    )
    projection_path = tmp_path / constants_module.REPO_PROJECTION_CONTRACTS_PATH
    projection_path.write_text(
        projection_path.read_text(encoding='utf-8').replace(
            'canonical_inputs = [".config/tooling/repo/meta", "openspec/specs"]',
            'canonical_inputs = ["packages"]',
        ),
        encoding='utf-8',
    )

    ontology = loading_module.load_repo_ontology(tmp_path)
    issues = validation_module.validate_repo_ontology(ontology, root=tmp_path)

    assert 'surface `packages` must declare a coverage contract' in issues
    assert (
        'projection `architecture_views` input `packages` resolves to surface `packages` '
        'without coverage contract'
    ) in issues
