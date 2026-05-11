"""Tool shell surface policy.

Responsibility: classify remaining tool shell files and block shell-owned runtime behavior.
Usage: imported by the CLI policy check and focused regression tests.
Boundary: filesystem inspection only; no shell execution or compose orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Tool shell surfaces'
CHECK_HINT = 'move runtime behavior into package-owned di-effect commands; tools shell surfaces are not canonical'
_ALLOWED_TOOL_SHELLS: Dict[str, str] = {}
_FORBIDDEN_BEHAVIOR_TOKENS: Tuple[str, ...] = (
    'pip install',
    'python - <<',
    'airflow ',
    'prefect ',
    'superset ',
    'dbt ',
    'mysql ',
    'mysqladmin ',
)

# ============================================================================
# Public API
# ============================================================================


def collect_tool_shell_surface_issues(root: Path) -> List[str]:
    """Return issues for shell files that own runtime behavior under ``tools``."""
    issues: List[str] = []
    for path in _iter_tool_shell_surfaces(root):
        rel = path.relative_to(root).as_posix()
        role = _ALLOWED_TOOL_SHELLS.get(rel)
        if role is None:
            issues.append(f'{rel}: unclassified tool shell surface')
            continue
        text = read_text(path)
        if role == 'temporary-di-effect-delegating-alias' and 'di-effect ' not in text:
            issues.append(f'{rel}: delegating alias must route through di-effect')
        for token in _FORBIDDEN_BEHAVIOR_TOKENS:
            if token in text:
                issues.append(f'{rel}: forbidden shell-owned runtime behavior token {token!r}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_tool_shell_surfaces(root: Path) -> List[Path]:
    tools_root = root / 'tools'
    if not tools_root.is_dir():
        return []
    paths = [path for path in tools_root.rglob('*.sh') if path.is_file()]
    return sorted(path for path in paths if '__pycache__' not in path.parts)
