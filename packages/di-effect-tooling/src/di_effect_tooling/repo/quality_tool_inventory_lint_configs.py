"""Collect lint-config inventory for quality tooling reports.

Responsibility: Discover tracked lint configuration files for quality inventory reporting.
Usage: Call collect_lint_config_inventory from quality inventory assembly code.
Boundary: Filesystem reads only within the repository checkout; no process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_lint_config_inventory',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LINT_CONFIG_ROOT = Path('.config/lint')


def collect_lint_config_inventory(root: Path) -> Dict[str, object]:
    """Collect lint configuration files under `.config/lint`.

    Args:
        root (Path): Repository root used to resolve the lint-config directory.

    Returns:
        Dict[str, object]: Inventory payload with file count and relative file paths.
    """
    lint_root = root / _LINT_CONFIG_ROOT
    files: List[str] = []
    if lint_root.exists():
        for path in sorted(lint_root.rglob('*'), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            files.append(path.relative_to(root).as_posix())
    return {'file_count': len(files), 'files': files}
