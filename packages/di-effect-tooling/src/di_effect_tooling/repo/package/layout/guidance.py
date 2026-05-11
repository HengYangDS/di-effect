"""Packages-root guidance contract helpers.

Responsibility: validate the tracked guidance in `packages/README.md`.
Usage: import from package layout scans and focused tests.
Boundary: packages-root guidance only; per-package root scans live in `layout.root`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package.release_history import PACKAGES_ROOT_GUIDANCE_PATH
from di_effect_tooling.repo.package.release_history import packages_root_guidance_requirements
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def collect_packages_root_guidance_issues(root: Optional[Path] = None) -> List[str]:
    """Return issues for the tracked packages-root guidance surface."""
    base = root or repo_root()
    readme_path = base / PACKAGES_ROOT_GUIDANCE_PATH
    if not readme_path.is_file():
        return [f'{PACKAGES_ROOT_GUIDANCE_PATH}: missing packages root guidance README']

    try:
        text = read_text(readme_path, encoding='utf-8')
    except UnicodeDecodeError:
        return [f'{PACKAGES_ROOT_GUIDANCE_PATH}: packages root guidance README must be UTF-8 text']

    normalized = ' '.join(text.split())
    issues: List[str] = []
    for label, token in packages_root_guidance_requirements():
        if token in normalized:
            continue
        issues.append(f'{PACKAGES_ROOT_GUIDANCE_PATH}: packages root guidance must include {label}')
    return issues
