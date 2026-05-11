"""Registry sidecar governance helpers.

Responsibility: detect machine-document registry entries missing required sidecar metadata files.
Usage: import from sidecar checks and focused governance tests.
Boundary: registry and sidecar payload inspection only; no CLI/report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Sequence

from di_effect_core.diagnostics.checks import visible_issue_messages
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.docs.docos.control_plane import iter_registry_documents

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
REQUIRED_FIELDS = ('owner', 'description', 'doc_type')

# ============================================================================
# Public API
# ============================================================================


def check_registry_sidecars(
    *,
    root: Path = Path(),
    registry_path: Path = DEFAULT_REGISTRY,
) -> List[str]:
    """Return sidecar governance violations for machine registry entries."""
    reg_file = root / registry_path
    docs = iter_registry_documents(load_toml_mapping(reg_file))
    violations: List[str] = []
    for entry in docs:
        if not isinstance(entry, dict):
            continue
        entry_type = str(entry.get('type', ''))
        if not entry_type.startswith('machine'):
            continue
        entry_path = str(entry.get('path', ''))
        full = root / entry_path
        if not full.is_file():
            continue
        sidecar = full.with_suffix(full.suffix + '.meta.toml')
        if not sidecar.is_file():
            violations.append(f'{entry_path}: missing sidecar {sidecar.name}')
            continue
        try:
            sidecar_data = load_toml_mapping(sidecar)
        except (OSError, TypeError, ValueError) as exc:
            violations.append(f'{entry_path}: sidecar parse error: {exc}')
            continue
        for field in REQUIRED_FIELDS:
            value = sidecar_data.get(field, '')
            if not value or not str(value).strip():
                violations.append(f'{entry_path}: sidecar missing required field "{field}"')
    return violations


def visible_registry_sidecar_issues(
    violations: Sequence[str],
    limit: int = 20,
) -> List[str]:
    """Return a bounded issue list suitable for terminal output."""
    return list(visible_issue_messages(violations, limit=limit))
