"""Metadata registry and validation helpers for pipeline DSL."""

from di_effect_data.metadata_policy import DEFAULT_POLICY_ENGINE
from di_effect_data.metadata_registry import ALLOW_ALL_METADATA_REGISTRY
from di_effect_data.metadata_registry import DEFAULT_METADATA_REGISTRY
from di_effect_data.metadata_registry import LEVEL_ERROR
from di_effect_data.metadata_registry import LEVEL_WARNING
from di_effect_data.metadata_registry import MetadataRegistry
from di_effect_data.metadata_registry import RegistryKey
from di_effect_data.metadata_registry import RegistryProfile
from di_effect_data.metadata_registry import is_valid_metadata_key
from di_effect_data.metadata_registry import load_policy_registry
from di_effect_data.metadata_registry import merge_metadata
from di_effect_data.metadata_validation import validate_metadata

__all__ = [
    'LEVEL_ERROR',
    'LEVEL_WARNING',
    'RegistryKey',
    'RegistryProfile',
    'MetadataRegistry',
    'DEFAULT_METADATA_REGISTRY',
    'DEFAULT_POLICY_ENGINE',
    'ALLOW_ALL_METADATA_REGISTRY',
    'is_valid_metadata_key',
    'merge_metadata',
    'load_policy_registry',
    'validate_metadata',
]
