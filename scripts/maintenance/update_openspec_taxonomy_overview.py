#!/usr/bin/env python
"""Regenerate the published OpenSpec taxonomy overview from live capability specs."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_taxonomy import OPENSPEC_TAXONOMY_README_PATH
from di_effect_tooling.repo.openspec_taxonomy import render_live_taxonomy_overview
from di_effect_tooling.repo.openspec_taxonomy import replace_generated_taxonomy_overview
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    readme_path = root / OPENSPEC_TAXONOMY_README_PATH
    if not readme_path.is_file():
        emit_line(
            'Missing OpenSpec taxonomy overview target: {0}'.format(
                OPENSPEC_TAXONOMY_README_PATH.as_posix()
            )
        )
        return 1

    current_text = read_text(readme_path, encoding='utf-8')
    try:
        updated_text = replace_generated_taxonomy_overview(
            current_text,
            render_live_taxonomy_overview(
                root,
                require_profile_alignment=True,
            ),
        )
    except (OSError, ValueError) as exc:
        emit_line(str(exc))
        return 1

    if updated_text == current_text:
        emit_line('OpenSpec taxonomy overview is already up to date.')
        return 0

    write_text(readme_path, updated_text, encoding='utf-8')
    emit_line(
        'Updated OpenSpec taxonomy overview: {0}'.format(OPENSPEC_TAXONOMY_README_PATH.as_posix())
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
