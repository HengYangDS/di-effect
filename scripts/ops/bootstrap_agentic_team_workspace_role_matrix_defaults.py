"""Default role-matrix payload for bootstrap_agentic_team_workspace."""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_HUMAN_LOGIN',
    'DEFAULT_ROLE_MATRIX',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_HUMAN_LOGIN = 'human'

DEFAULT_ROLE_MATRIX = {
    '_meta': {
        'design_principles': [
            'MECE',
            'SSOT',
            'DRY',
        ],
        'seat_plan': {
            'free_seats_total': 10,
            'human_seat_count': 1,
            'coordinator_seat_count': 1,
            'worker_seat_capacity': 8,
            'core_worker_seats': 6,
            'optional_expansion_seats': 2,
            'human_login': DEFAULT_HUMAN_LOGIN,
        },
        'notes': [
            'Human interacts through IDE Agent surfaces; Human is not the default YouTrack front door.',
            'Coordinator is the only orchestration seat; there is no separate PM control loop.',
            'Stable closure seats are reused across Tech, Data, Research, ML, and Trade scenarios.',
        ],
    },
    'defaults': {
        'done_requires_common': [
            'owner',
            'scope_statement',
            'evidence_link',
            'review_status',
        ],
        'mcp_server_sets': {
            'coordination': [
                'youtrack',
                'di-effect-runbook',
                'memory',
            ],
            'engineering_core': [
                'di-effect-ssot',
                'filesystem',
                'local-skills',
                'memory-local',
            ],
            'quality_release': [
                'di-effect-agents',
                'di-effect-runbook',
                'memory-local',
            ],
            'knowledge': [
                'docs-mcp-server',
                'context7',
                'memory',
            ],
            'data_stack': [
                'duckdb',
                'mysql',
                'mssql-reader',
            ],
        },
        'skill_sets': {
            'planning': [
                'di-effect-control-plane-coordination',
                'di-effect-runbook',
            ],
            'delivery': [
                'di-effect-feature-delivery',
                'di-effect-quality-gate-triage',
            ],
            'governance': [
                'di-effect-ssot-doc-governance',
                'di-effect-skill-evolution-ops',
            ],
            'docs': [
                'notion-knowledge-capture',
                'notion-spec-to-implementation',
            ],
            'security': [
                'security-best-practices',
            ],
        },
    },
    'roles': {
        'coordinator': {
            'seat_type': 'agent',
            'login': 'agent-coordinator',
            'persona': 'Single orchestration owner',
            'primary_scope': 'Intent intake, sequencing, dispatch, escalation, and closeout',
            'scope_in': [
                'Translate Human intent into OpenSpec-first executable work',
                'Project executable work into YouTrack role-scoped tasks',
                'Own dispatch, escalation, and final closeout',
            ],
            'scope_out': [
                'No direct feature implementation ownership',
                'No direct verification or release closure ownership',
            ],
            'handoff_to': [
                'design',
                'build',
                'verify',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-runbook',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-control-plane-coordination',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'runtime_fact_summary',
                'closeout_verdict',
            ],
        },
        'design': {
            'seat_type': 'agent',
            'login': 'agent-design',
            'persona': 'System and strategy design owner',
            'primary_scope': 'Boundary design, architecture decisions, and integration constraints',
            'scope_in': [
                'Design module boundaries and integration contracts',
                'Maintain ADRs and technical decision records',
                'Own migration and compatibility strategy',
            ],
            'scope_out': [
                'No backlog prioritization authority',
                'No final QA release sign-off',
            ],
            'handoff_to': [
                'build',
                'verify',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'context7',
                'local-skills',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'di-effect-ssot-doc-governance',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'decision_record',
                'boundary_check',
            ],
        },
        'build': {
            'seat_type': 'agent',
            'login': 'agent-build',
            'persona': 'Implementation owner',
            'primary_scope': 'Code, config, data pipeline, and execution implementation',
            'scope_in': [
                'Implement approved design changes',
                'Attach test evidence and failure analysis',
                'Resolve defects assigned by verify/guard',
            ],
            'scope_out': [
                'No architecture authority beyond approved design',
                'No production release approval',
            ],
            'handoff_to': [
                'verify',
                'knowledge',
                'run',
            ],
            'required_mcp_servers': [
                'youtrack',
                'filesystem',
                'di-effect-ssot',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'commit_or_patch_ref',
                'validation_result',
            ],
        },
        'verify': {
            'seat_type': 'agent',
            'login': 'agent-verify',
            'persona': 'Verification owner',
            'primary_scope': 'Acceptance validation, regression, and quality verdicts',
            'scope_in': [
                'Validate acceptance criteria against artifacts',
                'Own regression matrix and reopen policy',
                'Approve or block release readiness',
            ],
            'scope_out': [
                'No feature prioritization authority',
                'No long-term architecture design ownership',
            ],
            'handoff_to': [
                'coordinator',
                'run',
                'knowledge',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-agents',
                'di-effect-runbook',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'verification_notes',
                'release_readiness',
            ],
        },
        'run': {
            'seat_type': 'agent',
            'login': 'agent-run',
            'persona': 'Runtime evidence owner',
            'primary_scope': 'Runtime execution, operational evidence, and environment health',
            'scope_in': [
                'Maintain local and CI runtime health',
                'Own deploy/recover runbooks and SLO checks',
                'Track incident actions and postmortems',
            ],
            'scope_out': [
                'No product scope prioritization',
                'No feature correctness sign-off',
            ],
            'handoff_to': [
                'verify',
                'guard',
                'coordinator',
            ],
            'required_mcp_servers': [
                'youtrack',
                'docker',
                'di-effect-runbook',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-quality-gate-triage',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'runbook_update',
                'runtime_health_report',
            ],
        },
        'guard': {
            'seat_type': 'agent',
            'login': 'agent-guard',
            'persona': 'Risk, security, and compliance gatekeeper',
            'primary_scope': 'Risk controls, compliance checks, and policy acceptance',
            'scope_in': [
                'Own threat modeling and security risk triage',
                'Review dependency and supply-chain exposure',
                'Validate least-privilege and secret hygiene',
            ],
            'scope_out': [
                'No feature scope decisions',
                'No non-security test closure authority',
            ],
            'handoff_to': [
                'dev',
                'run',
                'coordinator',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'memory-local',
                'github',
            ],
            'preferred_skills': [
                'security-best-practices',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'risk_register_update',
                'mitigation_status',
            ],
        },
        'knowledge': {
            'seat_type': 'agent',
            'login': 'agent-knowledge',
            'persona': 'Documentation and knowledge curator',
            'primary_scope': 'Knowledge capture, canonical doc sync, onboarding clarity',
            'scope_in': [
                'Capture decisions and process updates to docs',
                'Maintain SSOT links and cross-reference integrity',
                'Own release notes and change summaries',
            ],
            'scope_out': [
                'No implementation ownership',
                'No security risk approval authority',
            ],
            'handoff_to': [
                'coordinator',
                'build',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'docs-mcp-server',
                'memory',
            ],
            'preferred_skills': [
                'di-effect-ssot-doc-governance',
                'notion-knowledge-capture',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'doc_diff_link',
                'ssot_reference_check',
            ],
        },
        'data_overlay': {
            'seat_type': 'agent',
            'login': 'agent-data-overlay',
            'persona': 'Data domain overlay specialist',
            'primary_scope': 'Data-domain constraints, schemas, and data quality contracts',
            'scope_in': [
                'Design and evolve data models and contracts',
                'Own ETL/ELT pipeline integrity and lineage checks',
                'Track data quality SLAs and incident causes',
            ],
            'scope_out': [
                'No ML model selection authority',
                'No product scope prioritization',
            ],
            'handoff_to': [
                'spec',
                'build',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'duckdb',
                'mysql',
                'mssql-reader',
                'di-effect-ssot',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'schema_change_record',
                'data_quality_report',
            ],
        },
        'spec': {
            'seat_type': 'agent',
            'login': 'agent-spec',
            'persona': 'Specification and acceptance analyst',
            'primary_scope': 'Acceptance metrics, scope semantics, and decision support',
            'scope_in': [
                'Define measurable KPIs and acceptance metrics',
                'Analyze experiment outcomes and usage signals',
                'Produce decision briefs for coordinator and design',
            ],
            'scope_out': [
                'No raw pipeline implementation ownership',
                'No ML model training ownership',
            ],
            'handoff_to': [
                'coordinator',
                'design',
                'build',
            ],
            'required_mcp_servers': [
                'youtrack',
                'duckdb',
                'docs-mcp-server',
                'memory',
            ],
            'preferred_skills': [
                'notion-spec-to-implementation',
                'notion-knowledge-capture',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'kpi_definition',
                'analysis_brief',
            ],
        },
        'ml_overlay': {
            'seat_type': 'agent',
            'login': 'agent-ml-overlay',
            'persona': 'ML domain overlay specialist',
            'primary_scope': 'Model-domain constraints, evaluation, and serving strategy',
            'scope_in': [
                'Own model selection, training, and evaluation protocol',
                'Define model quality and drift monitoring thresholds',
                'Coordinate deployment constraints with RUN and GUARD',
            ],
            'scope_out': [
                'No product prioritization authority',
                'No source data contract ownership',
            ],
            'handoff_to': [
                'run',
                'guard',
                'verify',
            ],
            'required_mcp_servers': [
                'youtrack',
                'di-effect-ssot',
                'context7',
                'memory-local',
            ],
            'preferred_skills': [
                'di-effect-feature-delivery',
                'security-best-practices',
            ],
            'done_requires': [
                'owner',
                'scope_statement',
                'evidence_link',
                'review_status',
                'evaluation_report',
                'model_risk_note',
            ],
        },
    },
}
