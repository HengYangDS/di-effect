"""Generate quality tooling inventory artifacts.

Responsibility: Build a comprehensive quality-tool inventory from live repo entrypoints.
Usage: Generate/update JSON and Markdown inventory artifacts; supports --check drift mode.
Boundary: Read repository metadata and command plans; does not execute quality gates.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.docs.mdformat import format_markdown
from di_effect_tooling.docs.mdformat import resolve_mdformat_config_dir
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_JSON
from di_effect_tooling.lint.gate_policy import QUALITY_INVENTORY_OUTPUT_MD
from di_effect_tooling.repo.governance_kernel import load_governance_kernel_profile
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

try:
    from scripts.generate._quality_tool_inventory_constants import QUALITY_COMMAND_TOKENS
    from scripts.generate._quality_tool_inventory_constants import QUALITY_RECIPE_LINE_RE
    from scripts.generate._quality_tool_inventory_constants import QUALITY_RECIPE_TOKENS
    from scripts.generate._quality_tool_inventory_runtime import _bootstrap_repo_runtime
except ImportError:  # pragma: no cover - direct script execution
    from _quality_tool_inventory_constants import QUALITY_COMMAND_TOKENS
    from _quality_tool_inventory_constants import QUALITY_RECIPE_LINE_RE
    from _quality_tool_inventory_constants import QUALITY_RECIPE_TOKENS
    from _quality_tool_inventory_runtime import _bootstrap_repo_runtime

# ============================================================================
# Types and Constants
# ============================================================================

_POLICY_MODES = ('local', 'full', 'scheduled')
_PRE_COMMIT_PATH = Path('.pre-commit-config.yaml')
_JUSTFILE_PATH = Path('justfile')
_DEFAULT_OUTPUT_JSON = Path(QUALITY_INVENTORY_OUTPUT_JSON)
_DEFAULT_OUTPUT_MD = Path(QUALITY_INVENTORY_OUTPUT_MD)
_DEPRECATED_ARTIFACT_PATHS = (
    Path('docs/_generated/quality_tooling_inventory.host.md'),
    Path('docs/_generated/quality_tooling_inventory.json'),
)
_PLACEHOLDER_PATHS = (
    Path('docs/_static/.gitkeep'),
    Path('docs/_templates/.gitkeep'),
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Generate quality tooling inventory artifacts.', add_completion=False)

OUTPUT_OPTION = typer.Option(
    _DEFAULT_OUTPUT_JSON,
    '--output',
    help='Output JSON artifact path.',
)
OUTPUT_MD_OPTION = typer.Option(
    _DEFAULT_OUTPUT_MD,
    '--output-md',
    help='Output Markdown artifact path.',
)
CHECK_OPTION = typer.Option(
    False,
    '--check',
    help='Check that inventory artifacts are up to date.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Path = OUTPUT_OPTION,
    output_md: Path = OUTPUT_MD_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Generate quality tooling inventory JSON/Markdown artifacts."""
    args = SimpleNamespace(output=output, output_md=output_md, check=check)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# Helpers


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


def _normalize_script_token(token: str) -> str:
    """Normalize a script/module token into a repo-relative script path."""
    cleaned = token.strip().replace('\\', '/')
    if cleaned.endswith('.py'):
        return cleaned
    if cleaned.startswith('scripts.'):
        return cleaned.replace('.', '/') + '.py'
    return cleaned


def _module_token_to_script_path(token: str) -> str:
    """Convert a scripts.* module token into a repo-relative script path."""
    normalized = _normalize_script_token(token)
    if normalized.startswith('scripts/') and normalized.endswith('.py'):
        return normalized
    return ''


def _extract_tool_token(command: Sequence[str]) -> str:
    """Extract a tool token from a command sequence."""
    if not command:
        return ''
    if len(command) >= 3 and command[1] == '-m':
        return _safe_string(command[2])
    if len(command) >= 2 and command[1].endswith('.py'):
        return _normalize_script_token(command[1])
    return Path(_safe_string(command[0])).name


def _command_to_script_paths(command: Sequence[str]) -> List[str]:
    """Extract referenced repository script paths from a command."""
    paths: List[str] = []
    for token in command:
        normalized = _normalize_script_token(token)
        if normalized.startswith('scripts/') and normalized.endswith('.py'):
            paths.append(normalized)
    if len(command) >= 3 and command[1] == '-m':
        module_path = _normalize_script_token(command[2])
        if module_path.startswith('scripts/') and module_path.endswith('.py'):
            paths.append(module_path)
    return sorted(set(paths))


def _looks_like_python_executable(token: str) -> bool:
    """Return True when token points to a Python executable."""
    cleaned = token.strip().replace('\\', '/')
    if not cleaned:
        return False
    name = Path(cleaned).name.lower()
    return name.startswith('python')


def _normalize_command_tokens(command: Sequence[str], *, root: Optional[Path] = None) -> List[str]:
    """Normalize command tokens for cross-platform stability."""
    root_prefix = ''
    if root is not None:
        root_prefix = root.resolve().as_posix().rstrip('/')
    normalized: List[str] = []
    for index, token in enumerate(command):
        cleaned = token.strip().replace('\\', '/')
        if not cleaned:
            continue
        if root_prefix:
            prefix = root_prefix + '/'
            if cleaned.lower().startswith(prefix.lower()):
                cleaned = cleaned[len(prefix) :]
        if index == 0 and _looks_like_python_executable(cleaned):
            normalized.append('python')
            continue
        normalized.append(cleaned)
    return normalized


def _collect_lint_config_inventory(root: Path) -> Dict[str, object]:
    """Load and run the tracked lint-config inventory helper."""
    _bootstrap_repo_runtime(Path(__file__))
    from di_effect_tooling.repo.quality_tool_inventory_lint_configs import (
        collect_lint_config_inventory as impl,
    )

    return impl(root)


collect_lint_config_inventory = _collect_lint_config_inventory


def _split_shell_like_command(command: str) -> List[str]:
    """Split one shell-like command string from config surfaces."""
    text = _safe_string(command)
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def _run_policy_list(root: Path, mode: str) -> dict:
    """Run run_policy --list --json for a specific mode."""
    command = [
        sys.executable,
        '-m',
        'scripts.run.run_policy',
        '--list',
        '--json',
        '--mode',
        mode,
        '--base',
        'HEAD',
        '--head',
        'HEAD',
    ]
    completed = subprocess.run(
        command,
        cwd=str(root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if completed.returncode != 0:
        error = completed.stderr.strip() or completed.stdout.strip() or 'unknown error'
        message = 'run_policy --list failed for mode {0}: {1}'.format(mode, error)
        raise RuntimeError(message)
    payload = _parse_json_payload(completed.stdout)
    if not isinstance(payload, dict):
        message = 'run_policy --list produced invalid JSON payload for mode {0}'.format(mode)
        raise TypeError(message)
    return payload


def _parse_json_payload(raw: str) -> object:
    """Parse JSON payload, tolerating surrounding log lines."""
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


def _collect_policy_inventory(root: Path) -> Dict[str, object]:
    """Collect policy gate inventory across canonical modes."""
    entries_by_key: Dict[str, Dict[str, object]] = {}
    mode_summaries: List[Dict[str, object]] = []
    for mode in _POLICY_MODES:
        payload = _run_policy_list(root, mode)
        steps = payload.get('steps')
        if not isinstance(steps, list):
            continue
        mode_summaries.append(
            {
                'mode': mode,
                'step_count': len(steps),
                'will_run_count': sum(1 for step in steps if bool(step.get('will_run'))),
            }
        )
        for step in steps:
            if not isinstance(step, dict):
                continue
            label = _safe_string(step.get('label'))
            command = _normalize_command_tokens(_string_list(step.get('command')), root=root)
            if not label or not command:
                continue
            key = json.dumps({'label': label, 'command': command}, sort_keys=True)
            item = entries_by_key.get(key)
            if item is None:
                item = {
                    'label': label,
                    'command': command,
                    'requires': sorted(set(_string_list(step.get('requires')))),
                    'modes_defined': sorted(set(_string_list(step.get('modes')))),
                    'modes_listed': set(),
                    'modes_will_run': set(),
                    'tool': _extract_tool_token(command),
                    'script_paths': _command_to_script_paths(command),
                }
                entries_by_key[key] = item
            item['modes_listed'].add(mode)
            if bool(step.get('will_run')):
                item['modes_will_run'].add(mode)
    entries: List[Dict[str, object]] = []
    for item in entries_by_key.values():
        entries.append(
            {
                'label': item['label'],
                'command': item['command'],
                'requires': item['requires'],
                'modes_defined': item['modes_defined'],
                'modes_listed': sorted(item['modes_listed']),
                'modes_will_run': sorted(item['modes_will_run']),
                'tool': item['tool'],
                'script_paths': item['script_paths'],
            }
        )
    entries.sort(key=lambda row: (str(row['label']), ' '.join(row['command'])))
    tools = sorted({str(item['tool']) for item in entries if str(item['tool'])})
    return {
        'modes': list(_POLICY_MODES),
        'mode_summaries': mode_summaries,
        'step_count': len(entries),
        'tool_count': len(tools),
        'tools': tools,
        'steps': entries,
    }


def _load_pre_commit_payload(root: Path) -> dict:
    """Load pre-commit YAML payload."""
    path = root / _PRE_COMMIT_PATH
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore[import-untyped]
    except Exception as exc:  # noqa: BLE001
        message = 'PyYAML is required to parse .pre-commit-config.yaml: {0}'.format(exc)
        raise RuntimeError(message) from exc
    raw = read_text(path, encoding='utf-8', errors='replace')
    payload = yaml.safe_load(raw)
    return payload if isinstance(payload, dict) else {}


def _hook_tool_token(hook: Dict[str, object]) -> str:
    """Return a representative tool token for a pre-commit hook."""
    hook_id = _safe_string(hook.get('id'))
    entry = _safe_string(hook.get('entry'))
    if entry:
        module_match = re.search(r'python\s+-m\s+([A-Za-z0-9_\.]+)', entry)
        if module_match:
            return module_match.group(1)
        if 'scripts/' in entry:
            script_match = re.search(r'(scripts/[A-Za-z0-9_\-\/]+\.py)', entry)
            if script_match:
                return script_match.group(1)
        first = entry.split()
        if first:
            return first[0]
    return hook_id


def _collect_pre_commit_inventory(root: Path) -> Dict[str, object]:
    """Collect pre-commit hook inventory."""
    payload = _load_pre_commit_payload(root)
    repos = payload.get('repos')
    hooks_payload: List[Dict[str, object]] = []
    if isinstance(repos, list):
        for repo_item in repos:
            if not isinstance(repo_item, dict):
                continue
            repo = _safe_string(repo_item.get('repo'))
            rev = _safe_string(repo_item.get('rev'))
            hooks = repo_item.get('hooks')
            if not isinstance(hooks, list):
                continue
            for hook_item in hooks:
                if not isinstance(hook_item, dict):
                    continue
                hook_id = _safe_string(hook_item.get('id'))
                if not hook_id:
                    continue
                entry = _safe_string(hook_item.get('entry'))
                name = _safe_string(hook_item.get('name'))
                alias = _safe_string(hook_item.get('alias'))
                stages = _string_list(hook_item.get('stages'))
                files = _safe_string(hook_item.get('files'))
                language = _safe_string(hook_item.get('language'))
                hooks_payload.append(
                    {
                        'repo': repo,
                        'rev': rev,
                        'id': hook_id,
                        'name': name,
                        'alias': alias,
                        'entry': entry,
                        'language': language,
                        'files': files,
                        'stages': stages,
                        'tool': _hook_tool_token(hook_item),
                    }
                )
    hooks_payload.sort(key=lambda item: (item['repo'], item['id'], item['entry']))
    tools = sorted({item['tool'] for item in hooks_payload if item.get('tool')})
    return {
        'hook_count': len(hooks_payload),
        'tool_count': len(tools),
        'tools': tools,
        'hooks': hooks_payload,
    }


def _parse_justfile_recipes(content: str) -> Dict[str, List[str]]:
    """Parse recipe->command mapping from justfile content."""
    recipes: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for raw in content.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            continue
        if line.startswith((' ', '\t')):
            if current is None:
                continue
            command = stripped[1:].strip() if stripped.startswith('@') else stripped
            if command:
                recipes[current].append(command)
            continue
        current = None
        if ':=' in line:
            continue
        match = QUALITY_RECIPE_LINE_RE.match(line)
        if not match:
            continue
        name = match.group(1)
        recipes.setdefault(name, [])
        current = name
    return recipes


def _is_quality_recipe(name: str, commands: Sequence[str]) -> bool:
    """Return True when a just recipe is quality-oriented."""
    lowered_name = name.lower()
    if any(token in lowered_name for token in QUALITY_RECIPE_TOKENS):
        return True
    body = '\n'.join(commands).lower()
    return any(token in body for token in QUALITY_COMMAND_TOKENS)


def _command_tool_token(command: str) -> str:
    """Extract a representative tool token from a shell command line."""
    module_match = re.search(r'python\s+-m\s+([A-Za-z0-9_\.]+)', command)
    if module_match:
        return module_match.group(1)
    script_match = re.search(r'(scripts/[A-Za-z0-9_\-\/]+\.py)', command)
    if script_match:
        return script_match.group(1)
    words = command.split()
    if not words:
        return ''
    return words[0]


def _collect_justfile_inventory(root: Path) -> Dict[str, object]:
    """Collect quality-relevant justfile recipes and commands."""
    path = root / _JUSTFILE_PATH
    if not path.exists():
        return {'recipe_count': 0, 'command_count': 0, 'tools': [], 'recipes': []}
    content = read_text(path, encoding='utf-8', errors='replace')
    recipe_map = _parse_justfile_recipes(content)
    recipes: List[Dict[str, object]] = []
    tools = set()
    for name in sorted(recipe_map):
        commands = recipe_map[name]
        if not _is_quality_recipe(name, commands):
            continue
        command_items = []
        for command in commands:
            tool = _command_tool_token(command)
            if tool:
                tools.add(tool)
            command_items.append({'command': command, 'tool': tool})
        recipes.append({'name': name, 'commands': command_items})
    command_count = sum(len(item['commands']) for item in recipes)
    return {
        'recipe_count': len(recipes),
        'command_count': command_count,
        'tools': sorted(tools),
        'recipes': recipes,
    }


def _collect_script_inventory(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
) -> Dict[str, object]:
    """Compatibility wrapper for script inventory collection."""
    _bootstrap_repo_runtime(Path(__file__))
    from di_effect_tooling.repo.quality_tool_inventory_script_coverage import (
        collect_script_inventory as impl,
    )

    return impl(
        root,
        policy_inventory,
        pre_commit_inventory,
        justfile_inventory,
        load_governance_kernel_profile_fn=load_governance_kernel_profile,
    )


def _collect_external_quality_tool_inventory(root: Path) -> Dict[str, object]:
    """Collect external quality tool catalog coverage for inventory artifacts."""
    _bootstrap_repo_runtime(Path(__file__))
    from scripts.maintenance import external_quality_tools

    tools = external_quality_tools._external_quality_tool_catalog(root)  # noqa: SLF001
    return {
        'tool_count': len(tools),
        'targeted_tool_count': sum(1 for item in tools if int(item.get('target_count', 0)) > 0),
        'target_count': sum(int(item.get('target_count', 0)) for item in tools),
        'runtime_probe_count': sum(1 for item in tools if bool(item.get('runtime_probe'))),
        'auto_fix_count': sum(1 for item in tools if bool(item.get('auto_fix'))),
        'tools': tools,
    }


def _collect_tool_stack_inventory() -> Dict[str, object]:
    """Compatibility wrapper for tool stack inventory collection."""
    _bootstrap_repo_runtime(Path(__file__))
    from di_effect_tooling.repo.quality_tool_inventory_tool_stacks import (
        collect_tool_stack_inventory as impl,
    )

    return impl(
        tool_stack_registry=TOOL_STACK_REGISTRY,
        launcher_kinds=TOOL_STACK_LAUNCHER_KINDS,
        runtime_surface_fn=tool_stack_runtime_surface,
    )


def _render_markdown(payload: Dict[str, object]) -> str:
    """Compatibility wrapper for markdown rendering."""
    _bootstrap_repo_runtime(Path(__file__))
    from di_effect_tooling.repo.quality_tool_inventory_markdown import (
        render_quality_tool_inventory_markdown as impl,
    )

    return impl(payload)


def _build_payload(root: Path) -> Dict[str, object]:
    """Build quality tooling inventory payload."""
    policy_inventory = _collect_policy_inventory(root)
    pre_commit_inventory = _collect_pre_commit_inventory(root)
    justfile_inventory = _collect_justfile_inventory(root)
    lint_config_inventory = collect_lint_config_inventory(root)
    external_quality_tool_inventory = _collect_external_quality_tool_inventory(root)
    tool_stack_inventory = _collect_tool_stack_inventory()
    script_inventory = _collect_script_inventory(
        root,
        policy_inventory=policy_inventory,
        pre_commit_inventory=pre_commit_inventory,
        justfile_inventory=justfile_inventory,
    )
    summary = {
        'policy_step_count': int(policy_inventory.get('step_count', 0)),
        'policy_tool_count': int(policy_inventory.get('tool_count', 0)),
        'pre_commit_hook_count': int(pre_commit_inventory.get('hook_count', 0)),
        'pre_commit_tool_count': int(pre_commit_inventory.get('tool_count', 0)),
        'just_recipe_count': int(justfile_inventory.get('recipe_count', 0)),
        'just_command_count': int(justfile_inventory.get('command_count', 0)),
        'lint_config_file_count': int(lint_config_inventory.get('file_count', 0)),
        'external_quality_tool_count': int(external_quality_tool_inventory.get('tool_count', 0)),
        'targeted_external_quality_tool_count': int(
            external_quality_tool_inventory.get('targeted_tool_count', 0)
        ),
        'external_quality_tool_target_count': int(
            external_quality_tool_inventory.get('target_count', 0)
        ),
        'runtime_probe_external_quality_tool_count': int(
            external_quality_tool_inventory.get('runtime_probe_count', 0)
        ),
        'tool_stack_count': int(tool_stack_inventory.get('stack_count', 0)),
        'primary_tool_stack_count': int(
            dict(tool_stack_inventory.get('tier_counts', {})).get('primary', 0)
        ),
        'exploratory_tool_stack_count': int(
            dict(tool_stack_inventory.get('tier_counts', {})).get('exploratory', 0)
        ),
        'default_enabled_tool_stack_count': int(
            tool_stack_inventory.get('default_enabled_count', 0)
        ),
        'launchable_tool_stack_count': int(tool_stack_inventory.get('launchable_count', 0)),
        'launcher_coverage_pct': float(tool_stack_inventory.get('launcher_coverage_pct', 0.0)),
        'compose_launcher_tool_stack_count': int(
            tool_stack_inventory.get('compose_launcher_count', 0)
        ),
        'delegated_launcher_tool_stack_count': int(
            tool_stack_inventory.get('delegated_launcher_count', 0)
        ),
        'multi_variant_tool_stack_count': int(tool_stack_inventory.get('multi_variant_count', 0)),
        'profiled_launcher_tool_stack_count': int(
            tool_stack_inventory.get('profiled_launcher_count', 0)
        ),
        'curated_action_tool_stack_count': int(tool_stack_inventory.get('curated_action_count', 0)),
        'readme_only_tool_stack_count': int(
            dict(tool_stack_inventory.get('launcher_counts', {})).get('readme-only', 0)
        ),
        'default_proof_tool_stack_count': int(
            dict(tool_stack_inventory.get('proof_lane_counts', {})).get('default', 0)
        ),
        'check_script_count': int(script_inventory.get('check_script_count', 0)),
        'run_script_count': int(script_inventory.get('run_script_count', 0)),
        'direct_referenced_script_count': int(
            script_inventory.get('direct_referenced_script_count', 0)
        ),
        'covered_script_count': int(script_inventory.get('covered_script_count', 0)),
        'uncovered_check_script_count': len(script_inventory.get('uncovered_check_scripts', [])),
        'uncovered_run_script_count': len(script_inventory.get('uncovered_run_scripts', [])),
    }
    return {
        'generated_at_utc': utc_now(),
        'summary': summary,
        'policy': policy_inventory,
        'pre_commit': pre_commit_inventory,
        'justfile': justfile_inventory,
        'lint_configs': lint_config_inventory,
        'external_quality_tools': external_quality_tool_inventory,
        'tool_stacks': tool_stack_inventory,
        'script_coverage': script_inventory,
    }


def _normalize_json_for_compare(payload: Dict[str, object]) -> str:
    """Normalize JSON payload for stable comparisons."""
    normalized = dict(payload)
    normalized.pop('generated_at_utc', None)
    return json.dumps(normalized, indent=2, sort_keys=True) + '\n'


def _normalize_markdown_for_compare(content: str) -> str:
    """Normalize markdown content for stable comparisons."""
    lines: List[str] = []
    for line in content.splitlines():
        if line.startswith('- Generated at (UTC):'):
            continue
        lines.append(line.rstrip())
    return '\n'.join(lines).strip() + '\n'


def _ensure_parent(path: Path) -> Path:
    """Ensure output parent exists and return absolute path."""
    root = repo_root()
    absolute = path if path.is_absolute() else (root / path)
    absolute.parent.mkdir(parents=True, exist_ok=True)
    return absolute


def _resolve_artifact_path(path: Path, *, root: Path) -> Path:
    """Resolve a possibly-relative artifact path against the repo root."""
    return path if path.is_absolute() else (root / path)


def _collect_side_artifact_issues(root: Path) -> List[str]:
    """Return deprecated artifact and placeholder drift issues."""
    issues: List[str] = []
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            issues.append(f'deprecated_artifact_present:{rel.as_posix()}')
    for rel in _PLACEHOLDER_PATHS:
        path = root / rel
        if not path.exists():
            issues.append(f'missing_placeholder:{rel.as_posix()}')
            continue
        if path.stat().st_size > 0:
            issues.append(f'placeholder_not_empty:{rel.as_posix()}')
    return issues


def _normalize_side_artifacts(root: Path) -> None:
    """Remove deprecated artifacts and restore empty placeholder files."""
    for rel in _DEPRECATED_ARTIFACT_PATHS:
        path = root / rel
        if path.exists():
            path.unlink()
    for rel in _PLACEHOLDER_PATHS:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        write_text(path, '', encoding='utf-8')


def _collect_reserved_output_target_issues(
    *,
    output_json: Path,
    output_md: Path,
    root: Path,
) -> List[str]:
    """Reject output targets that overlap deprecated or placeholder artifact paths."""
    reserved = {
        rel.as_posix()
        for rel in (
            *_DEPRECATED_ARTIFACT_PATHS,
            *_PLACEHOLDER_PATHS,
        )
    }
    issues: List[str] = []
    for label, candidate in (
        ('output_json', output_json),
        ('output_md', output_md),
    ):
        resolved = _resolve_artifact_path(candidate, root=root)
        try:
            rel = resolved.relative_to(root).as_posix()
        except ValueError:
            continue
        if rel in reserved:
            issues.append(f'reserved_output_target:{label}:{rel}')
    return issues


def _check_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> int:
    """Check artifact drift without writing."""
    active_root = repo_root() if root is None else root
    json_path = _resolve_artifact_path(output_json, root=active_root)
    md_path = _resolve_artifact_path(output_md, root=active_root)
    expected_json = _normalize_json_for_compare(payload)
    expected_md = _normalize_markdown_for_compare(markdown)
    current_json = ''
    current_md = ''
    if json_path.exists():
        try:
            parsed = json.loads(read_text(json_path, encoding='utf-8', errors='replace'))
            if isinstance(parsed, dict):
                current_json = _normalize_json_for_compare(parsed)
        except json.JSONDecodeError:
            current_json = ''
    if md_path.exists():
        current_md = _normalize_markdown_for_compare(
            read_text(md_path, encoding='utf-8', errors='replace')
        )
    mismatches = []
    if current_json != expected_json:
        mismatches.append(json_path.as_posix())
    if current_md != expected_md:
        mismatches.append(md_path.as_posix())
    side_issues = _collect_side_artifact_issues(active_root)
    if mismatches or side_issues:
        emit_line('Quality tooling inventory artifacts are out of date:')
        for path in mismatches:
            emit_line('- {0}'.format(path))
        for issue in side_issues:
            emit_line('- {0}'.format(issue))
        return 1
    emit_line('Quality tooling inventory artifacts are up to date.')
    return 0


def _write_artifacts(
    *,
    payload: Dict[str, object],
    markdown: str,
    output_json: Path,
    output_md: Path,
    root: Optional[Path] = None,
) -> None:
    """Write inventory artifacts."""
    active_root = repo_root() if root is None else root
    json_path = (
        _ensure_parent(output_json)
        if root is None
        else _resolve_artifact_path(output_json, root=active_root)
    )
    md_path = (
        _ensure_parent(output_md)
        if root is None
        else _resolve_artifact_path(output_md, root=active_root)
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    write_text(json_path, json.dumps(payload, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    write_text(md_path, markdown, encoding='utf-8')
    _normalize_side_artifacts(active_root)


def _run(args: SimpleNamespace) -> int:
    """Execute inventory generate/check workflow."""
    root = repo_root()
    reserved_target_issues = _collect_reserved_output_target_issues(
        output_json=args.output,
        output_md=args.output_md,
        root=root,
    )
    if reserved_target_issues:
        emit_line('Quality tooling inventory output targets are invalid:')
        for issue in reserved_target_issues:
            emit_line('- {0}'.format(issue))
        return 1
    payload = _build_payload(root)
    output_md = args.output_md if args.output_md.is_absolute() else (root / args.output_md)
    markdown = format_markdown(
        output_md,
        _render_markdown(payload),
        config_dir=resolve_mdformat_config_dir(root),
    )
    if bool(args.check):
        return _check_artifacts(
            payload=payload,
            markdown=markdown,
            output_json=args.output,
            output_md=args.output_md,
            root=root,
        )
    _write_artifacts(
        payload=payload,
        markdown=markdown,
        output_json=args.output,
        output_md=args.output_md,
        root=root,
    )
    emit_line(
        'Quality tooling inventory generated: json={0} md={1}'.format(args.output, args.output_md)
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    _bootstrap_repo_runtime(Path(__file__))
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
