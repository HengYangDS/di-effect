"""Quality inventory lint-config collector.

Responsibility: Enumerate tracked lint configuration files under the repo SSOT tree.
Usage: Call collect_lint_config_inventory from inventory/report generators.
Boundary: Filesystem reads only; no config mutation or process execution.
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
# Public API
# ============================================================================


def collect_lint_config_inventory(root: Path) -> Dict[str, object]:
    """Collect lint configuration files under .config/lint.

    Args:
        root (Path): Repository root.

    Returns:
        Dict[str, object]: File count and ordered repo-relative file paths.
    """
    lint_root = root / Path('.config/lint')
    files: List[str] = []
    if lint_root.exists():
        for path in sorted(lint_root.rglob('*'), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            files.append(path.relative_to(root).as_posix())
    return {'file_count': len(files), 'files': files}
