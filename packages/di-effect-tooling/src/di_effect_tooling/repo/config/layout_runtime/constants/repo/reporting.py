"""Config-layout report constants.

Responsibility: own display title, scope labels, and operator hint bullets for config-layout checks.
Usage: import from config-layout scope/reporting helpers and command entrypoints.
Boundary: presentation constants only.
"""

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Config layout'
CONFIG_LAYOUT_SCOPE_MANIFEST = 'manifest-scoped'
CONFIG_LAYOUT_SCOPE_REPO = 'repo-wide'
CONFIG_LAYOUT_HINT_BULLETS = (
    'keep runtime templates in .config/env and tooling envs under .config/tooling',
    'keep lint configs under .config/lint/{python,markdown,prose} with approved filenames',
    'keep learning automation in .config/tooling/automation and avoid .txt agent automation config',
    'map tools and integration compose variables, endpoint ports, and local-env pointers to the tracked .config/env templates',
    'use shared defaults modules for governed env, artifact, and tool-stack paths instead of hard-coded literals',
)
