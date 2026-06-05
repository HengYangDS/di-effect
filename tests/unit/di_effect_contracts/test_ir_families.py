"""Tests for shared IR-family contract records."""

from di_effect_contracts.repo.ir.families import IR_FAMILY_SCHEMA_VERSION
from di_effect_contracts.repo.ir.families import IR_RAIL_CAPABILITY
from di_effect_contracts.repo.ir.families import IR_RAIL_SYSTEM
from di_effect_contracts.repo.ir.families import build_ir_family
from di_effect_contracts.repo.ir.families import validate_ir_families
from di_effect_contracts.repo.ir.families import validate_ir_family


def test_ir_family_projects_schema_and_normalized_fields() -> None:
    family = build_ir_family(
        family_id=' subject-graph-ir ',
        rail=' System ',
        owns=' subject owners and proof closures ',
        allowed_backends=[' repo-scanner ', 'pants-target-graph'],
        forbidden_ownership=[' filesystem-search-as-truth '],
    )

    assert validate_ir_family(family) == ()
    assert family.to_dict() == {
        'schema_version': IR_FAMILY_SCHEMA_VERSION,
        'family_id': 'subject-graph-ir',
        'rail': 'system',
        'owns': 'subject owners and proof closures',
        'allowed_backends': ['repo-scanner', 'pants-target-graph'],
        'forbidden_ownership': ['filesystem-search-as-truth'],
    }


def test_ir_family_validation_rejects_unsupported_rail_and_empty_fields() -> None:
    family = build_ir_family(
        family_id='query-ir',
        rail='vendor',
        owns='',
        allowed_backends=(),
        forbidden_ownership=(),
    )

    assert validate_ir_family(family) == (
        'query-ir missing owns',
        'query-ir uses unsupported rail: vendor',
        'query-ir missing allowed_backends',
        'query-ir missing forbidden_ownership',
    )


def test_ir_family_validation_reports_missing_required_ids_and_rails() -> None:
    family = build_ir_family(
        family_id='intent-ir',
        rail=IR_RAIL_SYSTEM,
        owns='intent',
        allowed_backends=('chat-importer',),
        forbidden_ownership=('hidden-memory',),
    )

    assert validate_ir_families(
        (family,),
        required_family_ids=('intent-ir', 'native-hot-path-ir'),
        required_rails=(IR_RAIL_SYSTEM, IR_RAIL_CAPABILITY),
        missing_label='terminal IR families',
    ) == (
        'missing terminal IR families: native-hot-path-ir',
        'terminal IR families must include the capability rail',
    )


def test_ir_family_validation_reports_duplicate_family_ids() -> None:
    family = build_ir_family(
        family_id='evidence-ir',
        rail='shared',
        owns='evidence refs',
        allowed_backends=('repo-evidence-store',),
        forbidden_ownership=('dashboard-state-as-fact',),
    )

    assert validate_ir_families((family, family)) == ('duplicate IR family: evidence-ir',)
