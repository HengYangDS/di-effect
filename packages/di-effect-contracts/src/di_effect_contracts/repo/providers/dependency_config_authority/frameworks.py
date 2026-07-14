"""Framework dependency admission records.

Responsibility: validate framework admission posture above resolver/probe status.
Usage: import from architecture capsules, provider-boundary checks, and proof-lane admission checks.
Boundary: framework admission value validation only; no imports from provider frameworks.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    FORBIDDEN_FRAMEWORK_SEMANTIC_CLAIMS,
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
    SUPPORT_POSITION_RETIRED,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SUPPORT_POSITION_SELECTED_SUPPORT,
)
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    SUPPORT_POSITIONS,
)
from di_effect_contracts.repo.providers.dependency_config_authority.normalization import (
    normalize_authority_text,
)
from di_effect_contracts.repo.providers.dependency_config_authority.normalization import (
    normalize_authority_tokens,
)
from di_effect_contracts.repo.providers.frameworks import FrameworkRoleMembrane
from di_effect_contracts.repo.providers.frameworks import validate_framework_role_membrane

# ============================================================================
# Types and Constants
# ============================================================================

_QUALITY_PROBE_FRAMEWORKS = frozenset(
    {'great-expectations', 'great_expectations', 'soda', 'soda-core', 'pandera'}
)
_QUALITY_PROBE_ONLY_FRAMEWORKS = frozenset({'great-expectations', 'great_expectations', 'soda'})
_PYDANTIC_CURRENT_MAJOR_LINE = 2
_PYDANTIC_CURRENT_FRAMEWORKS = frozenset(
    {
        'pydantic',
        f'pydantic{_PYDANTIC_CURRENT_MAJOR_LINE}',
        f'pydantic-v{_PYDANTIC_CURRENT_MAJOR_LINE}',
    }
)
_PYDANTIC_SETTINGS_FRAMEWORKS = frozenset({'pydantic-settings'})

# ============================================================================
# Public API
# ============================================================================


@frozen
class FrameworkDependencyAdmissionRecord:
    """Authority record for moving a framework beyond resolver/probe status."""

    framework: str
    support_position: str
    owner_package: str
    dependency_group: str
    config_boundary: str
    proof_command: str
    evidence_ref: str
    role_membrane: FrameworkRoleMembrane | None = None
    semantic_authority_claims: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_authority_tokens,
    )
    core_import_required: bool = False
    edge_setting_need_proven: bool = False

    def __attrs_post_init__(self) -> None:
        """Normalize framework admission fields."""
        for field_name in (
            'framework',
            'support_position',
            'owner_package',
            'dependency_group',
            'config_boundary',
            'proof_command',
            'evidence_ref',
        ):
            object.__setattr__(
                self,
                field_name,
                normalize_authority_text(getattr(self, field_name)),
            )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly framework admission record."""
        return {
            'schema_version': DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
            'framework': self.framework,
            'support_position': self.support_position,
            'owner_package': self.owner_package,
            'dependency_group': self.dependency_group,
            'config_boundary': self.config_boundary,
            'proof_command': self.proof_command,
            'evidence_ref': self.evidence_ref,
            'role_membrane': self.role_membrane.to_dict() if self.role_membrane else None,
            'semantic_authority_claims': list(self.semantic_authority_claims),
            'core_import_required': self.core_import_required,
            'edge_setting_need_proven': self.edge_setting_need_proven,
        }


def validate_framework_dependency_admission_record(
    record: FrameworkDependencyAdmissionRecord,
) -> tuple[str, ...]:
    """Return validation issues for one framework dependency admission record."""
    issues = []
    issues.extend(
        _missing_required_value_issues(
            {
                'framework': record.framework,
                'support_position': record.support_position,
                'owner_package': record.owner_package,
            },
            label='framework admission',
        )
    )
    if record.support_position and record.support_position not in SUPPORT_POSITIONS:
        issues.append(
            f'{record.framework or "framework.unresolved"} uses unsupported support_position'
        )
    issues.extend(_framework_position_issues(record))
    issues.extend(_framework_semantic_claim_issues(record))
    issues.extend(_framework_family_issues(record))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _missing_required_value_issues(values: dict[str, str], *, label: str) -> tuple[str, ...]:
    return tuple(
        f'{label} {field_name} must be non-empty'
        for field_name, value in values.items()
        if not normalize_authority_text(value)
    )


def _framework_position_issues(record: FrameworkDependencyAdmissionRecord) -> tuple[str, ...]:
    issues = []
    if record.support_position != SUPPORT_POSITION_SELECTED_SUPPORT:
        return tuple(issues)
    if record.role_membrane is None:
        issues.append(
            f'{record.framework or "framework.unresolved"} selected support requires role_membrane'
        )
    else:
        issues.extend(validate_framework_role_membrane(record.role_membrane))
    issues.extend(
        _missing_required_value_issues(
            {
                'dependency_group': record.dependency_group,
                'config_boundary': record.config_boundary,
                'proof_command': record.proof_command,
                'evidence_ref': record.evidence_ref,
            },
            label=f'{record.framework or "framework.unresolved"} selected support',
        )
    )
    return tuple(issues)


def _framework_semantic_claim_issues(record: FrameworkDependencyAdmissionRecord) -> tuple[str, ...]:
    claims = set(record.semantic_authority_claims)
    return tuple(
        f'{record.framework or "framework.unresolved"} must not claim {claim}'
        for claim in FORBIDDEN_FRAMEWORK_SEMANTIC_CLAIMS
        if claim in claims
    )


def _framework_family_issues(record: FrameworkDependencyAdmissionRecord) -> tuple[str, ...]:
    framework = _normalize_framework_name(record.framework)
    pydantic_major_line = _pydantic_major_line(framework)
    issues = []
    if framework in _QUALITY_PROBE_ONLY_FRAMEWORKS and record.support_position not in {
        SUPPORT_POSITION_RESOLVER_LANE,
        SUPPORT_POSITION_OPTIONAL_PROBE,
        SUPPORT_POSITION_RETIRED,
    }:
        issues.append(f'{record.framework} must remain resolver/probe only, not selected support')
    if framework in _QUALITY_PROBE_FRAMEWORKS and SEMANTIC_CLAIM_QUALITY_MEANING in set(
        record.semantic_authority_claims
    ):
        issues.append(f'{record.framework} must not own quality meaning')
    if (
        pydantic_major_line is not None
        and pydantic_major_line < _PYDANTIC_CURRENT_MAJOR_LINE
        and record.support_position != SUPPORT_POSITION_RETIRED
    ):
        issues.append(f'{record.framework} is below the current Pydantic major line')
    if framework in _PYDANTIC_CURRENT_FRAMEWORKS and record.core_import_required:
        issues.append(f'{record.framework} must not become an eager core import baseline')
    if framework in _PYDANTIC_SETTINGS_FRAMEWORKS:
        if record.core_import_required:
            issues.append('pydantic-settings must not become an eager core import baseline')
        if (
            record.support_position == SUPPORT_POSITION_SELECTED_SUPPORT
            and not record.edge_setting_need_proven
        ):
            issues.append('pydantic-settings selected support requires proven edge-setting need')
    return tuple(issues)


def _pydantic_major_line(value: str) -> int | None:
    if value == 'pydantic':
        return _PYDANTIC_CURRENT_MAJOR_LINE
    for prefix in ('pydantic-v', 'pydantic'):
        suffix = value.removeprefix(prefix)
        if suffix.isdecimal():
            return int(suffix)
    if value.startswith('pydantic<'):
        ceiling = value.removeprefix('pydantic<')
        if ceiling.isdecimal():
            return int(ceiling) - 1
    return None


def _normalize_framework_name(value: str) -> str:
    return normalize_authority_text(value).lower().replace('_', '-')
