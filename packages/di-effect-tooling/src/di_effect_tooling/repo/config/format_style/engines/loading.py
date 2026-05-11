"""Loading and scalar helpers for config format-style checks.

Responsibility: load tracked formatter config payloads and normalize scalar access.
Usage: import payload and scalar helpers from format-style submodules.
Boundary: read tracked config files only; no mutation or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import cast

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def load_toml_payload(path: Path, issues: list, *, label: str) -> Optional[object]:
    """Load TOML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except Exception:  # noqa: BLE001
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None


def load_yaml_payload(path: Path, issues: list, *, label: str) -> Optional[object]:
    """Load YAML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        import yaml

        payload = cast(object, yaml.safe_load(read_text(path, encoding='utf-8')))
    except Exception:  # noqa: BLE001
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None
    if payload is None:
        return {}
    if isinstance(payload, dict):
        return payload
    issues.append(f'Invalid {label}: {path.as_posix()}')
    return None


def table(payload: object, key: str) -> Dict[str, object]:
    """Return a nested table payload when present."""
    nested = mapping_or_empty(payload).get(key)
    if isinstance(nested, dict):
        return mapping_or_empty(nested)
    return {}


def int_value(payload: object, key: str) -> Optional[int]:
    """Return integer value when present and valid."""
    value = mapping_or_empty(payload).get(key)
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return None


def str_value(payload: object, key: str) -> Optional[str]:
    """Return string value when present and valid."""
    value = mapping_or_empty(payload).get(key)
    if isinstance(value, str):
        return value
    return None


def bool_value(payload: object, key: str) -> Optional[bool]:
    """Return boolean value when present and valid."""
    value = mapping_or_empty(payload).get(key)
    if isinstance(value, bool):
        return value
    return None


def indent_size(value: object) -> Optional[int]:
    """Return indent width from a space-only indent string."""
    if not isinstance(value, str):
        return None
    if value and all(ch == ' ' for ch in value):
        return len(value)
    return None
