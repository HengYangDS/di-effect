"""Tests for metadata registry catalog and defaults."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.database.sql.keys as sql_keys
import di_effect_data.metadata.keys.database as database_keys
import di_effect_data.metadata.keys.resource as resource_keys
from di_effect_data.metadata.registry.catalog import MetadataRegistry
from di_effect_data.metadata.registry.defaults import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata.registry.defaults import load_policy_registry
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_RESOURCE_TYPE_VALUE_CONSTANTS = frozenset({"RESOURCE_TYPE_DDB", "RESOURCE_TYPE_SQL"})

# ============================================================================
# Tests
# ============================================================================


def test_default_registry_contains_profiles_and_keys() -> None:
    registry = DEFAULT_METADATA_REGISTRY
    assert registry.get_key("audit.sink") is not None
    assert registry.get_key("bi.model") is not None
    assert registry.get_key("bi.metrics") is not None
    assert registry.get_key("bi.workspace") is not None
    governance = registry.get_profile("governance")
    assert governance is not None
    assert "audit.sink" in governance.required
    assert "ownership.team" in governance.required


def test_load_policy_registry_from_path() -> None:
    registry_path = (
        repository_root()
        / "packages"
        / "di-effect-data"
        / "src"
        / "di_effect_data"
        / "pkgdata"
        / "policy"
        / "registry.toml"
    )
    registry = load_policy_registry(str(registry_path))
    assert registry.version
    assert registry.get_key("audit.sink") is not None


def test_metadata_keys_align_with_registry() -> None:
    registry = DEFAULT_METADATA_REGISTRY
    missing: list[str] = []
    for module in (database_keys, resource_keys, sql_keys):
        for name, key in vars(module).items():
            if not name.isupper() or not isinstance(key, str):
                continue
            if module is resource_keys and name in _RESOURCE_TYPE_VALUE_CONSTANTS:
                continue
            if registry.get_key(key) is None:
                missing.append(f"{name}={key}")
    assert missing == []


def test_registry_validate_method() -> None:
    issues = DEFAULT_METADATA_REGISTRY.validate(
        {"audit.sink": "openlineage"},
        strict=True,
        scope="pipeline",
        profile="base",
    )
    assert issues == []


def test_registry_from_mapping_rejects_invalid_shape() -> None:
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping("bad")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping({"version": 1, "profiles": {}, "keys": []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({"version": "1.0", "profiles": [], "keys": []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping(
            {"version": "1.0", "profiles": {"bad": {"required": "x"}}, "keys": []}
        )
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({"version": "1.0", "profiles": {}, "keys": {}})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({"version": "1.0", "profiles": {}, "keys": ["bad"]})
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping({"version": "1.0", "profiles": {1: {}}, "keys": []})
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping({"version": "1.0", "profiles": {"bad": "x"}, "keys": []})
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(
            {"version": "1.0", "profiles": {"bad": {"required": [1]}}, "keys": []}
        )


def test_registry_from_mapping_rejects_invalid_keys() -> None:
    base = {
        "version": "1.0",
        "profiles": {"base": {"required": []}},
        "keys": [
            {
                "key": "valid.key",
                "scope": "pipeline",
                "type": "str",
                "purpose": "x",
                "example": "y",
            }
        ],
    }

    invalid_key = dict(base)
    invalid_key["keys"] = [
        {
            "key": "bad",
            "scope": "pipeline",
            "type": "str",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_key)

    duplicate_key = dict(base)
    duplicate_key["keys"] = list(base["keys"]) + list(base["keys"])
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(duplicate_key)

    invalid_scope = dict(base)
    invalid_scope["keys"] = [
        {
            "key": "valid.key",
            "scope": "bad",
            "type": "str",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_scope)

    invalid_type = dict(base)
    invalid_type["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "bad",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(invalid_type)

    bad_enum = dict(base)
    bad_enum["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "enum",
            "purpose": "x",
            "example": "y",
            "enum": [],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(bad_enum)

    enum_values = dict(base)
    enum_values["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "enum",
            "purpose": "x",
            "example": "y",
            "enum": [1],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(enum_values)

    enum_on_non_enum = dict(base)
    enum_on_non_enum["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "str",
            "purpose": "x",
            "example": "y",
            "enum": ["x"],
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(enum_on_non_enum)

    profile_missing_key = dict(base)
    profile_missing_key["profiles"] = {"governance": {"required": ["missing.key"]}}
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(profile_missing_key)

    missing_key = dict(base)
    missing_key["keys"] = [
        {
            "scope": "pipeline",
            "type": "str",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_key)

    missing_purpose = dict(base)
    missing_purpose["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "str",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_purpose)

    missing_scope = dict(base)
    missing_scope["keys"] = [
        {
            "key": "valid.key",
            "type": "str",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_scope)

    missing_type = dict(base)
    missing_type["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "purpose": "x",
            "example": "y",
        }
    ]
    with pytest.raises(ValueError):
        MetadataRegistry.from_mapping(missing_type)

    enum_not_list = dict(base)
    enum_not_list["keys"] = [
        {
            "key": "valid.key",
            "scope": "pipeline",
            "type": "enum",
            "purpose": "x",
            "example": "y",
            "enum": "bad",
        }
    ]
    with pytest.raises(TypeError):
        MetadataRegistry.from_mapping(enum_not_list)


def test_registry_declares_one_strictness_default() -> None:
    strict_registry = MetadataRegistry.from_mapping({"version": "1.0", "strict": True, "keys": []})

    assert DEFAULT_METADATA_REGISTRY.strict is False
    assert strict_registry.resolve_strict(None) is True
    assert strict_registry.resolve_strict(False) is False
    with pytest.raises(TypeError, match="strict must be a boolean"):
        MetadataRegistry.from_mapping({"version": "1.0", "strict": "yes", "keys": []})


@pytest.mark.parametrize(
    ("mapping", "owner"),
    [
        ({"version": "1.0", "keys": [], "mirror": True}, "policy registry has"),
        (
            {"version": "1.0", "profiles": {"base": {"required": [], "note": "x"}}, "keys": []},
            "policy registry profile 'base' has",
        ),
        (
            {
                "version": "1.0",
                "keys": [
                    {
                        "key": "valid.key",
                        "scope": "pipeline",
                        "type": "str",
                        "purpose": "x",
                        "lint": True,
                    }
                ],
            },
            "policy registry key 'valid.key' has",
        ),
    ],
)
def test_registry_refuses_an_unknown_field(mapping: dict[str, object], owner: str) -> None:
    with pytest.raises(ValueError, match="unknown fields") as refused:
        MetadataRegistry.from_mapping(mapping)

    assert str(refused.value).startswith(owner)
