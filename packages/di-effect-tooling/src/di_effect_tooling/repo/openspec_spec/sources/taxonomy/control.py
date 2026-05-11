"""OpenSpec taxonomy overview runtime.

Responsibility: collect drift issues and sync the published taxonomy overview block.
Usage: import from package-owned CLI surfaces that validate or update the overview.
Boundary: README read/write and rendered-block comparison only; CLI binding stays elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_README_PATH,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    extract_generated_taxonomy_overview,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    render_live_taxonomy_overview,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    replace_generated_taxonomy_overview,
)
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path

# ============================================================================
# Public API
# ============================================================================


def collect_taxonomy_overview_issues(root: Path) -> List[str]:
    """Return published-taxonomy drift issues for the repository root."""
    readme_path = root / OPENSPEC_TAXONOMY_README_PATH
    if not readme_path.is_file():
        return [
            f'Missing OpenSpec taxonomy overview target: {OPENSPEC_TAXONOMY_README_PATH.as_posix()}'
        ]

    try:
        current_text = read_text(readme_path, encoding='utf-8')
        expected = render_live_taxonomy_overview(
            root,
            require_profile_alignment=True,
        ).strip()
    except (OSError, ValueError) as exc:
        return [str(exc)]

    actual = extract_generated_taxonomy_overview(current_text)
    if actual is None:
        return [
            f'{OPENSPEC_TAXONOMY_README_PATH.as_posix()} is missing generated taxonomy overview markers.'
        ]
    if actual.strip() == expected:
        return []
    return [
        f'{OPENSPEC_TAXONOMY_README_PATH.as_posix()} generated taxonomy overview is out of sync with live capability specs.'
    ]


def sync_taxonomy_overview(root: Path) -> bool:
    """Sync the published taxonomy overview and return whether any file content changed."""
    readme_path = root / OPENSPEC_TAXONOMY_README_PATH
    if not readme_path.is_file():
        message = (
            f'Missing OpenSpec taxonomy overview target: {OPENSPEC_TAXONOMY_README_PATH.as_posix()}'
        )
        raise ValueError(message)

    current_text = read_text(readme_path, encoding='utf-8')
    updated_text = replace_generated_taxonomy_overview(
        current_text,
        render_live_taxonomy_overview(
            root,
            require_profile_alignment=True,
        ),
    )
    if updated_text == current_text:
        return False
    write_text_path(readme_path, updated_text, encoding='utf-8')
    return True
