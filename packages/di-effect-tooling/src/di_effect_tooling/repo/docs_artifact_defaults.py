"""Shared defaults for documentation artifact paths.

Responsibility: Provide canonical artifact paths for docs automation workflows.
Usage: Import constants instead of hard-coded ``var/artifacts/docs`` strings.
Boundary: Pure constants; no filesystem, process, or network access.
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOCS_ARTIFACTS_ROOT',
    'DOCS_AUTO_OPTIMIZE_DIR',
    'DOCS_AUTO_OPTIMIZE_REPORT_JSON',
    'DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON',
    'DOCS_DIAGRAM_DESIGN_CANDIDATES_DIR',
    'DOCS_DIAGRAM_DESIGN_DIR',
    'DOCS_DIAGRAM_DESIGN_REPORT_JSON',
    'DOCS_DIAGRAM_DESIGN_REPLACEMENT_MANIFEST_JSON',
    'DOCS_DIAGRAM_DESIGN_SHOWCASE_MARKDOWN',
    'DOCS_DIAGRAM_DESIGN_WORKFLOW_SECONDS_HISTORY_JSON',
    'DOCS_GUIDELINES_FULL_MARKDOWN',
    'DOCS_HTML_DIR',
    'DOCS_LINKCHECK_DIR',
    'DOCS_MERMAID_DIR',
    'DOCS_MERMAID_LAYOUT_COMPARE_DIR',
    'DOCS_MERMAID_LIKEC4_BEST_DIR',
    'DOCS_METRICS_JSON',
    'DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_JSON',
    'DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON',
]

# ============================================================================
# Types and Constants
# ============================================================================

# Docs root
DOCS_ARTIFACTS_ROOT = 'var/artifacts/docs'
DOCS_HTML_DIR = DOCS_ARTIFACTS_ROOT + '/html'
DOCS_LINKCHECK_DIR = DOCS_ARTIFACTS_ROOT + '/linkcheck'
DOCS_METRICS_JSON = DOCS_ARTIFACTS_ROOT + '/metrics.json'
DOCS_GUIDELINES_FULL_MARKDOWN = DOCS_ARTIFACTS_ROOT + '/guidelines_full.md'

# Docs optimization
DOCS_AUTO_OPTIMIZE_DIR = DOCS_ARTIFACTS_ROOT + '/auto-optimize'
DOCS_AUTO_OPTIMIZE_REPORT_JSON = DOCS_AUTO_OPTIMIZE_DIR + '/report.json'

# Mermaid / diagram design
DOCS_MERMAID_DIR = DOCS_ARTIFACTS_ROOT + '/mermaid'
DOCS_MERMAID_LAYOUT_COMPARE_DIR = DOCS_MERMAID_DIR + '/layout-compare'
DOCS_MERMAID_LIKEC4_BEST_DIR = DOCS_MERMAID_DIR + '/likec4_best'

DOCS_DIAGRAM_DESIGN_DIR = DOCS_ARTIFACTS_ROOT + '/diagram-design'
DOCS_DIAGRAM_DESIGN_CANDIDATES_DIR = DOCS_DIAGRAM_DESIGN_DIR + '/candidates'
DOCS_DIAGRAM_DESIGN_REPORT_JSON = DOCS_DIAGRAM_DESIGN_DIR + '/report.json'
DOCS_DIAGRAM_DESIGN_SHOWCASE_MARKDOWN = DOCS_DIAGRAM_DESIGN_DIR + '/SHOWCASE.md'
DOCS_DIAGRAM_DESIGN_REPLACEMENT_MANIFEST_JSON = (
    DOCS_DIAGRAM_DESIGN_DIR + '/replacement_manifest.json'
)
DOCS_DIAGRAM_DESIGN_AGENTIC_PIPELINE_REPORT_JSON = (
    DOCS_DIAGRAM_DESIGN_DIR + '/agentic_pipeline_report.json'
)
DOCS_DIAGRAM_DESIGN_WORKFLOW_SECONDS_HISTORY_JSON = (
    DOCS_DIAGRAM_DESIGN_DIR + '/workflow_seconds_history.json'
)

# Planning queue
DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_JSON = (
    DOCS_ARTIFACTS_ROOT + '/planning_archive_candidate_queue_dry_run.json'
)
DOCS_PLANNING_ARCHIVE_CANDIDATE_QUEUE_DRY_RUN_POLICY_JSON = (
    DOCS_ARTIFACTS_ROOT + '/planning_archive_candidate_queue_dry_run.policy.json'
)
