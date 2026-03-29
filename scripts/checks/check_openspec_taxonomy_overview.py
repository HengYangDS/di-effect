#!/usr/bin/env python
"""Fail when the published OpenSpec taxonomy overview drifts from live specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_README_PATH
from di_effect_tooling.repo.openspec_taxonomy import extract_generated_taxonomy_overview
from di_effect_tooling.repo.openspec_taxonomy import render_live_taxonomy_overview
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
SYNC_HINT = 'python -m scripts.maintenance.update_openspec_taxonomy_overview'

# ============================================================================
# Helpers
# ============================================================================


def _collect_issues(root: Path) -> List[str]:
    """Return overview drift issues."""
    readme_path = root / OPENSPEC_TAXONOMY_README_PATH
    if not readme_path.is_file():
        return [
            'Missing OpenSpec taxonomy overview target: {0}'.format(
                OPENSPEC_TAXONOMY_README_PATH.as_posix()
            )
        ]

    try:
        text = read_text(readme_path, encoding='utf-8-sig', errors='replace')
        expected = render_live_taxonomy_overview(
            root,
            require_profile_alignment=True,
        ).strip()
    except (OSError, ValueError) as exc:
        return [str(exc)]

    actual = extract_generated_taxonomy_overview(text)
    if actual is None:
        return [
            '{0} is missing generated taxonomy overview markers.'.format(
                OPENSPEC_TAXONOMY_README_PATH.as_posix()
            )
        ]
    if actual.strip() == expected:
        return []
    return [
        '{0} generated taxonomy overview is out of sync with live capability specs.'.format(
            OPENSPEC_TAXONOMY_README_PATH.as_posix()
        )
    ]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    issues = _collect_issues(repo_root())
    if issues:
        emit_check_failure_report(
            'OpenSpec taxonomy overview',
            issues=issues,
            hint='run {0}'.format(SYNC_HINT),
        )
        return 1
    emit_check_success('OpenSpec taxonomy overview')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
