"""Metadata validation workflow.

Responsibility: Validate metadata keys, types, profiles, and policy semantics.
Usage: Use to lint metadata before pipeline execution.
Boundary: Orchestration only; value-type validation lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

from di_effect_core.diagnostics.validation import issue
from di_effect_core.policy.engine import PolicyEngine
from di_effect_data.metadata.normalize import normalize_metadata
from di_effect_data.metadata.policy.evaluation import validate_policy_semantics
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.registry.definitions.keys import is_valid_metadata_key
from di_effect_data.metadata.registry.definitions.scope_types import ALLOWED_METADATA_SCOPES
from di_effect_data.metadata.validation.issue_levels import LEVEL_ERROR
from di_effect_data.metadata.validation.issue_levels import LEVEL_WARNING
from di_effect_data.metadata.validation.types import validate_value_type

# ============================================================================
# Public API
# ============================================================================


def validate_metadata(
    metadata: Mapping[object, object] | None,
    *,
    registry: MetadataRegistry | None = None,
    strict: bool | None = None,
    scope: str | None = None,
    profile: str | None = None,
    policy_engine: PolicyEngine | None = None,
) -> list:
    """Validate metadata keys, value types, profile requirements, and policy rules.

    An empty mapping is validated like any other, so a profile's required keys are missing from it.
    ``strict=None`` reads the registry's declared default.
    """
    issues = []
    registry = registry or DEFAULT_METADATA_REGISTRY
    strict = registry.resolve_strict(strict)
    values = normalize_metadata(cast("Mapping[str, object] | None", metadata))

    if scope is not None and scope not in ALLOWED_METADATA_SCOPES:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"metadata scope '{scope}' is invalid",
            )
        )
        return issues

    for key, value in values.items():
        if not isinstance(key, str):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message="metadata key must be a string",
                    key=str(key),
                )
            )
            continue
        if not is_valid_metadata_key(key):
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message="metadata key must be lower-case and dot-separated",
                    key=key,
                )
            )
            continue

        if registry.allow_all:
            continue

        registry_key = registry.get_key(key)
        if registry_key is None:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message="metadata key not registered",
                    key=key,
                )
            )
            continue

        if scope is not None and registry_key.scope != scope:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=f"metadata key not allowed for '{scope}' scope",
                    key=key,
                )
            )

        type_error = validate_value_type(key, value, registry_key)
        if type_error:
            issues.append(
                issue(
                    level=LEVEL_ERROR,
                    message=type_error,
                    key=key,
                )
            )

    metadata_str = cast("Mapping[str, object]", values)

    if profile:
        issues.extend(_validate_required_keys(metadata_str, registry, profile, strict, scope))

    issues.extend(
        validate_policy_semantics(
            metadata_str,
            scope=scope,
            strict=strict,
            policy_engine=policy_engine,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_required_keys(
    metadata: Mapping[str, object],
    registry: MetadataRegistry,
    profile: str,
    strict: bool,
    scope: str | None,
) -> list:
    issues = []
    selected = registry.get_profile(profile)
    if selected is None:
        issues.append(
            issue(
                level=LEVEL_ERROR,
                message=f"validation profile '{profile}' is not registered",
            )
        )
        return issues

    for key in selected.required:
        reg_key = registry.get_key(key)
        if reg_key is None:
            continue
        if scope is not None and reg_key.scope != scope:
            continue
        if key not in metadata:
            level = LEVEL_ERROR if strict else LEVEL_WARNING
            issues.append(
                issue(
                    level=level,
                    message=f"missing required metadata key '{key}'",
                    key=key,
                )
            )
    return issues
