"""Shared defaults for repository artifact paths.

Responsibility: Provide canonical artifact path constants and grouped artifact namespaces.
Usage: Import constants from this module instead of hard-coded ``var/artifacts`` strings.
Boundary: Pure constants and naming helpers; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _NamedReportArtifacts:
    prefix: str
    report_json: str
    report_markdown: str | None = None
    live_report_json: str | None = None
    mcp_report_json: str | None = None

    def named_report_json(self, name: str) -> str:
        """Return a named JSON report path under the canonical prefix."""
        report_key = str(name or '').strip().lstrip('.')
        if not report_key:
            return self.report_json
        if report_key == 'live' and self.live_report_json is not None:
            return self.live_report_json
        if report_key == 'mcp' and self.mcp_report_json is not None:
            return self.mcp_report_json
        return self.prefix + f'.{report_key}.json'


@frozen
class _OpenSpecArtifactDefaults:
    root: str
    control_plane_audit: _NamedReportArtifacts
    full_chain_drill: _NamedReportArtifacts
    mcp_smoke: _NamedReportArtifacts
    profile_repair_plan: _NamedReportArtifacts
    routing_signals: _NamedReportArtifacts
    runtime_contract: _NamedReportArtifacts
    toolchain_probe: _NamedReportArtifacts


@frozen
class _DocsArtifactDefaults:
    root: str
    html_dir: str
    linkcheck_dir: str
    metrics_json: str
    guidelines_full_markdown: str
    auto_optimize_dir: str
    auto_optimize_report_json: str
    mermaid_dir: str
    mermaid_layout_compare_dir: str
    mermaid_likec4_best_dir: str
    diagram_design_dir: str
    diagram_design_candidates_dir: str
    diagram_design_report_json: str
    diagram_design_showcase_markdown: str
    diagram_design_replacement_manifest_json: str
    diagram_design_agentic_pipeline_report_json: str
    diagram_design_workflow_seconds_history_json: str
    planning_archive_candidate_queue_dry_run_json: str
    planning_archive_candidate_queue_dry_run_policy_json: str


# ============================================================================
# Module State
# ============================================================================

E2E_ARTIFACTS_ROOT = 'var/artifacts/e2e'
E2E_AIRFLOW_ARTIFACTS_DIR = E2E_ARTIFACTS_ROOT + '/airflow'
GOLDEN_PATH_ARTIFACTS_ROOT = 'var/artifacts/golden_path'
PACKAGE_ARTIFACTS_ROOT = 'var/artifacts/packages'
PACKAGE_BUILD_MANIFEST_JSON = PACKAGE_ARTIFACTS_ROOT + '/build_manifest.json'
LEARNING_ARTIFACTS_ROOT = 'var/artifacts/learning'
LEARNING_SNAPSHOTS_DIR = LEARNING_ARTIFACTS_ROOT + '/snapshots'
LEARNING_INGEST_REPORT_JSON = LEARNING_ARTIFACTS_ROOT + '/ingest_report.json'
LEARNING_INGEST_EVENTS_JSONL = LEARNING_ARTIFACTS_ROOT + '/ingest_events.jsonl'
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
COMPLETIONS_ARTIFACTS_ROOT = 'var/artifacts/completions'
CANONICAL_COMPLETION_SHELLS = ('bash',)
DIAGRAMS_ARTIFACTS_ROOT = 'var/artifacts/diagrams'
DIAGRAMS_GRIMP_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/grimp'
DIAGRAMS_GRIMP_IMPORT_GRAPH_JSON = DIAGRAMS_GRIMP_DIR + '/import-graph.json'
DIAGRAMS_LIKEC4_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/likec4'
DIAGRAMS_PYDEPS_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/pydeps'
DIAGRAMS_PYDEPS_DOT = DIAGRAMS_PYDEPS_DIR + '/pydeps.dot'
DIAGRAMS_PYAN_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/pyan'
DIAGRAMS_PYAN_CALL_GRAPH_DOT = DIAGRAMS_PYAN_DIR + '/call-graph.dot'
DIAGRAMS_PYREVERSE_DIR = DIAGRAMS_ARTIFACTS_ROOT + '/pyreverse'
EXPERIMENTS_ARTIFACTS_ROOT = 'var/artifacts/experiments'
_DOCS_ROOT = 'var/artifacts/docs'
_DOCS_AUTO_OPTIMIZE_DIR = _DOCS_ROOT + '/auto-optimize'
_DOCS_MERMAID_DIR = _DOCS_ROOT + '/mermaid'
_DOCS_DIAGRAM_DESIGN_DIR = _DOCS_ROOT + '/diagram-design'
DOCS_ARTIFACTS = _DocsArtifactDefaults(
    root=_DOCS_ROOT,
    html_dir=_DOCS_ROOT + '/html',
    linkcheck_dir=_DOCS_ROOT + '/linkcheck',
    metrics_json=_DOCS_ROOT + '/metrics.json',
    guidelines_full_markdown=_DOCS_ROOT + '/guidelines_full.md',
    auto_optimize_dir=_DOCS_AUTO_OPTIMIZE_DIR,
    auto_optimize_report_json=_DOCS_AUTO_OPTIMIZE_DIR + '/report.json',
    mermaid_dir=_DOCS_MERMAID_DIR,
    mermaid_layout_compare_dir=_DOCS_MERMAID_DIR + '/layout-compare',
    mermaid_likec4_best_dir=_DOCS_MERMAID_DIR + '/likec4_best',
    diagram_design_dir=_DOCS_DIAGRAM_DESIGN_DIR,
    diagram_design_candidates_dir=_DOCS_DIAGRAM_DESIGN_DIR + '/candidates',
    diagram_design_report_json=_DOCS_DIAGRAM_DESIGN_DIR + '/report.json',
    diagram_design_showcase_markdown=_DOCS_DIAGRAM_DESIGN_DIR + '/SHOWCASE.md',
    diagram_design_replacement_manifest_json=(
        _DOCS_DIAGRAM_DESIGN_DIR + '/replacement_manifest.json'
    ),
    diagram_design_agentic_pipeline_report_json=(
        _DOCS_DIAGRAM_DESIGN_DIR + '/agentic_pipeline_report.json'
    ),
    diagram_design_workflow_seconds_history_json=(
        _DOCS_DIAGRAM_DESIGN_DIR + '/workflow_seconds_history.json'
    ),
    planning_archive_candidate_queue_dry_run_json=(
        _DOCS_ROOT + '/planning_archive_candidate_queue_dry_run.json'
    ),
    planning_archive_candidate_queue_dry_run_policy_json=(
        _DOCS_ROOT + '/planning_archive_candidate_queue_dry_run.policy.json'
    ),
)
_OPENSPEC_ROOT = 'var/artifacts/openspec'
_OPENSPEC_CONTROL_PLANE_AUDIT_PREFIX = _OPENSPEC_ROOT + '/control_plane_audit'
_OPENSPEC_FULL_CHAIN_PREFIX = _OPENSPEC_ROOT + '/full_chain_drill'
_OPENSPEC_MCP_SMOKE_PREFIX = _OPENSPEC_ROOT + '/mcp_smoke'
_OPENSPEC_PROFILE_REPAIR_PLAN_PREFIX = _OPENSPEC_ROOT + '/profile_repair_plan'
_OPENSPEC_ROUTING_SIGNALS_PREFIX = _OPENSPEC_ROOT + '/routing_signals'
_OPENSPEC_RUNTIME_CONTRACT_PREFIX = _OPENSPEC_ROOT + '/runtime_contract'
_OPENSPEC_TOOLCHAIN_PROBE_PREFIX = _OPENSPEC_ROOT + '/spec_toolchain_probe'
OPENSPEC_ARTIFACTS = _OpenSpecArtifactDefaults(
    root=_OPENSPEC_ROOT,
    control_plane_audit=_NamedReportArtifacts(
        prefix=_OPENSPEC_CONTROL_PLANE_AUDIT_PREFIX,
        report_json=_OPENSPEC_CONTROL_PLANE_AUDIT_PREFIX + '.json',
        report_markdown=_OPENSPEC_CONTROL_PLANE_AUDIT_PREFIX + '.md',
    ),
    full_chain_drill=_NamedReportArtifacts(
        prefix=_OPENSPEC_FULL_CHAIN_PREFIX,
        report_json=_OPENSPEC_FULL_CHAIN_PREFIX + '.json',
        report_markdown=_OPENSPEC_FULL_CHAIN_PREFIX + '.md',
    ),
    mcp_smoke=_NamedReportArtifacts(
        prefix=_OPENSPEC_MCP_SMOKE_PREFIX,
        report_json=_OPENSPEC_MCP_SMOKE_PREFIX + '.json',
    ),
    profile_repair_plan=_NamedReportArtifacts(
        prefix=_OPENSPEC_PROFILE_REPAIR_PLAN_PREFIX,
        report_json=_OPENSPEC_PROFILE_REPAIR_PLAN_PREFIX + '.json',
        report_markdown=_OPENSPEC_PROFILE_REPAIR_PLAN_PREFIX + '.md',
    ),
    routing_signals=_NamedReportArtifacts(
        prefix=_OPENSPEC_ROUTING_SIGNALS_PREFIX,
        report_json=_OPENSPEC_ROUTING_SIGNALS_PREFIX + '.json',
        report_markdown=_OPENSPEC_ROUTING_SIGNALS_PREFIX + '.md',
    ),
    runtime_contract=_NamedReportArtifacts(
        prefix=_OPENSPEC_RUNTIME_CONTRACT_PREFIX,
        report_json=_OPENSPEC_RUNTIME_CONTRACT_PREFIX + '.json',
    ),
    toolchain_probe=_NamedReportArtifacts(
        prefix=_OPENSPEC_TOOLCHAIN_PROBE_PREFIX,
        report_json=_OPENSPEC_TOOLCHAIN_PROBE_PREFIX + '.json',
        live_report_json=_OPENSPEC_TOOLCHAIN_PROBE_PREFIX + '.live.json',
        mcp_report_json=_OPENSPEC_TOOLCHAIN_PROBE_PREFIX + '.mcp.json',
    ),
)
