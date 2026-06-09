"""Tests for dependency and configuration authority admission contracts."""

from di_effect_contracts.repo.providers.dependency_config_authority.config import (
    ConfigFormatAuthorityRecord,
)
from di_effect_contracts.repo.providers.dependency_config_authority.config import (
    validate_config_format_authority_record,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_ATTRS_FROZEN,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_DATACLASS,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_JSON,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_PYDANTIC_SETTINGS,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_TOML,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_FORMAT_YAML,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_SURFACE_EDGE_RUNTIME_SETTINGS,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_SURFACE_MACHINE_MAP,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_SURFACE_PYTHON_VALUE_OBJECT,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    CONFIG_SURFACE_REPO_POLICY,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SEMANTIC_CLAIM_QUALITY_MEANING,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SUPPORT_POSITION_OPTIONAL_PROBE,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SUPPORT_POSITION_RESOLVER_LANE,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SUPPORT_POSITION_SELECTED_SUPPORT,
)
from di_effect_contracts.repo.providers.dependency_config_authority.frameworks import (
    FrameworkDependencyAdmissionRecord,
)
from di_effect_contracts.repo.providers.dependency_config_authority.frameworks import (
    validate_framework_dependency_admission_record,
)
from di_effect_contracts.repo.providers.dependency_config_authority.requirements import (
    RequirementsProjectionAuthorityRecord,
)
from di_effect_contracts.repo.providers.dependency_config_authority.requirements import (
    validate_requirements_projection_authority_record,
)
from di_effect_contracts.repo.providers.frameworks import ROLE_KIND_PROOF_TOOL
from di_effect_contracts.repo.providers.frameworks import FrameworkRoleMembrane
from di_effect_contracts.repo.providers.frameworks import build_framework_role_membrane

# ============================================================================
# Private Helpers
# ============================================================================


def _selected_membrane() -> FrameworkRoleMembrane:
    return build_framework_role_membrane(
        membrane_id='membrane.dependency.pydantic-settings',
        domain='edge.settings',
        owner_package='di-effect-adapters',
        owner_ref='edge settings admission',
        framework='pydantic-settings',
        role='edge runtime settings provider',
        role_kind=ROLE_KIND_PROOF_TOOL,
        canonical_inputs=('env', 'TOML edge profile'),
        runtime_outputs=('typed edge settings object',),
        proof_obligations=('core-import-baseline', 'edge-settings-need'),
        fallback_path='stdlib env/TOML loaders',
        warm_alternate='existing CLI/env/TOML layering',
        cold_exit_substrate='manual attrs-frozen settings object',
        forbidden_ownership=('config-authority', 'di-authority'),
        deletion_test='Remove provider without changing core config authority.',
        agent_budget_note='Expose one settings capsule, not raw model fields.',
        performance_note='Measure import and parse cost before promotion.',
        promotion_evidence_refs=('edge-settings-proof',),
    )


# ============================================================================
# Tests
# ============================================================================


def test_requirements_projection_authority_accepts_generated_requirement_lane() -> None:
    record = RequirementsProjectionAuthorityRecord(
        path='.config/requirements/requirements-dev.lock',
        source_authority='pyproject.toml tool.di_effect.dev_requirements',
        regeneration_command='uv pip compile --universal --no-strip-markers',
        install_or_proof_lane='canonical host-env readiness',
    )

    assert validate_requirements_projection_authority_record(record) == ()
    assert record.to_dict()['generated_projection'] is True


def test_requirements_projection_authority_rejects_split_requirements_authority() -> None:
    record = RequirementsProjectionAuthorityRecord(
        path='requirements.txt',
        source_authority='.config/requirements/requirements-dev.lock',
        regeneration_command='',
        install_or_proof_lane='local install',
        generated_projection=False,
    )

    assert validate_requirements_projection_authority_record(record) == (
        'requirements projection regeneration_command must be non-empty',
        'requirements.txt must be a generated projection',
        'requirements.txt source_authority must not be another requirements or lock projection',
    )


def test_config_format_authority_accepts_repo_toml_and_generated_json_map() -> None:
    repo_policy = ConfigFormatAuthorityRecord(
        surface_id='optional-dependencies-policy',
        surface_kind=CONFIG_SURFACE_REPO_POLICY,
        format=CONFIG_FORMAT_TOML,
        source_authority='.config/tooling/repo/optional_dependencies.toml',
    )
    machine_map = ConfigFormatAuthorityRecord(
        surface_id='command-plane-registry-projection',
        surface_kind=CONFIG_SURFACE_MACHINE_MAP,
        format=CONFIG_FORMAT_JSON,
        source_authority='command-plane registry source tables',
        generated_machine_map=True,
    )

    assert validate_config_format_authority_record(repo_policy) == ()
    assert validate_config_format_authority_record(machine_map) == ()


def test_config_format_authority_rejects_yaml_or_json_as_human_policy() -> None:
    yaml_policy = ConfigFormatAuthorityRecord(
        surface_id='repo-policy-yaml',
        surface_kind=CONFIG_SURFACE_REPO_POLICY,
        format=CONFIG_FORMAT_YAML,
        source_authority='hand-authored policy',
    )
    json_policy = ConfigFormatAuthorityRecord(
        surface_id='repo-policy-json',
        surface_kind=CONFIG_SURFACE_REPO_POLICY,
        format=CONFIG_FORMAT_JSON,
        source_authority='hand-authored policy',
    )

    assert validate_config_format_authority_record(yaml_policy) == (
        'repo-policy-yaml repo policy config must use TOML authority',
        'repo-policy-yaml YAML config requires an explicit tool mandate',
    )
    assert validate_config_format_authority_record(json_policy) == (
        'repo-policy-json repo policy config must use TOML authority',
        'repo-policy-json JSON config is limited to explicit machine maps',
    )


def test_config_format_authority_keeps_attrs_as_default_value_object_model() -> None:
    attrs_record = ConfigFormatAuthorityRecord(
        surface_id='framework-admission-record',
        surface_kind=CONFIG_SURFACE_PYTHON_VALUE_OBJECT,
        format=CONFIG_FORMAT_ATTRS_FROZEN,
        source_authority='di-effect-contracts',
    )
    dataclass_record = ConfigFormatAuthorityRecord(
        surface_id='mixed-value-object-record',
        surface_kind=CONFIG_SURFACE_PYTHON_VALUE_OBJECT,
        format=CONFIG_FORMAT_DATACLASS,
        source_authority='di-effect-contracts',
        adjacent_value_object_frameworks=(CONFIG_FORMAT_ATTRS_FROZEN,),
    )

    assert validate_config_format_authority_record(attrs_record) == ()
    assert validate_config_format_authority_record(dataclass_record) == (
        'mixed-value-object-record dataclass value objects require stdlib bootstrap or external interface need',
        'mixed-value-object-record dataclass value objects must not split adjacent attrs-frozen subjects',
    )


def test_pydantic_settings_config_stays_edge_runtime_settings() -> None:
    record = ConfigFormatAuthorityRecord(
        surface_id='service-edge-settings',
        surface_kind=CONFIG_SURFACE_EDGE_RUNTIME_SETTINGS,
        format=CONFIG_FORMAT_PYDANTIC_SETTINGS,
        source_authority='edge adapter settings membrane',
        proof_command='python -m pytest --no-cov tests/unit/di_effect_adapters',
    )
    bad_record = ConfigFormatAuthorityRecord(
        surface_id='core-settings',
        surface_kind=CONFIG_SURFACE_REPO_POLICY,
        format=CONFIG_FORMAT_PYDANTIC_SETTINGS,
        source_authority='core config',
        selected_as_core_substrate=True,
    )

    assert validate_config_format_authority_record(record) == ()
    assert validate_config_format_authority_record(bad_record) == (
        'core-settings repo policy config must use TOML authority',
        'core-settings pydantic-settings must not be a core substrate',
        'core-settings pydantic-settings must stay at edge runtime settings',
        'core-settings pydantic-settings admission requires proof_command',
    )


def test_framework_admission_keeps_pydantic_optional_and_rejects_old_major_line() -> None:
    current_pydantic = FrameworkDependencyAdmissionRecord(
        framework='pydantic',
        support_position=SUPPORT_POSITION_OPTIONAL_PROBE,
        owner_package='di-effect-stdlib',
        dependency_group='optional-pydantic',
        config_boundary='public boundary validation',
        proof_command='di-effect repo check config ci-runtime-policy',
        evidence_ref='runtime-readiness.pydantic-optionality',
    )
    old_major_line = FrameworkDependencyAdmissionRecord(
        framework='pydantic-v0',
        support_position=SUPPORT_POSITION_RESOLVER_LANE,
        owner_package='di-effect-stdlib',
        dependency_group='optional-pydantic',
        config_boundary='none',
        proof_command='none',
        evidence_ref='none',
    )

    assert validate_framework_dependency_admission_record(current_pydantic) == ()
    assert validate_framework_dependency_admission_record(old_major_line) == (
        'pydantic-v0 is below the current Pydantic major line',
    )


def test_framework_admission_rejects_quality_tools_as_semantic_owners() -> None:
    record = FrameworkDependencyAdmissionRecord(
        framework='great_expectations',
        support_position=SUPPORT_POSITION_SELECTED_SUPPORT,
        owner_package='di-effect-data',
        dependency_group='dataeng',
        config_boundary='quality projection',
        proof_command='python -m pytest --no-cov tests/unit/di_effect_data',
        evidence_ref='quality-proof',
        semantic_authority_claims=(SEMANTIC_CLAIM_QUALITY_MEANING,),
    )

    assert validate_framework_dependency_admission_record(record) == (
        'great_expectations selected support requires role_membrane',
        'great_expectations must not claim quality-meaning',
        'great_expectations must remain resolver/probe only, not selected support',
        'great_expectations must not own quality meaning',
    )


def test_framework_admission_accepts_selected_edge_pydantic_settings_with_membrane() -> None:
    record = FrameworkDependencyAdmissionRecord(
        framework='pydantic-settings',
        support_position=SUPPORT_POSITION_SELECTED_SUPPORT,
        owner_package='di-effect-adapters',
        dependency_group='edge-settings',
        config_boundary='edge runtime settings only',
        proof_command='python -m pytest --no-cov tests/unit/di_effect_adapters',
        evidence_ref='edge-settings-proof',
        role_membrane=_selected_membrane(),
        edge_setting_need_proven=True,
    )

    assert validate_framework_dependency_admission_record(record) == ()


def test_framework_admission_rejects_selected_without_full_membrane_or_edge_need() -> None:
    record = FrameworkDependencyAdmissionRecord(
        framework='pydantic-settings',
        support_position=SUPPORT_POSITION_SELECTED_SUPPORT,
        owner_package='di-effect-adapters',
        dependency_group='edge-settings',
        config_boundary='edge runtime settings only',
        proof_command='python -m pytest --no-cov tests/unit/di_effect_adapters',
        evidence_ref='edge-settings-proof',
        core_import_required=True,
    )

    assert validate_framework_dependency_admission_record(record) == (
        'pydantic-settings selected support requires role_membrane',
        'pydantic-settings must not become an eager core import baseline',
        'pydantic-settings selected support requires proven edge-setting need',
    )
