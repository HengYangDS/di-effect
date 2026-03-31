"""Quality inventory Markdown renderer.

Responsibility: Render inventory payloads into canonical Markdown report sections.
Usage: Call render_quality_tool_inventory_markdown from report generation code.
Boundary: Pure text rendering only; no filesystem or process mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.quality_tool_inventory_common import safe_string
from di_effect_tooling.repo.quality_tool_inventory_common import string_list
from di_effect_tooling.repo.quality_tool_inventory_common import table_cell
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'render_quality_tool_inventory_markdown',
]

# ============================================================================
# Public API
# ============================================================================


def render_quality_tool_inventory_markdown(payload: Dict[str, object]) -> str:
    """Render quality-tool inventory payload to Markdown.

    Args:
        payload (Dict[str, object]): Inventory payload assembled by the generator.

    Returns:
        str: Canonical Markdown report text.
    """
    summary = _object_dict(payload.get('summary'))
    policy = _object_dict(payload.get('policy'))
    sections = [
        _summary_lines(summary),
        _policy_mode_lines(policy),
        _policy_step_lines(policy),
        _external_quality_lines(_object_dict(payload.get('external_quality_tools'))),
        _principle_backend_lines(_object_dict(payload.get('principle_tool_backends'))),
        _tool_stack_lines(_object_dict(payload.get('tool_stacks'))),
        _pre_commit_lines(_object_dict(payload.get('pre_commit'))),
        _justfile_lines(_object_dict(payload.get('justfile'))),
        _lint_config_lines(_object_dict(payload.get('lint_configs'))),
        _uncovered_script_lines(_object_dict(payload.get('script_coverage'))),
    ]
    lines: List[str] = []
    for index, section in enumerate(sections):
        if index:
            lines.extend(_divider_lines())
        lines.extend(section)
    return '\n'.join(lines).strip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _object_dict(value: object) -> Dict[str, object]:
    if isinstance(value, dict):
        return value
    return {}


def _coerce_int(value: object) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _object_list(value: object) -> List[object]:
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def _divider_lines() -> List[str]:
    return ['', '---', '']


def _summary_lines(summary: Dict[str, object]) -> List[str]:
    return [
        '# Quality Tooling Inventory',
        '',
        '- Policy steps: {0}'.format(summary.get('policy_step_count', 0)),
        '- Policy tools: {0}'.format(summary.get('policy_tool_count', 0)),
        '- Pre-commit hooks: {0}'.format(summary.get('pre_commit_hook_count', 0)),
        '- Pre-commit tools: {0}'.format(summary.get('pre_commit_tool_count', 0)),
        '- just recipes (quality): {0}'.format(summary.get('just_recipe_count', 0)),
        '- just commands (quality): {0}'.format(summary.get('just_command_count', 0)),
        '- lint config files: {0}'.format(summary.get('lint_config_file_count', 0)),
        '- external quality tools: {0}'.format(summary.get('external_quality_tool_count', 0)),
        '- targeted external quality tools: {0}'.format(
            summary.get('targeted_external_quality_tool_count', 0)
        ),
        '- external quality targets: {0}'.format(
            summary.get('external_quality_tool_target_count', 0)
        ),
        '- runtime-probed external quality tools: {0}'.format(
            summary.get('runtime_probe_external_quality_tool_count', 0)
        ),
        '- tool stacks: {0}'.format(summary.get('tool_stack_count', 0)),
        '- primary tool stacks: {0}'.format(summary.get('primary_tool_stack_count', 0)),
        '- exploratory tool stacks: {0}'.format(summary.get('exploratory_tool_stack_count', 0)),
        '- default-enabled tool stacks: {0}'.format(
            summary.get('default_enabled_tool_stack_count', 0)
        ),
        '- launchable tool stacks: {0}'.format(summary.get('launchable_tool_stack_count', 0)),
        '- launcher coverage: {0}%'.format(summary.get('launcher_coverage_pct', 0.0)),
        '- compose-launcher stacks: {0}'.format(
            summary.get('compose_launcher_tool_stack_count', 0)
        ),
        '- delegated-launcher stacks: {0}'.format(
            summary.get('delegated_launcher_tool_stack_count', 0)
        ),
        '- multi-variant tool stacks: {0}'.format(summary.get('multi_variant_tool_stack_count', 0)),
        '- profiled-launcher stacks: {0}'.format(
            summary.get('profiled_launcher_tool_stack_count', 0)
        ),
        '- curated-action stacks: {0}'.format(summary.get('curated_action_tool_stack_count', 0)),
        '- readme-only tool stacks: {0}'.format(summary.get('readme_only_tool_stack_count', 0)),
        '- default-proof tool stacks: {0}'.format(summary.get('default_proof_tool_stack_count', 0)),
        '- direct-referenced scripts: {0}'.format(summary.get('direct_referenced_script_count', 0)),
        '- transitively covered scripts: {0}'.format(summary.get('covered_script_count', 0)),
        '- uncovered check scripts: {0}'.format(summary.get('uncovered_check_script_count', 0)),
        '- uncovered run scripts: {0}'.format(summary.get('uncovered_run_script_count', 0)),
        '- principles tracked: {0}'.format(summary.get('principle_count', 0)),
        '- principle-declared backends: {0}'.format(summary.get('principle_backend_count', 0)),
        '- active principle backends: {0}'.format(summary.get('active_principle_backend_count', 0)),
        '- adapter-only principle backends: {0}'.format(
            summary.get('adapted_principle_backend_count', 0)
        ),
        '- excepted principle backends: {0}'.format(
            summary.get('excepted_principle_backend_count', 0)
        ),
        '- missing principle backends: {0}'.format(
            summary.get('missing_principle_backend_count', 0)
        ),
        '- principle backend coverage: {0}%'.format(
            summary.get('principle_backend_coverage_pct', 0.0)
        ),
        '- fully covered principles: {0}'.format(summary.get('fully_covered_principle_count', 0)),
        '- excepted principles: {0}'.format(summary.get('excepted_principle_count', 0)),
        '- partially covered principles: {0}'.format(
            summary.get('partially_covered_principle_count', 0)
        ),
        '- uncovered principles: {0}'.format(summary.get('uncovered_principle_count', 0)),
    ]


def _policy_mode_lines(policy: Dict[str, object]) -> List[str]:
    lines = [
        '## Policy Mode Summary',
        '',
        '| Mode | Listed Steps | Will Run Steps |',
        '| --- | ---: | ---: |',
    ]
    for item in _object_list(policy.get('mode_summaries')):
        if not isinstance(item, dict):
            continue
        lines.append(
            '| {0} | {1} | {2} |'.format(
                item.get('mode', ''),
                item.get('step_count', 0),
                item.get('will_run_count', 0),
            )
        )
    return lines


def _policy_step_lines(policy: Dict[str, object]) -> List[str]:
    lines = [
        '## Policy Steps',
        '',
        '| Label | Tool | Will Run Modes | Requires | Command |',
        '| --- | --- | --- | --- | --- |',
    ]
    for step in _object_list(policy.get('steps')):
        if not isinstance(step, dict):
            continue
        lines.append(
            '| {0} | `{1}` | `{2}` | `{3}` | `{4}` |'.format(
                table_cell(safe_string(step.get('label'))),
                table_cell(safe_string(step.get('tool'))),
                table_cell(','.join(string_list(step.get('modes_will_run')))),
                table_cell(','.join(string_list(step.get('requires')))),
                table_cell(' '.join(string_list(step.get('command')))),
            )
        )
    return lines


def _external_quality_lines(external_quality: Dict[str, object]) -> List[str]:
    lines = [
        '## External Quality Tools',
        '',
        '| Tool | Category | Target Kind | Selector | Targets | Runtime Probe | Auto Fix | Entrypoints | Sample Targets |',
        '| --- | --- | --- | --- | ---: | --- | --- | --- | --- |',
    ]
    for tool in _object_list(external_quality.get('tools')):
        if not isinstance(tool, dict):
            continue
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` | {4} | {5} | {6} | `{7}` | `{8}` |'.format(
                table_cell(safe_string(tool.get('name'))),
                table_cell(safe_string(tool.get('category'))),
                table_cell(safe_string(tool.get('target_kind'))),
                table_cell(safe_string(tool.get('target_selector'))),
                _coerce_int(tool.get('target_count', 0)),
                'yes' if bool(tool.get('runtime_probe')) else 'no',
                'yes' if bool(tool.get('auto_fix')) else 'no',
                table_cell(','.join(string_list(tool.get('entrypoints')))),
                table_cell(','.join(string_list(tool.get('sample_targets')))),
            )
        )
    return lines


def _principle_backend_lines(principle_tool_backends: Dict[str, object]) -> List[str]:
    summary = _object_dict(principle_tool_backends.get('summary'))
    backends = _object_list(principle_tool_backends.get('backends'))
    principles = _object_list(principle_tool_backends.get('principles'))
    lines = [
        '## Principle Backend Coverage',
        '',
        '| Metric | Value |',
        '| --- | ---: |',
        '| Principles | {0} |'.format(_coerce_int(summary.get('principle_count', 0))),
        '| Declared backends | {0} |'.format(_coerce_int(summary.get('declared_backend_count', 0))),
        '| Active backends | {0} |'.format(_coerce_int(summary.get('active_backend_count', 0))),
        '| Adapter-only backends | {0} |'.format(
            _coerce_int(summary.get('adapted_backend_count', 0))
        ),
        '| Excepted backends | {0} |'.format(_coerce_int(summary.get('excepted_backend_count', 0))),
        '| Missing backends | {0} |'.format(_coerce_int(summary.get('missing_backend_count', 0))),
        '| Coverage | {0}% |'.format(summary.get('backend_coverage_pct', 0.0)),
        '| Fully covered principles | {0} |'.format(
            _coerce_int(summary.get('fully_covered_principle_count', 0))
        ),
        '| Excepted principles | {0} |'.format(
            _coerce_int(summary.get('excepted_principle_count', 0))
        ),
        '| Partially covered principles | {0} |'.format(
            _coerce_int(summary.get('partially_covered_principle_count', 0))
        ),
        '| Uncovered principles | {0} |'.format(
            _coerce_int(summary.get('uncovered_principle_count', 0))
        ),
        '',
        '### Backend Evidence',
        '',
        '| Backend | State | Principles | Observed Tools | Repo Paths | Exceptions |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for backend in backends:
        if not isinstance(backend, dict):
            continue
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` | `{4}` | `{5}` |'.format(
                table_cell(safe_string(backend.get('id'))),
                table_cell(safe_string(backend.get('state'))),
                table_cell(','.join(string_list(backend.get('principle_ids')))),
                table_cell(','.join(string_list(backend.get('observed_tool_tokens')))),
                table_cell(','.join(string_list(backend.get('observed_repo_paths')))),
                table_cell(','.join(string_list(backend.get('exception_ids')))),
            )
        )
    lines.extend(
        [
            '',
            '### Principle Coverage',
            '',
            '| Principle | Status | Coverage | Active | Adapter-only | Excepted | Missing |',
            '| --- | --- | ---: | --- | --- | --- | --- |',
        ]
    )
    for principle in principles:
        if not isinstance(principle, dict):
            continue
        lines.append(
            '| `{0}` | `{1}` | {2}% | `{3}` | `{4}` | `{5}` | `{6}` |'.format(
                table_cell(safe_string(principle.get('id'))),
                table_cell(safe_string(principle.get('status'))),
                principle.get('coverage_pct', 0.0),
                table_cell(','.join(string_list(principle.get('active_backends')))),
                table_cell(','.join(string_list(principle.get('adapted_backends')))),
                table_cell(','.join(string_list(principle.get('excepted_backends')))),
                table_cell(','.join(string_list(principle.get('missing_backends')))),
            )
        )
    return lines


def _count_table_lines(
    title: str,
    keys: Sequence[str],
    counts: Dict[str, object],
) -> List[str]:
    lines = [
        title,
        '',
        '| Value | Count |',
        '| --- | ---: |',
    ]
    for key in keys:
        lines.append('| `{0}` | {1} |'.format(key, _coerce_int(counts.get(key, 0))))
    return lines


def _tool_stack_rows(tool_stacks: Dict[str, object]) -> List[str]:
    lines = [
        '| Stack | Tier | Proof Lane | Default Enabled | Area | Launcher | Variants | Profiles | Compose Files | Readme |',
        '| --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |',
    ]
    for stack in _object_list(tool_stacks.get('stacks')):
        if not isinstance(stack, dict):
            continue
        lines.append(
            '| `{0}` | `{1}` | `{2}` | {3} | `{4}` | `{5}` | `{6}` | {7} | `{8}` | `{9}` |'.format(
                table_cell(safe_string(stack.get('name'))),
                table_cell(safe_string(stack.get('tier'))),
                table_cell(safe_string(stack.get('proof_lane'))),
                'yes' if bool(stack.get('default_enabled')) else 'no',
                table_cell(safe_string(stack.get('area'))),
                table_cell(safe_string(stack.get('launcher'))),
                table_cell(','.join(string_list(stack.get('variant_names')))),
                _coerce_int(stack.get('launcher_profile_count', 0)),
                table_cell(','.join(string_list(stack.get('compose')))),
                table_cell(safe_string(stack.get('readme'))),
            )
        )
    return lines


def _delegated_profile_rows(
    tool_stacks: Dict[str, object],
) -> List[Tuple[Dict[str, object], Dict[str, object]]]:
    rows: List[Tuple[Dict[str, object], Dict[str, object]]] = []
    for stack in _object_list(tool_stacks.get('stacks')):
        if not isinstance(stack, dict):
            continue
        for profile in _object_list(stack.get('launcher_profiles')):
            if isinstance(profile, dict):
                rows.append((stack, profile))
    return rows


def _delegated_profile_lines(tool_stacks: Dict[str, object]) -> List[str]:
    rows = _delegated_profile_rows(tool_stacks)
    if not rows:
        return []
    lines = [
        '### Delegated Launcher Profiles',
        '',
        '| Stack | Variant | Target | Mode | Actions | Aliases | Default Args | Example Actions | Forward Action |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for stack, profile in rows:
        mode = 'passthrough' if bool(profile.get('passthrough_actions')) else 'declared'
        lines.append(
            '| `{0}` | `{1}` | `{2}` | `{3}` | `{4}` | `{5}` | `{6}` | `{7}` | {8} |'.format(
                table_cell(safe_string(stack.get('name'))),
                table_cell(safe_string(profile.get('variant'))),
                table_cell(safe_string(profile.get('target'))),
                mode,
                table_cell(','.join(string_list(profile.get('actions')))),
                table_cell(','.join(string_list(profile.get('action_aliases')))),
                table_cell(' '.join(string_list(profile.get('default_args')))),
                table_cell(','.join(string_list(profile.get('example_actions')))),
                'yes' if bool(profile.get('forward_action')) else 'no',
            )
        )
    return lines


def _tool_stack_lines(tool_stacks: Dict[str, object]) -> List[str]:
    lines = ['## Tool Stack Posture', '']
    tier_counts = _object_dict(tool_stacks.get('tier_counts'))
    proof_lane_counts = _object_dict(tool_stacks.get('proof_lane_counts'))
    launcher_counts = _object_dict(tool_stacks.get('launcher_counts'))
    lines.extend(_count_table_lines('Tier', ('primary', 'extended', 'exploratory'), tier_counts))
    lines.extend([''])
    lines.extend(
        _count_table_lines('Proof Lane', ('default', 'scheduled', 'manual'), proof_lane_counts)
    )
    lines.extend([''])
    lines.extend(_count_table_lines('Launcher', TOOL_STACK_LAUNCHER_KINDS, launcher_counts))
    lines.extend([''])
    lines.extend(_tool_stack_rows(tool_stacks))
    delegated_lines = _delegated_profile_lines(tool_stacks)
    if delegated_lines:
        lines.extend([''])
        lines.extend(delegated_lines)
    return lines


def _pre_commit_lines(pre_commit: Dict[str, object]) -> List[str]:
    lines = [
        '## Pre-commit Hooks',
        '',
        '| Repo | Hook | Tool | Stages | Entry |',
        '| --- | --- | --- | --- | --- |',
    ]
    for hook in _object_list(pre_commit.get('hooks')):
        if not isinstance(hook, dict):
            continue
        lines.append(
            '| {0} | `{1}` | `{2}` | `{3}` | `{4}` |'.format(
                table_cell(safe_string(hook.get('repo'))),
                table_cell(safe_string(hook.get('id'))),
                table_cell(safe_string(hook.get('tool'))),
                table_cell(','.join(string_list(hook.get('stages')))),
                table_cell(safe_string(hook.get('entry'))),
            )
        )
    return lines


def _justfile_lines(justfile: Dict[str, object]) -> List[str]:
    lines = [
        '## just Quality Recipes',
        '',
        '| Recipe | Command | Tool |',
        '| --- | --- | --- |',
    ]
    for recipe in _object_list(justfile.get('recipes')):
        if not isinstance(recipe, dict):
            continue
        name = safe_string(recipe.get('name'))
        commands = recipe.get('commands')
        if not isinstance(commands, list) or not commands:
            lines.append('| `{0}` |  |  |'.format(table_cell(name)))
            continue
        for command in commands:
            if not isinstance(command, dict):
                continue
            lines.append(
                '| `{0}` | `{1}` | `{2}` |'.format(
                    table_cell(name),
                    table_cell(safe_string(command.get('command'))),
                    table_cell(safe_string(command.get('tool'))),
                )
            )
    return lines


def _lint_config_lines(lint_configs: Dict[str, object]) -> List[str]:
    lines = ['## Lint Config Files', '']
    for rel in _object_list(lint_configs.get('files')):
        if isinstance(rel, str):
            lines.append('- `{0}`'.format(rel))
    return lines


def _uncovered_script_lines(coverage: Dict[str, object]) -> List[str]:
    lines = [
        '## Uncovered Scripts',
        '',
        '### checks/',
    ]
    for rel in _object_list(coverage.get('uncovered_check_scripts')):
        if isinstance(rel, str):
            lines.append('- `{0}`'.format(rel))
    lines.extend(['', '### run/'])
    for rel in _object_list(coverage.get('uncovered_run_scripts')):
        if isinstance(rel, str):
            lines.append('- `{0}`'.format(rel))
    return lines
