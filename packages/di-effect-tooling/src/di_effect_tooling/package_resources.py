"""Package-resource text loading helpers.

Responsibility: Resolve packaged text resources and normalize missing-resource diagnostics.
Usage: Import from runtime/config helpers that read tracked package data.
Boundary: Package-resource reads only; no parsing or filesystem writes.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_compat.packaging.resources import files
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_stdlib.io.text import read_text

# ============================================================================
# Public API
# ============================================================================


def render_package_resource_id(package: str, rel_parts: Sequence[str]) -> str:
    """Return a stable ``package:path`` identifier for one packaged resource."""
    return '{}:{}'.format(package, '/'.join(rel_parts))


def read_package_resource_text(
    package: str,
    rel_parts: Sequence[str],
    *,
    required: bool,
    missing_prefix: str,
    missing_target: Optional[str] = None,
    encoding: str = DEFAULT_ENCODING,
) -> Optional[str]:
    """Read one packaged text resource."""
    target = missing_target or '/'.join(rel_parts)
    resource = files(package).joinpath(*rel_parts)
    try:
        return read_text(resource, encoding=encoding)
    except FileNotFoundError as exc:
        if not required:
            return None
        raise FileNotFoundError(f'{missing_prefix}: {target}') from exc
