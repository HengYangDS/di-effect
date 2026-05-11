"""Internal GitLab task-provider constants.

Responsibility: Hold private GitLab label and paging constants shared by adapter internals.
Usage: Import only from sibling GitLab provider modules.
Boundary: Internal constants only; no public API.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Types and Constants
# ============================================================================

_GITLAB_PAGE_SIZE = 100
_GITLAB_MAX_PAGES = 10
_GITLAB_MANAGED_LABEL = 'di-effect-work-item'
_GITLAB_PROVIDER_LABEL = 'provider::gitlab'
_GITLAB_STATUS_PREFIX = 'status::'
_GITLAB_SCOPE_PREFIX = 'scope::'
_GITLAB_RESPONSIBLE_AGENT_PREFIX = 'responsible-agent::'
_GITLAB_RETIRED_RESPONSIBILITY_PREFIX = 'owner::'
_GITLAB_RISK_PREFIX = 'risk::'
_GITLAB_TYPE_PREFIX = 'type::'
_GITLAB_PRIORITY_PREFIX = 'priority::'
_GITLAB_TASK_ID_PREFIX = 'task-id::'
_GITLAB_MARKER_RE = re.compile(r'di-effect-work-item:([A-Za-z0-9._:-]{1,128})')
