"""Requirements projection authority records.

Responsibility: validate requirements and lockfile projection authority declarations.
Usage: import from dependency checks, architecture capsules, and proof-lane admission checks.
Boundary: requirements projection value validation only; no filesystem or resolver IO.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
)
from di_effect_contracts.repo.providers.dependency_config_authority.normalization import (
    normalize_authority_text,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class RequirementsProjectionAuthorityRecord:
    """Authority record for one generated requirements or lock projection."""

    path: str
    source_authority: str
    regeneration_command: str
    install_or_proof_lane: str
    generated_projection: bool = True

    def __attrs_post_init__(self) -> None:
        """Normalize projection authority fields."""
        object.__setattr__(self, 'path', normalize_authority_text(self.path))
        object.__setattr__(
            self,
            'source_authority',
            normalize_authority_text(self.source_authority),
        )
        object.__setattr__(
            self,
            'regeneration_command',
            normalize_authority_text(self.regeneration_command),
        )
        object.__setattr__(
            self,
            'install_or_proof_lane',
            normalize_authority_text(self.install_or_proof_lane),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly requirements projection record."""
        return {
            'schema_version': DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
            'path': self.path,
            'source_authority': self.source_authority,
            'regeneration_command': self.regeneration_command,
            'install_or_proof_lane': self.install_or_proof_lane,
            'generated_projection': self.generated_projection,
        }


def validate_requirements_projection_authority_record(
    record: RequirementsProjectionAuthorityRecord,
) -> tuple[str, ...]:
    """Return validation issues for one requirements projection authority record."""
    issues = []
    issues.extend(
        _missing_required_value_issues(
            {
                'path': record.path,
                'source_authority': record.source_authority,
                'regeneration_command': record.regeneration_command,
                'install_or_proof_lane': record.install_or_proof_lane,
            },
            label='requirements projection',
        )
    )
    if not record.generated_projection:
        issues.append(f'{record.path or "requirements.unresolved"} must be a generated projection')
    if _looks_like_requirements_projection(record.source_authority):
        issues.append(
            f'{record.path or "requirements.unresolved"} source_authority must not be another '
            'requirements or lock projection'
        )
    if record.path and not _looks_like_requirements_projection(record.path):
        issues.append(f'{record.path} must be a requirements .txt or .lock projection path')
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


def _looks_like_requirements_projection(value: str) -> bool:
    normalized = normalize_authority_text(value)
    return normalized.endswith('.lock') or (
        normalized.endswith('.txt') and 'requirements' in normalized
    )
