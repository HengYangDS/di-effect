"""Tests for terminal architecture contract helpers."""

from collections.abc import Mapping
from pathlib import Path
from typing import cast

from attrs import evolve

from di_effect_contracts.repo.ir.families import IR_FAMILY_SCHEMA_VERSION
from di_effect_contracts.repo.providers.frameworks import FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION
from di_effect_contracts.repo.providers.frameworks import SUPPORT_STATUS_CURRENT_LTS
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TerminalArchitectureContract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    collect_terminal_framework_overclaim_issues,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_role_membranes,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import (
    REQUIRED_TERMINAL_IR_FAMILIES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import terminal_ir_families
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    REQUIRED_TERMINAL_ROLE_MEMBRANES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    terminal_role_membranes,
)


def test_terminal_architecture_contract_projects_required_taxonomy_and_membranes() -> None:
    contract = terminal_architecture_contract()

    assert validate_terminal_architecture_contract(contract) == ()
    payload = contract.to_dict()
    assert payload['schema_version'] == TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION
    assert payload['support_claim'] == 'target-contract-only'
    assert payload['public_flow'] == ['Declare', 'Compile', 'Run', 'Prove', 'Evolve']
    assert payload['implementation_flow'] == [
        'Declaration',
        'ArtifactEnvelope',
        'TypedIR',
        'EffectProgram',
        'InjectedHandlerEnv',
        'Result',
        'EvidenceBundle',
        'ChronicleFact',
    ]

    ir_rows = cast(list[Mapping[str, object]], payload['ir_families'])
    family_ids = {row['family_id'] for row in ir_rows}
    assert set(REQUIRED_TERMINAL_IR_FAMILIES) <= family_ids
    rails = {row['rail'] for row in ir_rows}
    assert {'system', 'capability'} <= rails
    for family in ir_rows:
        assert family['schema_version'] == IR_FAMILY_SCHEMA_VERSION
        assert family['owns']
        assert family['allowed_backends']
        assert family['forbidden_ownership']

    membrane_rows = cast(list[Mapping[str, object]], payload['role_membranes'])
    membrane_ids = {row['membrane_id'] for row in membrane_rows}
    assert set(REQUIRED_TERMINAL_ROLE_MEMBRANES) <= membrane_ids
    for membrane in membrane_rows:
        assert membrane['schema_version'] == FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION
        assert membrane['support_status'] == 'target-design'
        assert membrane['domain'] != 'global'
        assert membrane['canonical_inputs']
        assert membrane['runtime_outputs']
        assert membrane['proof_obligations']
        assert membrane['forbidden_ownership']
        assert membrane['deletion_test']
        assert membrane['agent_budget_note']
        assert membrane['performance_note']


def test_terminal_role_membrane_validation_rejects_current_support_without_evidence() -> None:
    membrane = evolve(
        terminal_role_membranes()[0],
        support_status=SUPPORT_STATUS_CURRENT_LTS,
        promotion_evidence_refs=(),
    )
    missing_ids = sorted(set(REQUIRED_TERMINAL_ROLE_MEMBRANES) - {membrane.membrane_id})

    assert validate_terminal_role_membranes((membrane,)) == (
        f'missing terminal role membranes: {",".join(missing_ids)}',
        'membrane.proof.pants current-lts support requires promotion evidence refs',
    )


def test_terminal_architecture_validation_rejects_missing_ir_family() -> None:
    base = terminal_architecture_contract()
    contract = TerminalArchitectureContract(
        ir_families=tuple(
            family for family in base.ir_families if family.family_id != 'native-hot-path-ir'
        ),
        role_membranes=base.role_membranes,
    )

    assert validate_terminal_architecture_contract(contract) == (
        'missing terminal IR families: native-hot-path-ir',
    )


def test_terminal_ir_taxonomy_covers_full_bp034_query_and_capability_band() -> None:
    families = {family.family_id: family for family in terminal_ir_families()}

    assert set(REQUIRED_TERMINAL_IR_FAMILIES) == set(families)
    assert len(families) == 25
    assert families['policy-ir'].rail == 'system'
    assert families['query-ir'].rail == 'capability'
    assert families['training-ir'].rail == 'capability'
    assert families['backtest-ir'].rail == 'capability'
    assert families['portfolio-risk-ir'].rail == 'capability'
    assert families['service-boundary-ir'].rail == 'capability'

    query_backends = set(families['query-ir'].allowed_backends)
    assert {
        'ibis',
        'substrait',
        'sqlglot',
        'duckdb',
        'datafusion',
        'dolphindb-sql-script',
    } <= query_backends
    assert 'universal-query-ir-as-all-ir' in families['query-ir'].forbidden_ownership
    assert all(
        'ibis' not in family.allowed_backends
        for family in families.values()
        if family.family_id != 'query-ir'
    )


def test_terminal_role_membrane_registry_covers_bp034_framework_anchors() -> None:
    membranes = {membrane.membrane_id: membrane for membrane in terminal_role_membranes()}

    assert set(REQUIRED_TERMINAL_ROLE_MEMBRANES) == set(membranes)
    assert len(membranes) == 19
    assert {
        'pants',
        'dagger',
        'temporal',
        'seatunnel',
        'dolphindb',
        'openmetadata',
        'openlineage',
        'opentelemetry',
        'arrow',
        'parquet',
        'zarr',
        'icechunk',
        'polars',
        'duckdb',
        'datafusion',
        'ibis',
        'sqlglot',
        'substrait',
        'rust',
    } == {membrane.framework for membrane in membranes.values()}
    assert all(membrane.support_status == 'target-design' for membrane in membranes.values())
    assert all(membrane.deletion_test for membrane in membranes.values())
    assert all(membrane.performance_note for membrane in membranes.values())
    assert membranes['membrane.query.ibis'].role_kind == 'front_end'
    assert membranes['membrane.query.substrait'].role_kind == 'compiler_target'


def test_collect_terminal_framework_overclaim_issues_flags_current_support_claim(
    tmp_path: Path,
) -> None:
    doc = tmp_path / 'docs' / 'guide.md'
    doc.parent.mkdir()
    doc.write_text(
        'Pants is current-active production support for proof graph selection.\n',
        encoding='utf-8',
    )

    assert collect_terminal_framework_overclaim_issues(tmp_path, paths=(doc,)) == (
        'docs/guide.md:1: target framework `pants` is described with current-support language '
        'without a target-design qualifier',
    )


def test_collect_terminal_framework_overclaim_issues_allows_target_design_qualifier(
    tmp_path: Path,
) -> None:
    doc = tmp_path / 'docs' / 'guide.md'
    doc.parent.mkdir()
    doc.write_text(
        'Pants is target-design, not current-active support for proof graph selection.\n',
        encoding='utf-8',
    )

    assert collect_terminal_framework_overclaim_issues(tmp_path, paths=(doc,)) == ()
