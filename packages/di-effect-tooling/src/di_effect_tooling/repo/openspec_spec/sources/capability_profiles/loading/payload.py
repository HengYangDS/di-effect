"""OpenSpec capability-profile TOML payload loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict

from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Public API
# ============================================================================


def load_profile_payload(path: Path) -> Dict[str, object]:
    """Load one capability profile TOML payload."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except TypeError as exc:
        msg = f'{path.as_posix()}: capability profile must decode to a TOML table'
        raise TypeError(msg) from exc
    except Exception as exc:
        message = f'{path.as_posix()}: invalid capability profile TOML: {exc}'
        raise ValueError(message) from exc


def load_family_catalog_payload(path: Path) -> Dict[str, object]:
    """Load one capability family catalog TOML payload."""
    try:
        return load_toml_mapping(path, encoding='utf-8')
    except TypeError as exc:
        msg = f'{path.as_posix()}: capability family catalog must decode to a TOML table'
        raise TypeError(msg) from exc
    except Exception as exc:
        message = f'{path.as_posix()}: invalid capability family catalog TOML: {exc}'
        raise ValueError(message) from exc
