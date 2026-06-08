"""Canonical summary metric registry for quality-tool inventory."""

# ============================================================================
# Types and Constants
# ============================================================================

_ROW_WITH_KIND_FIELDS = 4
_SUMMARY_METRIC_ROWS: dict[str, tuple[tuple[str, ...], ...]] = {
    'policy': (
        ('Policy steps', 'policy_step_count', 'step_count'),
        ('Policy tools', 'policy_tool_count', 'tool_count'),
    ),
    'pre_commit': (
        ('Pre-commit hooks', 'pre_commit_hook_count', 'hook_count'),
        ('Pre-commit tools', 'pre_commit_tool_count', 'tool_count'),
    ),
    'justfile': (
        ('just recipes (quality)', 'just_recipe_count', 'recipe_count'),
        ('just commands (quality)', 'just_command_count', 'command_count'),
    ),
    'lint_configs': (
        ('lint config files', 'lint_config_file_count', 'file_count'),
        ('Ruff select entries', 'ruff_select_count', 'ruff.select_count'),
        ('Ruff extend-select entries', 'ruff_extend_select_count', 'ruff.extend_select_count'),
        (
            'Ruff strict extend-select entries',
            'ruff_strict_extend_select_count',
            'ruff.strict_extend_select_count',
        ),
        ('Ruff ignored selectors', 'ruff_ignore_count', 'ruff.ignore_count'),
        ('Ruff blocking selectors', 'ruff_blocking_selector_count', 'ruff.blocking_selector_count'),
        ('Ruff preview enabled', 'ruff_preview_enabled_count', 'ruff.preview_enabled'),
        (
            'Ruff explicit preview enabled',
            'ruff_explicit_preview_enabled_count',
            'ruff.explicit_preview_rules_enabled',
        ),
        (
            'Ruff per-file ignore entries',
            'ruff_per_file_ignore_count',
            'ruff.per_file_ignore_count',
        ),
        (
            'Ruff per-file ignored selectors',
            'ruff_per_file_ignore_rule_total',
            'ruff.per_file_ignore_rule_total',
        ),
    ),
    'external_quality_tools': (
        ('external quality tools', 'external_quality_tool_count', 'tool_count'),
        (
            'targeted external quality tools',
            'targeted_external_quality_tool_count',
            'targeted_tool_count',
        ),
        ('external quality targets', 'external_quality_tool_target_count', 'target_count'),
        (
            'runtime-probed external quality tools',
            'runtime_probe_external_quality_tool_count',
            'runtime_probe_count',
        ),
    ),
    'tool_stacks': (
        ('tool stacks', 'tool_stack_count', 'stack_count'),
        ('primary tool stacks', 'primary_tool_stack_count', 'tier_counts.primary'),
        ('exploratory tool stacks', 'exploratory_tool_stack_count', 'tier_counts.exploratory'),
        (
            'default-enabled tool stacks',
            'default_enabled_tool_stack_count',
            'default_enabled_count',
        ),
        ('launchable tool stacks', 'launchable_tool_stack_count', 'launchable_count'),
        ('launcher coverage', 'launcher_coverage_pct', 'launcher_coverage_pct', 'pct'),
        ('compose-launcher stacks', 'compose_launcher_tool_stack_count', 'compose_launcher_count'),
        (
            'delegated-launcher stacks',
            'delegated_launcher_tool_stack_count',
            'delegated_launcher_count',
        ),
        ('multi-variant tool stacks', 'multi_variant_tool_stack_count', 'multi_variant_count'),
        (
            'profiled-launcher stacks',
            'profiled_launcher_tool_stack_count',
            'profiled_launcher_count',
        ),
        ('curated-action stacks', 'curated_action_tool_stack_count', 'curated_action_count'),
        ('readme-only tool stacks', 'readme_only_tool_stack_count', 'launcher_counts.readme-only'),
        (
            'default-proof tool stacks',
            'default_proof_tool_stack_count',
            'proof_lane_counts.default',
        ),
    ),
    'surface_coverage': (
        (
            'direct-referenced surfaces',
            'direct_referenced_surface_count',
            'direct_referenced_surface_count',
        ),
        ('transitively covered surfaces', 'covered_surface_count', 'covered_surface_count'),
        (
            'uncovered check surfaces',
            'uncovered_check_surface_count',
            'uncovered_check_surfaces',
            'len',
        ),
        ('uncovered run surfaces', 'uncovered_run_surface_count', 'uncovered_run_surfaces', 'len'),
    ),
    'principle_summary': (
        ('principles tracked', 'principle_count', 'principle_count'),
        ('principle-declared backends', 'principle_backend_count', 'declared_backend_count'),
        ('active principle backends', 'active_principle_backend_count', 'active_backend_count'),
        (
            'adapter-only principle backends',
            'adapted_principle_backend_count',
            'adapted_backend_count',
        ),
        (
            'excepted principle backends',
            'excepted_principle_backend_count',
            'excepted_backend_count',
        ),
        ('missing principle backends', 'missing_principle_backend_count', 'missing_backend_count'),
        (
            'principle backend coverage',
            'principle_backend_coverage_pct',
            'backend_coverage_pct',
            'pct',
        ),
        (
            'fully covered principles',
            'fully_covered_principle_count',
            'fully_covered_principle_count',
        ),
        ('excepted principles', 'excepted_principle_count', 'excepted_principle_count'),
        (
            'partially covered principles',
            'partially_covered_principle_count',
            'partially_covered_principle_count',
        ),
        ('uncovered principles', 'uncovered_principle_count', 'uncovered_principle_count'),
    ),
}
QUALITY_TOOL_INVENTORY_SUMMARY_METRICS: tuple[tuple[str, str, str, str, str], ...] = tuple(
    (
        row[0],
        row[1],
        source,
        row[2],
        row[3] if len(row) == _ROW_WITH_KIND_FIELDS else 'int',
    )
    for source, rows in _SUMMARY_METRIC_ROWS.items()
    for row in rows
)
