"""Inventory-source helpers for quality-tool inventory assembly."""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple
from typing import Union
from typing import cast

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_detail
from di_effect_tooling.repo.ci.catalog import external_quality_tool_catalog
from di_effect_tooling.repo.justfile.parsing import parse_justfile_recipes
from di_effect_tooling.repo.quality_tool_inventory.surface_commands import describe_command
from di_effect_tooling.repo.quality_tool_inventory.surface_paths import collect_repo_surface_paths
from di_effect_tooling.repo.quality_tool_inventory.text import mapping_rows
from di_effect_tooling.repo.quality_tool_inventory.text import safe_string
from di_effect_tooling.repo.quality_tool_inventory.text import sorted_unique_strings
from di_effect_tooling.repo.quality_tool_inventory.text import string_list
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath

# ============================================================================
# Types and Constants
# ============================================================================

_InventoryContext = Tuple[Path, Set[str]]

# ============================================================================
# Public API
# ============================================================================


def collect_policy_inventory(root: Path) -> Dict[str, object]:
    """Collect policy gate inventory across canonical modes."""
    context = _inventory_context(root)
    entries_by_key: Dict[Tuple[str, Tuple[str, ...]], Dict[str, object]] = {}
    mode_summaries = []
    for mode in _POLICY_MODES:
        steps = mapping_rows(_run_policy_list(root, mode).get('steps'))
        mode_summaries.append(
            {
                'mode': mode,
                'step_count': len(steps),
                'will_run_count': sum(bool(step.get('will_run')) for step in steps),
            }
        )
        for step in steps:
            entry = _policy_step_row(step, context=context)
            if entry is None:
                continue
            merged = entries_by_key.setdefault(
                (safe_string(entry.get('label')), tuple(string_list(entry.get('command')))), entry
            )
            _string_set_field(merged, 'modes_listed').add(mode)
            if bool(step.get('will_run')):
                _string_set_field(merged, 'modes_will_run').add(mode)
    return _inventory_payload(
        rows=sorted(
            (
                {
                    **entry,
                    'modes_listed': sorted(_string_set_field(entry, 'modes_listed')),
                    'modes_will_run': sorted(_string_set_field(entry, 'modes_will_run')),
                }
                for entry in entries_by_key.values()
            ),
            key=lambda row: (
                safe_string(row.get('label')),
                ' '.join(string_list(row.get('command'))),
            ),
        ),
        rows_field='steps',
        count_field='step_count',
        modes=list(_POLICY_MODES),
        mode_summaries=mode_summaries,
    )


def collect_pre_commit_inventory(root: Path) -> Dict[str, object]:
    """Collect pre-commit hook inventory."""
    context = _inventory_context(root)
    payload = _load_pre_commit_payload(root)
    hooks = sorted(
        (
            row
            for repo_item in mapping_rows(payload.get('repos'))
            for hook_item in mapping_rows(repo_item.get('hooks'))
            for row in (_pre_commit_hook_row(repo_item, hook_item, context=context),)
            if row is not None
        ),
        key=lambda row: (
            safe_string(row.get('repo')),
            safe_string(row.get('id')),
            safe_string(row.get('entry')),
        ),
    )
    return _inventory_payload(rows=hooks, rows_field='hooks', count_field='hook_count')


def collect_justfile_inventory(root: Path) -> Dict[str, object]:
    """Collect quality-relevant justfile recipes and commands."""
    path = root / _JUSTFILE_PATH
    if not path.exists():
        return _inventory_payload(
            rows=[],
            rows_field='recipes',
            count_field='recipe_count',
            tool_values=[],
            command_count=0,
        )
    context = _inventory_context(root)
    recipes: List[Dict[str, object]] = [
        {
            'name': name,
            'commands': [
                {
                    'command': safe_string(metadata.get('command')),
                    'tool': safe_string(metadata.get('tool')),
                }
                for command in commands
                for metadata in (_command_metadata(command, context=context),)
            ],
        }
        for name, commands in sorted(
            parse_justfile_recipes(read_text(path, encoding='utf-8')).items()
        )
        if _is_quality_recipe(name, commands)
    ]
    return _inventory_payload(
        rows=recipes,
        rows_field='recipes',
        count_field='recipe_count',
        tool_values=(
            row.get('tool') for recipe in recipes for row in mapping_rows(recipe.get('commands'))
        ),
        command_count=sum(len(mapping_rows(recipe.get('commands'))) for recipe in recipes),
    )


def collect_external_quality_tool_inventory(root: Path) -> Dict[str, object]:
    """Collect external quality tool catalog coverage for inventory artifacts."""
    tools = external_quality_tool_catalog(root)
    return {
        'tool_count': len(tools),
        'targeted_tool_count': sum(_int_field(item, 'target_count') > 0 for item in tools),
        'target_count': sum(_int_field(item, 'target_count') for item in tools),
        'tools': tools,
        **{
            count_field: sum(bool(item.get(source_field)) for item in tools)
            for count_field, source_field in _EXTERNAL_QUALITY_BOOL_FIELDS
        },
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _pipe_values(value: str) -> Tuple[str, ...]:
    return tuple(token for token in value.split('|') if token)


def _inventory_context(root: Path) -> _InventoryContext:
    return root, collect_repo_surface_paths(root)


def _inventory_payload(
    *,
    rows: List[Dict[str, object]],
    rows_field: str,
    count_field: str,
    tool_values: Optional[Iterable[object]] = None,
    **extra: object,
) -> Dict[str, object]:
    tools = sorted_unique_strings(
        tool_values if tool_values is not None else (row.get('tool') for row in rows)
    )
    return {
        count_field: len(rows),
        'tool_count': len(tools),
        'tools': tools,
        rows_field: rows,
        **extra,
    }


def _command_metadata(
    command: Union[str, Sequence[str]],
    *,
    context: _InventoryContext,
) -> Dict[str, object]:
    root, known_paths = context
    entry = describe_command(command, root=root, known_paths=known_paths)
    return {
        'command': entry.get('command'),
        'tool': safe_string(entry.get('tool')),
        'surface_paths': string_list(entry.get('surface_paths')),
    }


def _run_policy_list(root: Path, mode: str) -> Dict[str, object]:
    command = build_required_command_plane_tool_command(
        'policy.run',
        '--list',
        '--json',
        '--mode',
        mode,
        '--base',
        'HEAD',
        '--head',
        'HEAD',
        python_executable=sys.executable,
    )
    completed = run_command(
        command, cwd=root, env=apply_pythonpath(root=root), capture_output=True, encoding='utf-8'
    )
    if not command_ok(completed):
        raise RuntimeError(
            f'run_policy --list failed for mode {mode}: {command_failure_detail(completed)}'
        )
    payload = _parse_json_payload(command_stdout(completed))
    if isinstance(payload, dict):
        return cast(Dict[str, object], payload)
    raise TypeError(f'run_policy --list produced invalid JSON payload for mode {mode}')


def _parse_json_payload(raw: str) -> object:
    text = raw.strip()
    if not text:
        raise ValueError('empty JSON payload')
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find('{')
        end = text.rfind('}')
        if start == -1 or end < start:
            raise
        return json.loads(text[start : end + 1])


def _policy_step_row(
    step: Dict[str, object],
    *,
    context: _InventoryContext,
) -> Optional[Dict[str, object]]:
    label = safe_string(step.get('label'))
    metadata = _command_metadata(string_list(step.get('command')), context=context)
    command = metadata.get('command')
    if not label or not isinstance(command, list) or not command:
        return None
    return {
        'label': label,
        'command': command,
        **{
            field: sorted_unique_strings(string_list(step.get(source)))
            for field, source in (('requires', 'requires'), ('modes_defined', 'modes'))
        },
        'modes_listed': set(),
        'modes_will_run': set(),
        'tool': metadata.get('tool'),
        'surface_paths': metadata.get('surface_paths'),
    }


def _load_pre_commit_payload(root: Path) -> Dict[str, object]:
    path = root / _PRE_COMMIT_PATH
    if not path.exists():
        return {}
    try:
        import yaml
    except Exception as exc:
        raise RuntimeError(f'PyYAML is required to parse .pre-commit-config.yaml: {exc}') from exc
    payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    return payload if isinstance(payload, dict) else {}


def _pre_commit_hook_row(
    repo_item: Dict[str, object],
    hook: Dict[str, object],
    *,
    context: _InventoryContext,
) -> Optional[Dict[str, object]]:
    hook_id = safe_string(hook.get('id'))
    if not hook_id:
        return None
    metadata = _command_metadata(safe_string(hook.get('entry')), context=context)
    return {
        **{field: safe_string(repo_item.get(field)) for field in ('repo', 'rev')},
        'id': hook_id,
        **{field: safe_string(hook.get(field)) for field in ('name', 'alias', 'language', 'files')},
        'entry': safe_string(metadata.get('command')),
        'stages': string_list(hook.get('stages')),
        'tool': safe_string(metadata.get('tool')) or hook_id,
    }


def _is_quality_recipe(name: str, commands: Sequence[str]) -> bool:
    lowered_name = name.lower()
    return any(token in lowered_name for token in _QUALITY_RECIPE_TOKENS) or any(
        token in '\n'.join(commands).lower() for token in _QUALITY_COMMAND_TOKENS
    )


def _int_field(row: Dict[str, object], field: str) -> int:
    value = row.get(field, 0)
    if isinstance(value, int):
        return value
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def _string_set_field(row: Dict[str, object], field: str) -> Set[str]:
    value = row.get(field)
    if isinstance(value, set):
        return cast(Set[str], value)
    resolved: Set[str] = set()
    row[field] = resolved
    return resolved


# ============================================================================
# Module State
# ============================================================================

_POLICY_MODES = _pipe_values('local|full|scheduled')
_PRE_COMMIT_PATH, _JUSTFILE_PATH = Path('.pre-commit-config.yaml'), Path('justfile')
_QUALITY_RECIPE_TOKENS = _pipe_values(
    'check|lint|format|policy|quality|governance|precommit|doc|type|compliance|security'
)
_QUALITY_COMMAND_TOKENS = _pipe_values(
    'di_effect_tooling.docs.checks.commands.|di_effect_tooling.docs.quality.|di_effect_tooling.docs.quality.strict.cli.audits|di_effect_tooling.mcp|di_effect_tooling.repo.ci.quality.cli.advisory|di_effect_tooling.repo.pre_commit.cli.scoped|di_effect_tooling.workflow.execution.orchestration.cli.web_flask|di-effect policy run|di-effect test run|di-effect test changed|di-effect test matrix|di-effect test mutation|di-effect test benchmarks|di-effect test benchmark baseline|di-effect test benchmark compare|di-effect control-plane check backend|di-effect control-plane check guide|di-effect control-plane check skill-activation|di-effect control-plane check workflow-summary|di-effect control-plane check handoff-recovery|di-effect docs build|di-effect docs check run|di-effect docs check fast|di-effect docs inventory check|di-effect docs inventory sync|di-effect ci templates sync|di-effect repo check |di-effect repo integration stack|di-effect repo integration suite|di-effect repo quality-inventory check|di-effect repo quality-inventory generate|ruff|mypy|ty|pre_commit|bandit|pip_audit|import_linter|markdownlint|mdformat|docformatter|pydoclint|docstr_coverage|vale|codespell|yamllint|actionlint|hadolint|shfmt|taplo|spectral|gitleaks|glab ci lint'
)
_EXTERNAL_QUALITY_BOOL_FIELDS = (
    ('runtime_probe_count', 'runtime_probe'),
    ('auto_fix_count', 'auto_fix'),
)
