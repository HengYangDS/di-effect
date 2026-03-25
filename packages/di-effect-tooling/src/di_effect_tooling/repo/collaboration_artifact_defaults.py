"""Shared defaults for collaboration/governance artifact paths.

Responsibility: Provide canonical collaboration artifact path constants.
Usage: Import constants instead of hard-coded collaboration artifact strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AGENTIC_ARTIFACTS_ROOT',
    'AGENTIC_VISUALIZER_DASHBOARD_JSON',
    'AGENTIC_VISUALIZER_DIR',
    'AGENTIC_VISUALIZER_INDEX_HTML',
    'COMPLIANCE_ARTIFACTS_ROOT',
    'COMPLIANCE_COLLABORATION_HARDENING_JSON',
    'COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN',
    'HANDOFFS_ARTIFACTS_ROOT',
    'HANDOFF_RECOVERY_CONTRACT_JSON',
    'MAINTENANCE_ARTIFACTS_ROOT',
    'MAINTENANCE_STYLE_OPPORTUNITIES_JSON',
    'SESSION_HANDOFF_REPORTS_ROOT',
]

# ============================================================================
# Types and Constants
# ============================================================================

HANDOFFS_ARTIFACTS_ROOT = 'var/artifacts/handoffs'
HANDOFF_RECOVERY_CONTRACT_JSON = HANDOFFS_ARTIFACTS_ROOT + '/recovery_contract.json'
SESSION_HANDOFF_REPORTS_ROOT = 'var/reports/agent_session_handoffs'

AGENTIC_ARTIFACTS_ROOT = 'var/artifacts/agentic'
AGENTIC_VISUALIZER_DIR = AGENTIC_ARTIFACTS_ROOT + '/visualizer'
AGENTIC_VISUALIZER_DASHBOARD_JSON = AGENTIC_VISUALIZER_DIR + '/dashboard.json'
AGENTIC_VISUALIZER_INDEX_HTML = AGENTIC_VISUALIZER_DIR + '/index.html'

COMPLIANCE_ARTIFACTS_ROOT = 'var/artifacts/compliance'
COMPLIANCE_COLLABORATION_HARDENING_JSON = (
    COMPLIANCE_ARTIFACTS_ROOT + '/collaboration-hardening.json'
)
COMPLIANCE_COLLABORATION_HARDENING_MARKDOWN = (
    COMPLIANCE_ARTIFACTS_ROOT + '/collaboration-hardening.md'
)

MAINTENANCE_ARTIFACTS_ROOT = 'var/artifacts/maintenance'
MAINTENANCE_STYLE_OPPORTUNITIES_JSON = MAINTENANCE_ARTIFACTS_ROOT + '/style_opportunities.json'
