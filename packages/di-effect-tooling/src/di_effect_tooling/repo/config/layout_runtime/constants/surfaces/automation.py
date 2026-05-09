"""Automation config layout constants.

Responsibility: own learning and agent-automation config paths plus allowlist validation pattern.
Usage: import from automation config layout checks and changed-scope orchestration.
Boundary: automation constants only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

# ============================================================================
# Types and Constants
# ============================================================================

TOOLING_AUTOMATION_DIR = Path('.config/tooling/automation')
AGENT_AUTOMATION_DIR = Path('.config/tooling/control_plane/automation')
LEARNING_CONFIG_PATH = TOOLING_AUTOMATION_DIR / 'learning.toml'
RETIRED_LEARNING_SOURCES_PATH = TOOLING_AUTOMATION_DIR / 'learning_sources.txt'
RETIRED_LEARNING_ALLOWLIST_PATH = TOOLING_AUTOMATION_DIR / 'learning_allowlist.txt'
ALLOWLIST_DOMAIN_RE = re.compile(
    r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$'
)
