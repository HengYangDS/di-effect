"""Generate quality tooling inventory artifacts.

Responsibility: Build a comprehensive quality-tool inventory from live repo entrypoints.
Usage: Generate/update JSON and Markdown inventory artifacts; supports --check drift mode.
Boundary: Read repository metadata and command plans; does not execute quality gates.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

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
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.governance_kernel import load_governance_kernel_profile
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_registry_policy import TOOL_STACK_REGISTRY
from di_effect_tooling.repo.tool_stack_runtime_surface import TOOL_STACK_LAUNCHER_KINDS
from di_effect_tooling.repo.tool_stack_runtime_surface import tool_stack_runtime_surface

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
_POLICY_MODES = ('local', 'full', 'scheduled')
_PRE_COMMIT_PATH = Path('.pre-commit-config.yaml')
_JUSTFILE_PATH = Path('justfile')
_GITHOOK_ENTRYPOINTS = (
    Path('.githooks/commit-msg'),
    Path('.githooks/post-merge'),
    Path('.githooks/post-rewrite'),
    Path('.githooks/pre-commit'),
    Path('.githooks/pre-push'),
)
_LINT_CONFIG_ROOT = Path('.config/lint')
_CHECKS_ROOT = Path('scripts/checks')
_RUN_ROOT = Path('scripts/run')
_SCRIPTS_ROOT = Path('scripts')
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

_RECIPE_LINE_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_-]*)(?:\s+[^:]+)?:(?:\s+.*)?$')
_QUALITY_RECIPE_TOKENS = (
    'check',
    'lint',
    'format',
    'policy',
    'quality',
    'governance',
    'precommit',
    'doc',
    'type',
    'compliance',
    'security',
)
_QUALITY_COMMAND_TOKENS = (
    'scripts/checks/',
    'scripts.checks.',
    'scripts/run/run_',
    'scripts.run.run_',
    'ruff',
    'mypy',
    'ty',
    'pre_commit',
    'bandit',
    'pip_audit',
    'import_linter',
    'markdownlint',
    'mdformat',
    'docformatter',
    'pydoclint',
    'docstr_coverage',
    'vale',
    'codespell',
    'yamllint',
    'taplo',
    'spectral',
    'gitleaks',
)
_SCRIPT_MODULE_LITERAL_RE = re.compile(r'\bscripts\.(?:checks|run)\.[A-Za-z0-9_\.]+\b')
_SCRIPT_PATH_LITERAL_RE = re.compile(r'\bscripts/(?:checks|run)/[A-Za-z0-9_\-/]+\.py\b')
_COMPATIBILITY_SCRIPT_ALIASES = {
    'scripts/checks/check_internal_imports.py': (
        'scripts/checks/check_package_import_contracts.py',
        'scripts/checks/check_module_dependency_contracts.py',
        'scripts/checks/check_import_boundary_contracts.py',
    ),
    'scripts/checks/check_layered_defaults.py': (
        'scripts/checks/check_action_profile_contracts.py',
    ),
    'scripts/checks/check_openspec_capability_registry.py': (
        'scripts/checks/check_openspec_capability_profiles.py',
    ),
    'scripts/checks/check_tier_dependencies.py': (
        'scripts/checks/check_assembly_dependency_contracts.py',
    ),
}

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


# ============================================================================
# Helpers
# ============================================================================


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


def _split_shell_like_command(command: str) -> List[str]:
    """Split one shell-like command string from config surfaces."""
    text = _safe_string(command)
    if not text:
        return []
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def _collect_governance_kernel_profile_script_paths(root: Path) -> Set[str]:
    """Collect canonical proof wrapper script paths from the governance kernel profile."""
    try:
        profile = load_governance_kernel_profile(root)
    except FileNotFoundError:
        return set()
    script_paths: Set[str] = set()
    for section_name in ('proof_sets', 'projection_sets', 'construction_sets'):
        section = profile.get(section_name)
        if not isinstance(section, dict):
            continue
        for item in section.values():
            if not isinstance(item, dict):
                continue
            for command in _string_list(item.get('commands')):
                tokens = _normalize_command_tokens(_split_shell_like_command(command), root=root)
                for script_path in _command_to_script_paths(tokens):
                    if script_path.startswith(('scripts/checks/', 'scripts/run/')):
                        script_paths.add(script_path)
    return script_paths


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
        match = _RECIPE_LINE_RE.match(line)
        if not match:
            continue
        name = match.group(1)
        recipes.setdefault(name, [])
        current = name
    return recipes


def _is_quality_recipe(name: str, commands: Sequence[str]) -> bool:
    """Return True when a just recipe is quality-oriented."""
    lowered_name = name.lower()
    if any(token in lowered_name for token in _QUALITY_RECIPE_TOKENS):
        return True
    body = '\n'.join(commands).lower()
    return any(token in body for token in _QUALITY_COMMAND_TOKENS)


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


def _collect_lint_config_inventory(root: Path) -> Dict[str, object]:
    """Collect lint configuration files under .config/lint."""
    lint_root = root / _LINT_CONFIG_ROOT
    files: List[str] = []
    if lint_root.exists():
        for path in sorted(lint_root.rglob('*'), key=lambda item: item.as_posix().lower()):
            if not path.is_file():
                continue
            files.append(path.relative_to(root).as_posix())
    return {'file_count': len(files), 'files': files}


def _extract_script_string_refs(value: str, known_paths: Set[str]) -> Set[str]:
    """Extract script path references from a string literal."""
    refs: Set[str] = set()
    stripped = value.strip().replace('\\', '/')
    if not stripped:
        return refs
    path_token = _module_token_to_script_path(stripped)
    if path_token and path_token in known_paths:
        refs.add(path_token)
    normalized_path = _normalize_script_token(stripped)
    if normalized_path in known_paths:
        refs.add(normalized_path)
    for token in _SCRIPT_MODULE_LITERAL_RE.finditer(stripped):
        path_token = _module_token_to_script_path(token.group(0))
        if path_token in known_paths:
            refs.add(path_token)
    for token in _SCRIPT_PATH_LITERAL_RE.finditer(stripped):
        path_token = _normalize_script_token(token.group(0))
        if path_token in known_paths:
            refs.add(path_token)
    return refs


def _extract_script_refs_from_python(
    path: Path,
    *,
    root: Path,
    known_paths: Set[str],
) -> List[str]:
    """Extract referenced script modules/paths from a Python file."""
    rel = path.relative_to(root).as_posix()
    source = read_text(path, encoding='utf-8', errors='replace')
    refs: Set[str] = set()

    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                path_token = _module_token_to_script_path(alias.name)
                if path_token in known_paths:
                    refs.add(path_token)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                base_token = _module_token_to_script_path(node.module)
                if base_token in known_paths:
                    refs.add(base_token)
                if node.module.startswith('scripts.'):
                    for alias in node.names:
                        if alias.name == '*':
                            continue
                        joined = _module_token_to_script_path(
                            '{0}.{1}'.format(node.module, alias.name)
                        )
                        if joined in known_paths:
                            refs.add(joined)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            refs.update(_extract_script_string_refs(node.value, known_paths))
    refs.discard(rel)
    return sorted(refs)


def _build_script_reference_graph(root: Path, script_paths: Iterable[str]) -> Dict[str, List[str]]:
    """Build a static graph of script-to-script references across scripts/."""
    known_paths = set(script_paths)
    graph: Dict[str, List[str]] = {}
    for rel in sorted(known_paths):
        path = root / rel
        if not path.is_file():
            graph[rel] = []
            continue
        graph[rel] = _extract_script_refs_from_python(path, root=root, known_paths=known_paths)
    return graph


def _expand_script_references(seeds: Set[str], graph: Dict[str, List[str]]) -> Set[str]:
    """Expand direct script references through the static script graph."""
    covered = {seed for seed in seeds if seed in graph}
    queue = list(covered)
    while queue:
        current = queue.pop()
        for ref in graph.get(current, []):
            if ref in covered:
                continue
            covered.add(ref)
            queue.append(ref)
    return covered | {seed for seed in seeds if seed not in graph}


def _expand_compatibility_aliases(covered: Set[str], known_paths: Set[str]) -> Set[str]:
    """Mark compatibility wrappers as covered once their canonical targets are covered."""
    expanded = set(covered)
    changed = True
    while changed:
        changed = False
        for alias, targets in _COMPATIBILITY_SCRIPT_ALIASES.items():
            if alias in expanded or alias not in known_paths:
                continue
            if any(target not in known_paths for target in targets):
                continue
            if all(target in expanded for target in targets):
                expanded.add(alias)
                changed = True
    return expanded


def _collect_githook_entrypoint_script_refs(root: Path, known_paths: Set[str]) -> Set[str]:
    """Collect script refs from canonical Git hook entrypoints."""
    refs: Set[str] = set()
    for rel_path in _GITHOOK_ENTRYPOINTS:
        path = root / rel_path
        if not path.is_file():
            continue
        refs.update(_extract_script_refs_from_python(path, root=root, known_paths=known_paths))
    return refs


def _collect_script_inventory(
    root: Path,
    policy_inventory: Dict[str, object],
    pre_commit_inventory: Dict[str, object],
    justfile_inventory: Dict[str, object],
) -> Dict[str, object]:
    """Collect script coverage inventory for checks/run wrappers."""
    all_script_paths = sorted(
        (
            path.relative_to(root).as_posix()
            for path in (root / _SCRIPTS_ROOT).rglob('*.py')
            if path.is_file()
        ),
        key=str.lower,
    )
    check_scripts = sorted(
        (path for path in all_script_paths if path.startswith('scripts/checks/check_')),
        key=str.lower,
    )
    run_scripts = sorted(
        (path for path in all_script_paths if path.startswith('scripts/run/run_')),
        key=str.lower,
    )
    known_paths = set(all_script_paths)
    referenced = set()
    for step in policy_inventory.get('steps', []):
        if not isinstance(step, dict):
            continue
        for script_path in _string_list(step.get('script_paths')):
            referenced.add(script_path)
    for hook in pre_commit_inventory.get('hooks', []):
        if not isinstance(hook, dict):
            continue
        token = _safe_string(hook.get('tool'))
        token = _normalize_script_token(token)
        if token.startswith('scripts/') and token.endswith('.py'):
            referenced.add(token)
    for recipe in justfile_inventory.get('recipes', []):
        if not isinstance(recipe, dict):
            continue
        commands = recipe.get('commands')
        if not isinstance(commands, list):
            continue
        for command_item in commands:
            if not isinstance(command_item, dict):
                continue
            token = _safe_string(command_item.get('tool'))
            token = _normalize_script_token(token)
            if token.startswith('scripts/') and token.endswith('.py'):
                referenced.add(token)
    referenced |= _collect_githook_entrypoint_script_refs(root, known_paths)
    script_graph = _build_script_reference_graph(root, all_script_paths)
    covered = _expand_script_references(referenced, script_graph)
    covered = _expand_compatibility_aliases(covered, known_paths)
    if 'scripts/run/run_universal_gate.py' in covered:
        covered |= _expand_script_references(
            _collect_governance_kernel_profile_script_paths(root),
            script_graph,
        )
        covered = _expand_compatibility_aliases(covered, known_paths)
    missing_checks = [path for path in check_scripts if path not in covered]
    missing_runs = [path for path in run_scripts if path not in covered]
    return {
        'check_script_count': len(check_scripts),
        'run_script_count': len(run_scripts),
        'direct_referenced_script_count': len(referenced),
        'covered_script_count': len(covered),
        'check_scripts': check_scripts,
        'run_scripts': run_scripts,
        'uncovered_check_scripts': missing_checks,
        'uncovered_run_scripts': missing_runs,
    }


def _collect_tool_stack_inventory() -> Dict[str, object]:
    """Collect canonical tool stack posture inventory."""
    tier_counts = {
        'primary': 0,
        'extended': 0,
        'exploratory': 0,
    }
    proof_lane_counts = {
        'default': 0,
        'scheduled': 0,
        'manual': 0,
    }
    areas = set()
    default_enabled_stacks = []
    launcher_counts = dict.fromkeys(TOOL_STACK_LAUNCHER_KINDS, 0)
    launchable_count = 0
    compose_launcher_count = 0
    delegated_launcher_count = 0
    multi_variant_count = 0
    profiled_launcher_count = 0
    curated_action_count = 0
    entries: List[Dict[str, object]] = []
    for item in TOOL_STACK_REGISTRY:
        surface = tool_stack_runtime_surface(item)
        areas.add(item.area)
        tier_counts[item.tier] = int(tier_counts.get(item.tier, 0)) + 1
        proof_lane_counts[item.proof_lane] = int(proof_lane_counts.get(item.proof_lane, 0)) + 1
        launcher_counts[surface.launcher] = int(launcher_counts.get(surface.launcher, 0)) + 1
        if item.default_enabled:
            default_enabled_stacks.append(item.name)
        if surface.unified_launcher:
            launchable_count += 1
        if surface.launcher == 'compose':
            compose_launcher_count += 1
        if surface.delegated_launcher:
            delegated_launcher_count += 1
        if surface.multi_variant:
            multi_variant_count += 1
        if surface.launcher_profiles:
            profiled_launcher_count += 1
        if any(not profile.passthrough_actions for profile in surface.launcher_profiles):
            curated_action_count += 1
        entries.append(
            {
                'name': item.name,
                'area': item.area,
                'tier': item.tier,
                'proof_lane': item.proof_lane,
                'default_enabled': bool(item.default_enabled),
                'launcher': surface.launcher,
                'launcher_targets': list(surface.launcher_targets),
                'unified_launcher': bool(surface.unified_launcher),
                'variant_names': list(surface.variant_names),
                'readme': item.readme,
                'compose': list(item.compose),
                'launcher_profile_count': len(surface.launcher_profiles),
                'launcher_profiles': [
                    {
                        'variant': profile.variant,
                        'target': profile.target,
                        'actions': list(profile.actions),
                        'action_aliases': [
                            '{0}={1}'.format(alias, action)
                            for alias, action in profile.action_aliases
                        ],
                        'default_args': list(profile.default_args),
                        'example_actions': list(profile.example_actions),
                        'passthrough_actions': bool(profile.passthrough_actions),
                        'forward_action': bool(profile.forward_action),
                    }
                    for profile in surface.launcher_profiles
                ],
            }
        )
    entries.sort(key=lambda row: (str(row['area']), str(row['name'])))
    default_enabled_stacks.sort()
    stack_count = len(entries)
    launcher_coverage_pct = (
        0.0 if stack_count == 0 else round((launchable_count / stack_count) * 100.0, 2)
    )
    return {
        'stack_count': stack_count,
        'area_count': len(areas),
        'default_enabled_count': len(default_enabled_stacks),
        'default_enabled_stacks': default_enabled_stacks,
        'launchable_count': launchable_count,
        'launcher_coverage_pct': launcher_coverage_pct,
        'compose_launcher_count': compose_launcher_count,
        'delegated_launcher_count': delegated_launcher_count,
        'multi_variant_count': multi_variant_count,
        'profiled_launcher_count': profiled_launcher_count,
        'curated_action_count': curated_action_count,
        'launcher_counts': launcher_counts,
        'tier_counts': tier_counts,
        'proof_lane_counts': proof_lane_counts,
        'stacks': entries,
    }


def _build_payload(root: Path) -> Dict[str, object]:
    """Build quality tooling inventory payload."""
    policy_inventory = _collect_policy_inventory(root)
    pre_commit_inventory = _collect_pre_commit_inventory(root)
    justfile_inventory = _collect_justfile_inventory(root)
    lint_config_inventory = _collect_lint_config_inventory(root)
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
        'tool_stacks': tool_stack_inventory,
        'script_coverage': script_inventory,
    }


def _table_cell(value: str) -> str:
    """Escape markdown table cell."""
    return value.replace('|', '\\|')


def _render_markdown(payload: Dict[str, object]) -> str:
    """Render payload to Markdown."""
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
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
