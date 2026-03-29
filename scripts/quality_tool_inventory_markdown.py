"""Markdown rendering helpers for quality tooling inventory artifacts."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS


def _safe_string(value: object) -> str:
    """Return normalized string representation."""
    if not isinstance(value, str):
        return ''
    return value.strip()


def _string_list(value: object) -> List[str]:
    """Return list of non-empty strings."""
    if not isinstance(value, list):
        return []
    items: List[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        token = item.strip()
        if token:
            items.append(token)
    return items


def _table_cell(value: str) -> str:
    """Escape markdown table cell."""
    return value.replace('|', '\\|')


def _render_quality_tool_inventory_markdown(payload: Dict[str, object]) -> str:
    """Render quality tooling inventory payload to Markdown."""
    summary = payload.get('summary', {})
    policy = payload.get('policy', {})
    pre_commit = payload.get('pre_commit', {})
    justfile = payload.get('justfile', {})
    lint_configs = payload.get('lint_configs', {})
    tool_stacks = payload.get('tool_stacks', {})
    coverage = payload.get('script_coverage', {})

    lines = [
        '# Quality Tooling Inventory',
        '',
        '- **Last Updated**: {0}'.format(str(payload.get('generated_at_utc', 'unknown'))[:10]),
        '- Generated at (UTC): {0}'.format(payload.get('generated_at_utc', 'unknown')),
        '- Policy steps: {0}'.format(summary.get('policy_step_count', 0)),
        '- Policy tools: {0}'.format(summary.get('policy_tool_count', 0)),
        '- Pre-commit hooks: {0}'.format(summary.get('pre_commit_hook_count', 0)),
        '- Pre-commit tools: {0}'.format(summary.get('pre_commit_tool_count', 0)),
        '- just recipes (quality): {0}'.format(summary.get('just_recipe_count', 0)),
        '- just commands (quality): {0}'.format(summary.get('just_command_count', 0)),
        '- lint config files: {0}'.format(summary.get('lint_config_file_count', 0)),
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
        '',
        '---',
        '',
        '## Policy Mode Summary',
        '',
        '| Mode | Listed Steps | Will Run Steps |',
        '| --- | ---: | ---: |',
    ]
    for item in policy.get('mode_summaries', []):
        if not isinstance(item, dict):
            continue
        lines.append(
            '| {0} | {1} | {2} |'.format(
                item.get('mode', ''),
                item.get('step_count', 0),
                item.get('will_run_count', 0),
            )
        )

    lines.extend(
        [
            '',
            '---',
            '',
            '## Policy Steps',
            '',
            '| Label | Tool | Will Run Modes | Requires | Command |',
            '| --- | --- | --- | --- | --- |',
        ]
    )
    for step in policy.get('steps', []):
        if not isinstance(step, dict):
            continue
        lines.append(
            '| {0} | `{1}` | `{2}` | `{3}` | `{4}` |'.format(
                _table_cell(_safe_string(step.get('label'))),
                _table_cell(_safe_string(step.get('tool'))),
                _table_cell(','.join(_string_list(step.get('modes_will_run')))),
                _table_cell(','.join(_string_list(step.get('requires')))),
                _table_cell(' '.join(_string_list(step.get('command')))),
            )
        )

    lines.extend(
        [
            '',
            '---',
            '',
            '## Tool Stack Posture',
            '',
            '| Tier | Count |',
            '| --- | ---: |',
        ]
    )
    for tier in ('primary', 'extended', 'exploratory'):
        count = 0
        tier_counts = tool_stacks.get('tier_counts', {})
        if isinstance(tier_counts, dict):
            count = int(tier_counts.get(tier, 0))
        lines.append('| `{0}` | {1} |'.format(tier, count))

    lines.extend(
        [
            '',
            '| Proof Lane | Count |',
            '| --- | ---: |',
        ]
    )
    for proof_lane in ('default', 'scheduled', 'manual'):
        count = 0
        proof_lane_counts = tool_stacks.get('proof_lane_counts', {})
        if isinstance(proof_lane_counts, dict):
            count = int(proof_lane_counts.get(proof_lane, 0))
        lines.append('| `{0}` | {1} |'.format(proof_lane, count))

    lines.extend(
        [
            '',
            '| Launcher | Count |',
            '| --- | ---: |',
        ]
    )
    launcher_counts = tool_stacks.get('launcher_counts', {})
    if not isinstance(launcher_counts, dict):
        launcher_counts = {}
    for launcher in TOOL_STACK_LAUNCHER_KINDS:
        lines.append('| `{0}` | {1} |'.format(launcher, int(launcher_counts.get(launcher, 0))))

    lines.extend(
        [
            '',
            '| Stack | Tier | Proof Lane | Default Enabled | Area | Launcher | Variants | Profiles | Compose Files | Readme |',
            '| --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |',
        ]
    )
    for stack in tool_stacks.get('stacks', []):
        if not isinstance(stack, dict):
            continue
        compose = ','.join(_string_list(stack.get('compose')))
        variants = ','.join(_string_list(stack.get('variant_names')))
        lines.append(
            '| `{0}` | `{1}` | `{2}` | {3} | `{4}` | `{5}` | `{6}` | {7} | `{8}` | `{9}` |'.format(
                _table_cell(_safe_string(stack.get('name'))),
                _table_cell(_safe_string(stack.get('tier'))),
                _table_cell(_safe_string(stack.get('proof_lane'))),
                'yes' if bool(stack.get('default_enabled')) else 'no',
                _table_cell(_safe_string(stack.get('area'))),
                _table_cell(_safe_string(stack.get('launcher'))),
                _table_cell(variants),
                int(stack.get('launcher_profile_count', 0)),
                _table_cell(compose),
                _table_cell(_safe_string(stack.get('readme'))),
            )
        )

    delegated_profile_rows = []
    for stack in tool_stacks.get('stacks', []):
        if not isinstance(stack, dict):
            continue
        for profile in stack.get('launcher_profiles', []):
            if not isinstance(profile, dict):
                continue
            delegated_profile_rows.append((stack, profile))
    if delegated_profile_rows:
        lines.extend(
            [
                '',
                '### Delegated Launcher Profiles',
                '',
                '| Stack | Variant | Target | Mode | Actions | Aliases | Default Args | Example Actions | Forward Action |',
                '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
            ]
        )
        for stack, profile in delegated_profile_rows:
            mode = 'passthrough' if bool(profile.get('passthrough_actions')) else 'declared'
            actions = ','.join(_string_list(profile.get('actions')))
            aliases = ','.join(_string_list(profile.get('action_aliases')))
            default_args = ' '.join(_string_list(profile.get('default_args')))
            examples = ','.join(_string_list(profile.get('example_actions')))
            lines.append(
                '| `{0}` | `{1}` | `{2}` | `{3}` | `{4}` | `{5}` | `{6}` | `{7}` | {8} |'.format(
                    _table_cell(_safe_string(stack.get('name'))),
                    _table_cell(_safe_string(profile.get('variant'))),
                    _table_cell(_safe_string(profile.get('target'))),
                    mode,
                    _table_cell(actions),
                    _table_cell(aliases),
                    _table_cell(default_args),
                    _table_cell(examples),
                    'yes' if bool(profile.get('forward_action')) else 'no',
                )
            )

    lines.extend(
        [
            '',
            '---',
            '',
            '## Pre-commit Hooks',
            '',
            '| Repo | Hook | Tool | Stages | Entry |',
            '| --- | --- | --- | --- | --- |',
        ]
    )
    for hook in pre_commit.get('hooks', []):
        if not isinstance(hook, dict):
            continue
        lines.append(
            '| {0} | `{1}` | `{2}` | `{3}` | `{4}` |'.format(
                _table_cell(_safe_string(hook.get('repo'))),
                _table_cell(_safe_string(hook.get('id'))),
                _table_cell(_safe_string(hook.get('tool'))),
                _table_cell(','.join(_string_list(hook.get('stages')))),
                _table_cell(_safe_string(hook.get('entry'))),
            )
        )

    lines.extend(
        [
            '',
            '---',
            '',
            '## just Quality Recipes',
            '',
            '| Recipe | Command | Tool |',
            '| --- | --- | --- |',
        ]
    )
    for recipe in justfile.get('recipes', []):
        if not isinstance(recipe, dict):
            continue
        name = _safe_string(recipe.get('name'))
        commands = recipe.get('commands')
        if not isinstance(commands, list) or not commands:
            lines.append('| `{0}` |  |  |'.format(_table_cell(name)))
            continue
        for command in commands:
            if not isinstance(command, dict):
                continue
            lines.append(
                '| `{0}` | `{1}` | `{2}` |'.format(
                    _table_cell(name),
                    _table_cell(_safe_string(command.get('command'))),
                    _table_cell(_safe_string(command.get('tool'))),
                )
            )

    lines.extend(
        [
            '',
            '---',
            '',
            '## Lint Config Files',
            '',
        ]
    )
    for rel in lint_configs.get('files', []):
        if not isinstance(rel, str):
            continue
        lines.append('- `{0}`'.format(rel))

    lines.extend(
        [
            '',
            '---',
            '',
            '## Uncovered Scripts',
            '',
            '### checks/',
        ]
    )
    for rel in coverage.get('uncovered_check_scripts', []):
        if not isinstance(rel, str):
            continue
        lines.append('- `{0}`'.format(rel))

    lines.extend(
        [
            '',
            '### run/',
        ]
    )
    for rel in coverage.get('uncovered_run_scripts', []):
        if not isinstance(rel, str):
            continue
        lines.append('- `{0}`'.format(rel))

    return '\n'.join(lines).strip() + '\n'
