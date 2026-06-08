"""Config format authority records.

Responsibility: validate config format and Python value-object authority declarations.
Usage: import from repo config policy, architecture capsules, and proof-lane admission checks.
Boundary: config authority value validation only; no config file parsing or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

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
from di_effect_contracts.repo.providers.dependency_config_authority.constants import CONFIG_FORMATS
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
from di_effect_contracts.repo.providers.dependency_config_authority.constants import CONFIG_SURFACES
from di_effect_contracts.repo.providers.dependency_config_authority.constants import (
    DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
)
from di_effect_contracts.repo.providers.dependency_config_authority.normalization import (
    normalize_authority_text,
)
from di_effect_contracts.repo.providers.dependency_config_authority.normalization import (
    normalize_authority_tokens,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ConfigFormatAuthorityRecord:
    """Authority record for one configuration or Python value-object surface."""

    surface_id: str
    surface_kind: str
    format: str
    source_authority: str
    tool_mandate: str = ''
    generated_machine_map: bool = False
    provider: str = ''
    role: str = ''
    selected_as_core_substrate: bool = False
    proof_command: str = ''
    stdlib_bootstrap_required: bool = False
    external_interface_required: bool = False
    adjacent_value_object_frameworks: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_authority_tokens,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize config authority fields."""
        for field_name in (
            'surface_id',
            'surface_kind',
            'format',
            'source_authority',
            'tool_mandate',
            'provider',
            'role',
            'proof_command',
        ):
            object.__setattr__(
                self,
                field_name,
                normalize_authority_text(getattr(self, field_name)),
            )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly config authority record."""
        return {
            'schema_version': DEPENDENCY_CONFIG_AUTHORITY_SCHEMA_VERSION,
            'surface_id': self.surface_id,
            'surface_kind': self.surface_kind,
            'format': self.format,
            'source_authority': self.source_authority,
            'tool_mandate': self.tool_mandate,
            'generated_machine_map': self.generated_machine_map,
            'provider': self.provider,
            'role': self.role,
            'selected_as_core_substrate': self.selected_as_core_substrate,
            'proof_command': self.proof_command,
            'stdlib_bootstrap_required': self.stdlib_bootstrap_required,
            'external_interface_required': self.external_interface_required,
            'adjacent_value_object_frameworks': list(self.adjacent_value_object_frameworks),
        }


def validate_config_format_authority_record(
    record: ConfigFormatAuthorityRecord,
) -> tuple[str, ...]:
    """Return validation issues for one config format authority record."""
    issues = []
    issues.extend(
        _missing_required_value_issues(
            {
                'surface_id': record.surface_id,
                'surface_kind': record.surface_kind,
                'format': record.format,
                'source_authority': record.source_authority,
            },
            label='config authority',
        )
    )
    if record.surface_kind and record.surface_kind not in CONFIG_SURFACES:
        issues.append(f'{record.surface_id or "config.unresolved"} uses unsupported surface_kind')
    if record.format and record.format not in CONFIG_FORMATS:
        issues.append(f'{record.surface_id or "config.unresolved"} uses unsupported format')
    issues.extend(_config_matrix_issues(record))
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


def _config_matrix_issues(record: ConfigFormatAuthorityRecord) -> tuple[str, ...]:
    issues = []
    if record.surface_kind == CONFIG_SURFACE_REPO_POLICY and record.format != CONFIG_FORMAT_TOML:
        issues.append(f'{record.surface_id} repo policy config must use TOML authority')
    if record.surface_kind == CONFIG_SURFACE_MACHINE_MAP:
        if record.format != CONFIG_FORMAT_JSON:
            issues.append(f'{record.surface_id} machine map config must use JSON')
        if not record.generated_machine_map:
            issues.append(
                f'{record.surface_id} machine map config must be generated or tool-native'
            )
    if record.format == CONFIG_FORMAT_YAML and not record.tool_mandate:
        issues.append(f'{record.surface_id} YAML config requires an explicit tool mandate')
    if record.format == CONFIG_FORMAT_JSON and record.surface_kind != CONFIG_SURFACE_MACHINE_MAP:
        issues.append(f'{record.surface_id} JSON config is limited to explicit machine maps')
    if record.format == CONFIG_FORMAT_PYDANTIC_SETTINGS:
        issues.extend(_pydantic_settings_config_issues(record))
    if record.surface_kind == CONFIG_SURFACE_PYTHON_VALUE_OBJECT:
        issues.extend(_python_value_object_issues(record))
    return tuple(issues)


def _pydantic_settings_config_issues(record: ConfigFormatAuthorityRecord) -> tuple[str, ...]:
    issues = []
    if record.selected_as_core_substrate:
        issues.append(f'{record.surface_id} pydantic-settings must not be a core substrate')
    if record.surface_kind != CONFIG_SURFACE_EDGE_RUNTIME_SETTINGS:
        issues.append(f'{record.surface_id} pydantic-settings must stay at edge runtime settings')
    if not record.proof_command:
        issues.append(f'{record.surface_id} pydantic-settings admission requires proof_command')
    return tuple(issues)


def _python_value_object_issues(record: ConfigFormatAuthorityRecord) -> tuple[str, ...]:
    issues = []
    if record.format not in {CONFIG_FORMAT_ATTRS_FROZEN, CONFIG_FORMAT_DATACLASS}:
        issues.append(
            f'{record.surface_id} Python value object config must use attrs-frozen or dataclass'
        )
        return tuple(issues)
    if record.format == CONFIG_FORMAT_DATACLASS and not (
        record.stdlib_bootstrap_required or record.external_interface_required
    ):
        issues.append(
            f'{record.surface_id} dataclass value objects require stdlib bootstrap or external interface need'
        )
    if record.format == CONFIG_FORMAT_DATACLASS and CONFIG_FORMAT_ATTRS_FROZEN in set(
        record.adjacent_value_object_frameworks
    ):
        issues.append(
            f'{record.surface_id} dataclass value objects must not split adjacent attrs-frozen subjects'
        )
    return tuple(issues)
