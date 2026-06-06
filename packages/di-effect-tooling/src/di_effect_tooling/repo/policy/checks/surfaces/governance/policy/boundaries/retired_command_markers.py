"""Retired command marker patterns for residue-boundary."""

# ============================================================================
# Imports
# ============================================================================

import re
from re import Pattern

# ============================================================================
# Types and Constants
# ============================================================================

RETIRED_PYTHON_MODULE_COMMAND_RE: Pattern[str] = re.compile(
    r'\bpython\s+-m\s+(?:'
    r'di_effect_cli\.doctor\s+control-plane\b|'
    r'di_effect_cli\.doctor(?=\s*(?:[\'"`)]|$))|'
    r'di_effect_tooling\.repo\.autonomy\.runtime\.single_agent|'
    r'di_effect_tooling\.repo\.temporal_runtime(?:\.(?:admin|governance_cycle|schedules|worker))?|'
    r'di_effect_tooling\.python\.cli\.mypy(?:\.__init__)?|'
    r'di_effect_tooling\.docs\.quality\.markdown\.lint_runtime|'
    r'di_effect_tooling\.mcp|'
    r'di_effect_tooling\.repo\.commands\.checks\.(?:'
    r'cli\.(?:config|inventory|framework|json_rendering)|'
    r'compat\.imports|'
    r'config\.format\.(?:selection|template_schema)|'
    r'config\.automation\.quality_tooling_inventory|'
    r'governance\.language\.naming|'
    r'governance\.policy\.surfaces\.(?:'
    r'governance_fact_access|command_kernel_boundaries|'
    r'execution_surface_private_access|text_boundary_usage|command_literals'
    r')|'
    r'paths\.resolution|'
    r'runtime\.execution_boundary'
    r')|'
    r'di_effect_tooling\.repo\.commands\.run\.(?:'
    r'analysis\.(?:architecture_graphs|grimp|pyan|pyreverse)|'
    r'python\.style\.ruff|'
    r'docs\.mermaid\.(?:render|layout_compare)|'
    r'quality\.audits\.(?:strict|advisory)|'
    r'quality\.scoped_pre_commit|'
    r'runtime\.(?:integration\.(?:stack|suite)|wsgi_service)|'
    r'work_tracking\.runtime\.provider|'
    r'workspace\.ide\.apply'
    r')'
    r')\b'
)
RETIRED_ENV_BOOTSTRAP_COMMAND_RE: Pattern[str] = re.compile(
    r'\b(?:'
    r'python\s+-m\s+repo_path_bootstrap\s+env\b|'
    r'python\s+-m\s+di_effect_tooling\.repo\.commands\.env\.'
    r'(?:manage_host_env|install_requirements)\b|'
    r'python\s+-m\s+di_effect_tooling\.repo\.host_env'
    r'(?:\.control|\s+(?:doctor|apply|python\s+--ensure))\b|'
    r'python\s+-m\s+di_effect_tooling\.repo\.requirements'
    r'(?:\.control|\s+--group\s+(?:dev|optional-pydantic|optional-pydantic-governance))\b|'
    r'di_effect_tooling\.repo\.host_env\s+(?:apply|python\s+--ensure)\b|'
    r'python\s+-m\s+di_effect_cli\.doctor\s+env\s+(?:install|python\s+--ensure)\b'
    r')'
)
