"""Registry completeness governance helpers.

Responsibility: detect registry entries missing required schema fields.
Usage: import from registry completeness checks and tests.
Boundary: registry payload inspection only; no CLI/report emission.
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
REQUIRED_FIELDS = ('knowledge_class', 'authority', 'render', 'portal')

# ============================================================================
# Public API
# ============================================================================


def check_registry_completeness(
    registry_path: Path = DEFAULT_REGISTRY,
) -> List[str]:
    """Return registry completeness violations."""
    docs = iter_registry_documents(load_toml_mapping(registry_path))

    violations: List[str] = []
    for index, entry in enumerate(docs):
        if not isinstance(entry, dict):
            continue
        path = entry.get('path', f'<entry-{index}>')
        missing = [field for field in REQUIRED_FIELDS if field not in entry]
        if missing:
            violations.append(f'{path}: missing fields {missing}')
    return violations


def visible_registry_completeness_issues(
    violations: Sequence[str],
    limit: int = 20,
) -> List[str]:
    """Return a bounded issue list suitable for terminal output."""
    return list(visible_issue_messages(violations, limit=limit))
