"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

import os
import re
import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from urllib.parse import urlparse

from di_effect_compat.strings import removesuffix
from di_effect_compat.toml import tomllib
from di_effect_data.ir.constants import DEFAULT_IR_CAS_ROOT
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_skip
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.output import emit_report
from di_effect_tooling.cli.presentation import render_report
from di_effect_tooling.cli.presentation import render_section
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.lint.paths import LINT_DIR
from di_effect_tooling.mcp.runtime.template_contract import MCP_TEMPLATE_SSOT_EXEMPT_KEYS
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import COMPLIANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import MAINTENANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.completions_artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.config_layout_format_style import (
    check_format_style_consistency as _check_format_style_consistency,
)
from di_effect_tooling.repo.config_layout_policy import AGENT_AUTOMATION_ALLOWED_SUFFIXES
from di_effect_tooling.repo.config_layout_policy import CONFIG_ALLOWED_DIRS
from di_effect_tooling.repo.config_layout_policy import CONFIG_ALLOWED_FILES
from di_effect_tooling.repo.config_layout_policy import LINT_ALLOWED_DIRS
from di_effect_tooling.repo.config_layout_policy import LINT_ALLOWED_FILES
from di_effect_tooling.repo.config_layout_policy import LINT_ALLOWED_SUBDIR_FILES
from di_effect_tooling.repo.config_layout_policy import LINT_BASELINE_PATTERN
from di_effect_tooling.repo.config_layout_policy import LINT_FORBIDDEN_PATHS
from di_effect_tooling.repo.config_layout_policy import LINT_REQUIRED_FILES
from di_effect_tooling.repo.config_layout_policy import TOOLING_REPO_DIR
from di_effect_tooling.repo.config_layout_policy import TOOLING_REPO_REQUIRED_FILES
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_ARTIFACTS_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_ARTIFACTS_ROOT
from di_effect_tooling.repo.e2e_artifact_defaults import E2E_ARTIFACTS_ROOT
from di_effect_tooling.repo.env import INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS
from di_effect_tooling.repo.env import INTEGRATION_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import INTEGRATION_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS
from di_effect_tooling.repo.env import TOOLS_ENV_DAG_SECTION_ORDER
from di_effect_tooling.repo.env import TOOLS_ENV_DATAHUB_KAFKA_CONTRACT
from di_effect_tooling.repo.env import TOOLS_ENV_ENDPOINT_PORT_CONTRACTS
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_POINTER_KEYS
from di_effect_tooling.repo.env import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env import TOOLS_ENV_SECTION_ORDER
from di_effect_tooling.repo.golden_path_artifact_defaults import GOLDEN_PATH_ARTIFACTS_ROOT
from di_effect_tooling.repo.learning_artifact_defaults import LEARNING_ARTIFACTS_ROOT
from di_effect_tooling.repo.openspec_artifact_defaults import OPENSPEC_ARTIFACTS_ROOT
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.tool_stack_defaults import INTEGRATION_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_COMPOSE_REL_PATH
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_MARQUEZ_CONFIG_REL_PATH
from di_effect_tooling.repo.tool_stack_defaults import LINEAGE_MARQUEZ_RUNTIME_SERVICE
from di_effect_tooling.repo.tool_stack_defaults import TOOLS_COMPOSE_GLOBS
from di_effect_tooling.repo.tool_stack_defaults import TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS
from di_effect_tooling.repo.tool_stack_defaults import TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS
from di_effect_tooling.repo.tool_stack_defaults import TOOLS_ROOT_REL_PATH
from di_effect_tooling.repo.work_tracking_defaults import WORK_TRACKING_ARTIFACTS_ROOT

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

ROOT_PRE_COMMIT = Path('.pre-commit-config.yaml')
DEPRECATED_PRE_COMMIT = Path('.config/lint/pre-commit-config.yaml')
CONFIG_ROOT = Path('.config')
TOOLING_CONDA_ENV = Path('.config/tooling/conda/environment.yml')
RUNTIME_ENV_DIR = Path('.config/env')
RUNTIME_CONDA_DIR = RUNTIME_ENV_DIR / 'conda'
RUNTIME_ENV_FILENAME = 'environment.yml'
RUNTIME_ENV_EXAMPLE_GLOB = '.env.*.example'
RUNTIME_ENV_EXAMPLE_SUFFIX = '.example'
RUNTIME_ENV_LOCAL_SUFFIX = '.local'
RUNTIME_ENV_MACHINE_PATH_PATTERNS = (
    re.compile(
        r'(?<![A-Za-z0-9_])(?:[A-Za-z]:[\\/](?:Users|Documents and Settings)[\\/][^\s\"`]+)'
    ),
    re.compile(r'(?<![A-Za-z0-9_:/])/(?:Users|home)/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._~/-]+)?'),
)
TOOLS_COMPOSE_ROOT = TOOLS_ROOT_REL_PATH
TOOLS_COMPOSE_ENV_REF_PATTERN = re.compile(r'(?<!\$)\$\{([A-Z0-9_]+)(?::-[^}]*)?\}')
TOOLS_ENV_INLINE_DEFAULT_PATTERN = re.compile(r'(?<!\$)\$\{([A-Z0-9_]+):-([^}]*)\}')
TOOLS_ENV_JINJA_ENV_VAR_PATTERN = re.compile(r'env_var\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*\)')
TOOLS_ENV_JINJA_ENV_VAR_DEFAULT_PATTERN = re.compile(r'env_var\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*,')
MCP_TEMPLATE_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
MCP_TEMPLATE_GLOB = 'mcp*.json'
COMPOSE_NUMERIC_HOST_PORT_PATTERN = re.compile(r'^-\s*[\'"]?(\d+):(\d+)[\'"]?\s*$')
HOST_PORT_VALUE_PATTERN = re.compile(r'^([^:]+):(\d+)$')
MSSQL_DSN_SERVER_PATTERN = re.compile(r'(?:^|;)Server=([^;,]+)(?:,(\d+))?(?:;|$)', re.IGNORECASE)
ENV_DEMO_PASSWORD_URL_PATTERN = re.compile(r'://[^:@/\s]+:password@', re.IGNORECASE)
ENV_DEMO_PASSWORD_DSN_PATTERN = re.compile(r'(?:^|[;])PWD=password(?:[;]|$)', re.IGNORECASE)
TOOLS_PYTHON_ENV_DEFAULT_PATTERNS = (
    re.compile(r'get_env\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*,\s*default\s*=\s*[\'"][^\'"]+[\'"]'),
    re.compile(r'get_env\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*,\s*default\s*=\s*(?:True|False)'),
    re.compile(r'get_env_int\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*,\s*default\s*=\s*-?\d+'),
)
TOOLS_ENV_EXAMPLE_PATH = TOOLS_ENV_EXAMPLE_REL_PATH
INTEGRATION_ENV_EXAMPLE_PATH = INTEGRATION_ENV_EXAMPLE_REL_PATH
INTEGRATION_COMPOSE_PATH = INTEGRATION_COMPOSE_REL_PATH
ENV_SECTION_SEPARATOR_RE = re.compile(r'^#\s*=+\s*$')
ENV_SECTION_TITLE_RE = re.compile(r'^#\s+(.+?)\s*$')
DEPRECATED_RUNTIME_ENV_KEY_PREFIXES = ('DI_EFFECT_WORK_TRACKING_OPS_',)
RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS = (
    Path('scripts'),
    Path('packages'),
    Path('examples'),
)
RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES = frozenset(
    {
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/env.py'),
    }
)
RUNTIME_ENV_PATH_LITERALS = (
    TOOLS_ENV_LOCAL_REL,
    TOOLS_ENV_EXAMPLE_REL,
    INTEGRATION_ENV_LOCAL_REL,
    INTEGRATION_ENV_EXAMPLE_REL,
)
ARTIFACT_LITERAL_SCAN_DIRS = (
    Path('scripts'),
    Path('packages'),
    Path('examples'),
)
WORK_TRACKING_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/work_tracking_defaults.py'
)
DOCS_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/docs_artifact_defaults.py'
)
OPENSPEC_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py'
)
COLLABORATION_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_artifact_defaults.py'
)
LEARNING_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/learning_artifact_defaults.py'
)
COMPLETIONS_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/completions_artifact_defaults.py'
)
DIAGRAMS_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/diagrams_artifact_defaults.py'
)
GOLDEN_PATH_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/golden_path_artifact_defaults.py'
)
E2E_ARTIFACT_DEFAULTS_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/e2e_artifact_defaults.py'
)
IR_CAS_ARTIFACT_DEFAULTS_PATH = Path('packages/di-effect-data/src/di_effect_data/ir/constants.py')
_ARTIFACT_LITERAL_POLICIES = {
    'work_tracking': {
        'label': 'Work-tracking',
        'literal': WORK_TRACKING_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.work_tracking_defaults',
        'allowed_files': frozenset({WORK_TRACKING_DEFAULTS_PATH}),
    },
    'docs': {
        'label': 'Docs',
        'literal': DOCS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.docs_artifact_defaults',
        'allowed_files': frozenset({DOCS_ARTIFACT_DEFAULTS_PATH}),
    },
    'openspec': {
        'label': 'OpenSpec',
        'literal': OPENSPEC_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.openspec_artifact_defaults',
        'allowed_files': frozenset({OPENSPEC_ARTIFACT_DEFAULTS_PATH}),
    },
    'handoffs': {
        'label': 'Handoff',
        'literal': HANDOFFS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.collaboration_artifact_defaults',
        'allowed_files': frozenset({COLLABORATION_ARTIFACT_DEFAULTS_PATH}),
    },
    'agentic': {
        'label': 'Agentic',
        'literal': AGENTIC_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.collaboration_artifact_defaults',
        'allowed_files': frozenset({COLLABORATION_ARTIFACT_DEFAULTS_PATH}),
    },
    'compliance': {
        'label': 'Compliance',
        'literal': COMPLIANCE_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.collaboration_artifact_defaults',
        'allowed_files': frozenset({COLLABORATION_ARTIFACT_DEFAULTS_PATH}),
    },
    'maintenance': {
        'label': 'Maintenance',
        'literal': MAINTENANCE_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.collaboration_artifact_defaults',
        'allowed_files': frozenset({COLLABORATION_ARTIFACT_DEFAULTS_PATH}),
    },
    'learning': {
        'label': 'Learning',
        'literal': LEARNING_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.learning_artifact_defaults',
        'allowed_files': frozenset({LEARNING_ARTIFACT_DEFAULTS_PATH}),
    },
    'completions': {
        'label': 'Completions',
        'literal': COMPLETIONS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.completions_artifact_defaults',
        'allowed_files': frozenset({COMPLETIONS_ARTIFACT_DEFAULTS_PATH}),
    },
    'diagrams': {
        'label': 'Diagrams',
        'literal': DIAGRAMS_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.diagrams_artifact_defaults',
        'allowed_files': frozenset({DIAGRAMS_ARTIFACT_DEFAULTS_PATH}),
    },
    'golden_path': {
        'label': 'Golden-path',
        'literal': GOLDEN_PATH_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.golden_path_artifact_defaults',
        'allowed_files': frozenset({GOLDEN_PATH_ARTIFACT_DEFAULTS_PATH}),
    },
    'e2e': {
        'label': 'E2E',
        'literal': E2E_ARTIFACTS_ROOT + '/',
        'module': 'di_effect_tooling.repo.e2e_artifact_defaults',
        'allowed_files': frozenset({E2E_ARTIFACT_DEFAULTS_PATH}),
    },
    'ir_cas': {
        'label': 'IR CAS',
        'literal': DEFAULT_IR_CAS_ROOT + '/',
        'module': 'di_effect_data.ir.constants',
        'allowed_files': frozenset({IR_CAS_ARTIFACT_DEFAULTS_PATH}),
    },
}
ARTIFACT_LITERAL_ALLOWED_FILES = frozenset(
    path for policy in _ARTIFACT_LITERAL_POLICIES.values() for path in policy['allowed_files']
)
IDE_PYCHARM_DIR = Path('.config/ide/pycharm')
DEPRECATED_IDE_MODULE = IDE_PYCHARM_DIR / 'di-effect.iml'
TOOLING_AUTOMATION_DIR = Path('.config/tooling/automation')
AGENT_AUTOMATION_DIR = Path('.config/tooling/agents/automation')
LEARNING_CONFIG_PATH = TOOLING_AUTOMATION_DIR / 'learning.toml'
LEGACY_LEARNING_SOURCES_PATH = TOOLING_AUTOMATION_DIR / 'learning_sources.txt'
LEGACY_LEARNING_ALLOWLIST_PATH = TOOLING_AUTOMATION_DIR / 'learning_allowlist.txt'
_ALLOWLIST_DOMAIN_RE = re.compile(
    r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$'
)
CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
_RUNTIME_ENV_LITERAL_POLICY_KEY = 'runtime_env'
CHECK_TITLE = 'Config layout'
CONFIG_LAYOUT_SCOPE_MANIFEST = 'manifest-scoped'
CONFIG_LAYOUT_SCOPE_REPO = 'repo-wide'
CONFIG_LAYOUT_HINT_BULLETS = (
    'keep runtime templates in .config/env and tooling envs under .config/tooling',
    'keep lint configs under .config/lint/{python,markdown,prose} with approved filenames',
    'keep learning automation in .config/tooling/automation and avoid .txt agent automation config',
    'map tools and integration compose variables, endpoint ports, and local-env pointers to the tracked .config/env templates',
    'use shared defaults modules for governed env, artifact, and tool-stack paths instead of hard-coded literals',
)

# ============================================================================
# Helpers
# ============================================================================


def _manifest_scope_requested() -> bool:
    """Return whether config-layout should honor manifest-scoped paths."""
    return bool(str(os.environ.get(CHANGED_FILES_MANIFEST_ENV, '') or '').strip())


def _resolve_changed_scope(root: Path) -> Optional[Set[str]]:
    """Return normalized changed-path scope when manifest mode is active."""
    if not _manifest_scope_requested():
        return None
    changed = git_changed_files(root, base=None, head=None)
    if changed is None:
        return None
    return {
        str(item or '').strip().replace('\\', '/') for item in changed if str(item or '').strip()
    }


def _scope_matches(
    changed_paths: Optional[Set[str]],
    *,
    exact: Tuple[str, ...] = (),
    prefixes: Tuple[str, ...] = (),
) -> bool:
    """Return whether changed scope intersects the requested exact/prefix paths."""
    if changed_paths is None:
        return True
    for path in changed_paths:
        if path in exact:
            return True
        if any(path.startswith(prefix) for prefix in prefixes):
            return True
    return False


def _scope_has_python_targets(
    changed_paths: Optional[Set[str]],
    *,
    scan_dirs,
    allowed_files,
) -> bool:
    """Return whether changed scope touches Python files relevant to a literal scan."""
    if changed_paths is None:
        return True
    prefixes = tuple(path.as_posix().rstrip('/') + '/' for path in scan_dirs)
    allowed = {path.as_posix() for path in allowed_files}
    for path in changed_paths:
        if not path.endswith(('.py', '.pyi')):
            continue
        if path in allowed or any(path.startswith(prefix) for prefix in prefixes):
            return True
    return False


def _check_root_files(root: Path) -> list:
    """Check required root-level config files."""
    issues = []
    if not (root / ROOT_PRE_COMMIT).is_file():
        issues.append('Missing root pre-commit config: .pre-commit-config.yaml')
    if (root / DEPRECATED_PRE_COMMIT).exists():
        issues.append(
            'Deprecated pre-commit config still exists: .config/lint/pre-commit-config.yaml'
        )
    if not (root / TOOLING_CONDA_ENV).is_file():
        issues.append('Missing tooling conda env file: .config/tooling/conda/environment.yml')
    return issues


def _check_config_root_entries(root: Path) -> list:
    """Check entries under the .config root."""
    issues = []
    config_root = root / CONFIG_ROOT
    if not config_root.is_dir():
        issues.append('Missing config root directory: .config')
        return issues
    for entry in config_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in CONFIG_ALLOWED_DIRS:
                issues.append(f'Unexpected config directory: {rel}')
            continue
        if entry.is_file() and entry.name not in CONFIG_ALLOWED_FILES:
            issues.append(f'Unexpected config file: {rel}')
    return issues


def _check_runtime_env(root: Path) -> list:
    """Check runtime env template layout."""
    issues = []
    if (root / RUNTIME_CONDA_DIR).exists():
        issues.append('Runtime env templates must not include conda: .config/env/conda')

    env_dir = root / RUNTIME_ENV_DIR
    if env_dir.is_dir():
        for path in iter_paths_by_glob(env_dir, [RUNTIME_ENV_FILENAME]):
            rel_path = path.relative_to(root)
            issues.append(
                f'Runtime env templates must not include {RUNTIME_ENV_FILENAME}: {rel_path}'
            )
        for path in sorted(env_dir.rglob(RUNTIME_ENV_EXAMPLE_GLOB)):
            rel_path = path.relative_to(root)
            if not path.is_file():
                continue
            local_name = (
                removesuffix(path.name, RUNTIME_ENV_EXAMPLE_SUFFIX) + RUNTIME_ENV_LOCAL_SUFFIX
            )
            local_path = path.with_name(local_name)
            if _is_git_tracked(root, local_path.relative_to(root)):
                local_rel = local_path.relative_to(root).as_posix()
                issues.append(f'Runtime env local override must be untracked: {local_rel}')
            text = read_text(path, encoding='utf-8-sig', errors='replace')
            for line_no, line in enumerate(text.splitlines(), 1):
                if any(pattern.search(line) for pattern in RUNTIME_ENV_MACHINE_PATH_PATTERNS):
                    issues.append(
                        'Runtime env template must not contain machine-specific absolute paths: '
                        f'{rel_path.as_posix()}:{line_no}'
                    )
                stripped = line.strip()
                if not stripped or stripped.startswith('#') or '=' not in stripped:
                    continue
                key, value = stripped.split('=', 1)
                key = key.strip()
                value = value.strip()
                for prefix in DEPRECATED_RUNTIME_ENV_KEY_PREFIXES:
                    if key.startswith(prefix):
                        issues.append(
                            'Runtime env template contains deprecated key prefix "{0}": {1}:{2}'.format(
                                prefix,
                                rel_path.as_posix(),
                                line_no,
                            )
                        )
                if ENV_DEMO_PASSWORD_URL_PATTERN.search(
                    value
                ) or ENV_DEMO_PASSWORD_DSN_PATTERN.search(value):
                    issues.append(
                        'Runtime env connection string must not embed demo password literals: '
                        '{0}:{1} ({2})'.format(rel_path.as_posix(), line_no, key)
                    )
    return issues


def _check_runtime_env_path_literals(root: Path) -> list:
    """Check that source code references runtime env paths via shared constants."""
    issues_by_policy = _scan_python_literal_policies(
        root,
        policies=(_runtime_env_literal_scan_policy(),),
    )
    return list(issues_by_policy.get(_RUNTIME_ENV_LITERAL_POLICY_KEY, ()))


def _scan_python_literal_issues(
    records: Tuple[Tuple[str, str], ...],
    *,
    policies: Tuple[dict, ...],
) -> Dict[str, List[str]]:
    """Scan prepared Python-source records and collect hard-coded literal issues."""
    issues_by_policy: Dict[str, List[str]] = {str(policy['key']): [] for policy in policies}
    for rel_path, text in records:
        active_policies = []
        for policy in policies:
            if rel_path in policy['allowed_files']:
                continue
            if not any(hint in text for hint in policy['text_hints']):
                continue
            active_policies.append(policy)
        if not active_policies:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            for policy in active_policies:
                matched_literal = ''
                for literal in policy['literals']:
                    if literal in line:
                        matched_literal = literal
                        break
                if not matched_literal:
                    continue
                issues_by_policy[str(policy['key'])].append(
                    policy['issue_builder'](rel_path, line_no, matched_literal)
                )
    return issues_by_policy


def _dedupe_scan_dirs(*groups: Tuple[Path, ...]) -> Tuple[Path, ...]:
    """Return unique scan directories in stable order."""
    scan_dirs: List[Path] = []
    seen = set()
    for group in groups:
        for path in group:
            key = path.as_posix()
            if key in seen:
                continue
            seen.add(key)
            scan_dirs.append(path)
    return tuple(scan_dirs)


def _load_python_literal_records(
    root: Path,
    *,
    scan_dirs: Tuple[Path, ...],
) -> Tuple[Tuple[str, str], ...]:
    """Load repo-relative Python source records for literal-policy scanning."""
    records: List[Tuple[str, str]] = []
    seen = set()
    for scan_dir in scan_dirs:
        target_dir = root / scan_dir
        if not target_dir.is_dir():
            continue
        for path in sorted(target_dir.rglob('*.py')):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root).as_posix()
            if rel_path in seen:
                continue
            seen.add(rel_path)
            records.append((rel_path, read_text(path, encoding='utf-8-sig', errors='replace')))
    return tuple(records)


def _runtime_env_literal_issue(rel_path: str, line_no: int, literal: str) -> str:
    """Render one runtime-env literal issue."""
    return (
        'Runtime env path literal should use di_effect_tooling.repo.env constants: '
        + '{0}:{1} ({2})'.format(rel_path, line_no, literal)
    )


def _runtime_env_literal_scan_policy() -> dict:
    """Return the runtime-env literal scan policy."""
    return {
        'key': _RUNTIME_ENV_LITERAL_POLICY_KEY,
        'scan_dirs': tuple(RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS),
        'allowed_files': frozenset(
            path.as_posix() for path in RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES
        ),
        'text_hints': tuple(RUNTIME_ENV_PATH_LITERALS),
        'literals': tuple(RUNTIME_ENV_PATH_LITERALS),
        'issue_builder': _runtime_env_literal_issue,
    }


def _artifact_literal_policy(key: str) -> dict:
    """Return one artifact literal policy by key."""
    return _ARTIFACT_LITERAL_POLICIES[key]


def _artifact_literal_issue_builder(key: str) -> Callable[[str, int, str], str]:
    """Return the issue builder for one artifact literal policy."""
    policy = _artifact_literal_policy(key)
    return lambda rel_path, line_no, _literal: (
        '{0} artifact path literal should use {1} constants: '.format(
            policy['label'],
            policy['module'],
        )
        + '{0}:{1}'.format(rel_path, line_no)
    )


def _artifact_literal_scan_policy(key: str) -> dict:
    """Return one artifact literal scan policy."""
    policy = _artifact_literal_policy(key)
    literal_root = str(policy['literal']).rstrip('/')
    return {
        'key': key,
        'scan_dirs': tuple(ARTIFACT_LITERAL_SCAN_DIRS),
        'allowed_files': frozenset(path.as_posix() for path in policy['allowed_files']),
        'text_hints': (literal_root,),
        'literals': (literal_root, literal_root + '/'),
        'issue_builder': _artifact_literal_issue_builder(key),
    }


def _artifact_literal_scan_policies(*, keys: Optional[Tuple[str, ...]] = None) -> Tuple[dict, ...]:
    """Return artifact literal scan policies in stable order."""
    policy_keys = tuple(_ARTIFACT_LITERAL_POLICIES) if keys is None else tuple(keys)
    return tuple(_artifact_literal_scan_policy(key) for key in policy_keys)


def _scan_python_literal_policies(
    root: Path,
    *,
    policies: Tuple[dict, ...],
) -> Dict[str, List[str]]:
    """Scan Python literal policies through one prepared source inventory."""
    if not policies:
        return {}
    scan_dirs = _dedupe_scan_dirs(*(tuple(policy['scan_dirs']) for policy in policies))
    records = _load_python_literal_records(root, scan_dirs=scan_dirs)
    return _scan_python_literal_issues(records, policies=policies)


def _check_artifact_path_literals_from_policy(root: Path, *, key: str) -> list:
    """Check that source code references one artifact domain via shared constants."""
    issues_by_policy = _scan_python_literal_policies(
        root,
        policies=(_artifact_literal_scan_policy(key),),
    )
    return list(issues_by_policy.get(key, ()))


def _check_all_artifact_path_literals(root: Path) -> list:
    """Check all governed artifact domains for hard-coded source literals."""
    issues = []
    issues_by_policy = _scan_python_literal_policies(
        root,
        policies=_artifact_literal_scan_policies(),
    )
    for key in _ARTIFACT_LITERAL_POLICIES:
        issues.extend(issues_by_policy.get(key, ()))
    return issues


def _check_work_tracking_artifact_path_literals(root: Path) -> list:
    """Check that source code references work-tracking artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='work_tracking')


def _check_docs_artifact_path_literals(root: Path) -> list:
    """Check that source code references docs artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='docs')


def _check_openspec_artifact_path_literals(root: Path) -> list:
    """Check that source code references OpenSpec artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='openspec')


def _check_handoff_artifact_path_literals(root: Path) -> list:
    """Check that source code references handoff artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='handoffs')


def _check_agentic_artifact_path_literals(root: Path) -> list:
    """Check that source code references agentic artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='agentic')


def _check_compliance_artifact_path_literals(root: Path) -> list:
    """Check that source code references compliance artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='compliance')


def _check_maintenance_artifact_path_literals(root: Path) -> list:
    """Check that source code references maintenance artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='maintenance')


def _check_learning_artifact_path_literals(root: Path) -> list:
    """Check that source code references learning artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='learning')


def _check_completions_artifact_path_literals(root: Path) -> list:
    """Check that source code references completion artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='completions')


def _check_diagrams_artifact_path_literals(root: Path) -> list:
    """Check that source code references diagram artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='diagrams')


def _check_golden_path_artifact_path_literals(root: Path) -> list:
    """Check that source code references golden-path artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='golden_path')


def _check_e2e_artifact_path_literals(root: Path) -> list:
    """Check that source code references e2e artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='e2e')


def _check_ir_cas_artifact_path_literals(root: Path) -> list:
    """Check that source code references IR CAS artifact paths via shared constants."""
    return _check_artifact_path_literals_from_policy(root, key='ir_cas')


def _check_tools_env_contract(root: Path) -> list:
    """Ensure tools env references are declared in tools env template."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append('Missing tools env example: {0}'.format(TOOLS_ENV_EXAMPLE_PATH.as_posix()))
        return issues

    env_keys = _parse_env_keys(env_example)
    env_refs = _collect_tools_env_refs(root)
    for key in sorted(env_refs):
        if key in env_keys:
            continue
        first_ref = env_refs[key][0]
        issues.append(
            'Tools env contract missing key in {0}: '.format(TOOLS_ENV_EXAMPLE_PATH.as_posix())
            + '{0} (referenced by {1})'.format(key, first_ref)
        )
    return issues


def _check_tools_env_inline_defaults(root: Path) -> list:
    """Ensure tools configs do not duplicate defaults inline."""
    issues = []
    for path in _iter_tools_env_inline_default_paths(root):
        issues.extend(_collect_tools_env_inline_default_issues(root, path))
    return issues


def _check_tools_shell_env_defaults(root: Path) -> list:
    """Ensure tool shell launchers do not duplicate tracked env defaults inline."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        return issues

    env_keys = _parse_env_keys(env_example)
    for path in sorted((root / TOOLS_ROOT_REL_PATH).rglob('*.sh')):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, line in enumerate(text.splitlines(), 1):
            for match in TOOLS_ENV_INLINE_DEFAULT_PATTERN.finditer(line):
                key = match.group(1)
                if key not in env_keys:
                    continue
                issues.append(
                    'Tools env default must live in {0}, not inline in {1}:{2}: {3}'.format(
                        TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                        rel,
                        line_no,
                        key,
                    )
                )
    return issues


def _check_tools_python_env_defaults(root: Path) -> list:
    """Ensure tools Python entrypoints do not duplicate tracked env defaults inline."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        return issues

    env_keys = _parse_env_keys(env_example)
    for path in sorted((root / TOOLS_ROOT_REL_PATH).rglob('*.py')):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, line in enumerate(text.splitlines(), 1):
            key = _match_tools_python_env_default_key(line)
            if not key or key not in env_keys:
                continue
            issues.append(
                'Tools env default must live in {0}, not inline in {1}:{2}: {3}'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    rel,
                    line_no,
                    key,
                )
            )
    return issues


def _check_lineage_runtime_env_contract(root: Path) -> list:
    """Ensure Marquez runtime env aliases are mapped through the lineage compose service."""
    issues = []
    compose_path = root / LINEAGE_COMPOSE_REL_PATH
    config_path = root / LINEAGE_MARQUEZ_CONFIG_REL_PATH
    if not compose_path.is_file():
        issues.append(
            'Missing lineage compose file for runtime env contract: {0}'.format(
                LINEAGE_COMPOSE_REL_PATH.as_posix()
            )
        )
        return issues
    if not config_path.is_file():
        issues.append(
            'Missing lineage runtime config for env contract: {0}'.format(
                LINEAGE_MARQUEZ_CONFIG_REL_PATH.as_posix()
            )
        )
        return issues

    runtime_refs = _collect_env_refs_from_file(root, config_path)
    aliases = _collect_compose_service_env_aliases(
        root,
        compose_path,
        service_name=LINEAGE_MARQUEZ_RUNTIME_SERVICE,
        issues=issues,
    )
    for key in sorted(runtime_refs):
        if key in aliases:
            continue
        first_ref = runtime_refs[key][0]
        issues.append(
            'Lineage runtime env alias missing in {0}: {1} (referenced by {2})'.format(
                LINEAGE_COMPOSE_REL_PATH.as_posix(),
                key,
                first_ref,
            )
        )
    return issues


def _check_tools_env_local_pointer_contract(root: Path) -> list:
    """Ensure tool env-file pointer keys target the canonical local env path."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append('Missing tools env example: {0}'.format(TOOLS_ENV_EXAMPLE_PATH.as_posix()))
        return issues

    env_map = _parse_env_key_values(env_example)
    for key in TOOLS_ENV_LOCAL_POINTER_KEYS:
        value = env_map.get(key)
        if value is None:
            issues.append(
                'Tools env local pointer key missing in {0}: {1}'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    key,
                )
            )
            continue
        if value == TOOLS_ENV_LOCAL_REL:
            continue
        issues.append(
            'Tools env local pointer key must map to {0}: {1}={2}'.format(
                TOOLS_ENV_LOCAL_REL,
                key,
                value,
            )
        )
    return issues


def _check_tools_env_section_order(root: Path) -> list:
    """Ensure .env.tools.example keeps canonical section ordering for SSOT readability."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append('Missing tools env example: {0}'.format(TOOLS_ENV_EXAMPLE_PATH.as_posix()))
        return issues

    sections = _parse_env_section_titles(env_example)
    section_positions = {title: index for index, (title, _line_no) in enumerate(sections)}
    section_line_numbers = dict(sections)

    missing = [title for title in TOOLS_ENV_SECTION_ORDER if title not in section_positions]
    if missing:
        issues.append(
            'Tools env section missing in {0}: {1}'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                ', '.join(missing),
            )
        )

    previous: Optional[str] = None
    for title in TOOLS_ENV_SECTION_ORDER:
        if title not in section_positions:
            continue
        if previous is None:
            previous = title
            continue
        if section_positions[title] >= section_positions[previous]:
            previous = title
            continue
        issues.append(
            'Tools env section order mismatch in {0}: "{1}" appears before "{2}"'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                title,
                previous,
            )
        )
        break

    dag_positions = []
    for title in TOOLS_ENV_DAG_SECTION_ORDER:
        if title not in section_positions:
            dag_positions = []
            break
        dag_positions.append(section_positions[title])
    if dag_positions:
        ordered = sorted(dag_positions)
        dag_is_adjacent = ordered[-1] - ordered[0] + 1 == len(ordered)
        dag_is_ordered = dag_positions == ordered
        if not dag_is_ordered or not dag_is_adjacent:
            first_dag_line = section_line_numbers.get(TOOLS_ENV_DAG_SECTION_ORDER[0], 1)
            issues.append(
                'DAG scheduler sections must stay adjacent and in canonical order in {0}:{1} '
                '(Airflow -> Dagster -> Prefect -> DolphinScheduler)'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    first_dag_line,
                )
            )
    return issues


def _check_tools_env_mcp_template_contract(root: Path) -> list:
    """Ensure MCP template env placeholders map back to tools env SSOT or approved derivations."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append('Missing tools env example: {0}'.format(TOOLS_ENV_EXAMPLE_PATH.as_posix()))
        return issues

    env_keys = _parse_env_keys(env_example)
    template_dir = root / MCP_TEMPLATE_DIR
    if not template_dir.is_dir():
        issues.append('Missing MCP template directory: {0}'.format(MCP_TEMPLATE_DIR.as_posix()))
        return issues

    allowed_keys = set(MCP_TEMPLATE_SSOT_EXEMPT_KEYS)
    for path in sorted(template_dir.glob(MCP_TEMPLATE_GLOB)):
        for key, locations in _collect_env_refs_from_file(root, path).items():
            if key in env_keys or key in allowed_keys:
                continue
            issues.append(
                'MCP template env contract missing key in {0}: {1} (referenced by {2})'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    key,
                    locations[0],
                )
            )
    return issues


def _check_tools_env_mcp_memory_contract(root: Path) -> list:
    """Ensure SQLite-backed MCP memory defaults stay on one canonical path."""
    issues = []
    env_example = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append('Missing tools env example: {0}'.format(TOOLS_ENV_EXAMPLE_PATH.as_posix()))
        return issues

    env_map = _parse_env_key_values(env_example)
    memory_db_path = str(env_map.get('MEMORY_DB_PATH') or '').strip()
    database_url = str(env_map.get('DATABASE_URL') or '').strip()
    if not memory_db_path or not database_url:
        return issues
    if not database_url.startswith('sqlite:///'):
        return issues
    expected_path = _normalize_tools_env_path_value(memory_db_path)
    actual_path = _normalize_tools_env_path_value(database_url[len('sqlite:///') :])
    if expected_path == actual_path:
        return issues
    issues.append(
        'Tools env MCP memory contract mismatch in {0}: DATABASE_URL={1!r} must point to '
        'the same sqlite path as MEMORY_DB_PATH={2!r}'.format(
            TOOLS_ENV_EXAMPLE_PATH.as_posix(),
            database_url,
            memory_db_path,
        )
    )
    return issues


def _normalize_tools_env_path_value(value: str) -> str:
    """Normalize one repo-relative path-like env token for contract comparisons."""
    normalized = str(value or '').strip().replace('\\', '/')
    while normalized.startswith('./'):
        normalized = normalized[2:]
    return normalized


def _collect_tools_env_refs(root: Path) -> dict:
    """Return tools env placeholders used by governed tool configs with locations."""
    refs = {}
    for path in _iter_tools_env_contract_paths(root):
        for key, locations in _collect_env_refs_from_file(root, path).items():
            refs.setdefault(key, []).extend(locations)
    return refs


def _iter_tools_env_contract_paths(root: Path) -> list:
    """Return governed tool config files whose env keys must exist in tools env example."""
    paths = set(_iter_tools_compose_paths(root))
    for rel_path in TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS:
        path = root / rel_path
        if path.is_file():
            paths.add(path)
    return sorted(paths)


def _iter_tools_env_inline_default_paths(root: Path) -> list:
    """Return governed tool config files that must not inline env defaults."""
    paths = set(_iter_tools_compose_paths(root))
    for rel_path in TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS + TOOLS_ENV_INLINE_DEFAULT_DIRECT_REL_PATHS:
        path = root / rel_path
        if path.is_file():
            paths.add(path)
    return sorted(paths)


def _iter_tools_compose_paths(root: Path) -> list:
    """Return tools docker compose files governed by the tools env contract."""
    compose_root = root / TOOLS_COMPOSE_ROOT
    if not compose_root.is_dir():
        return []
    paths = []
    for glob in TOOLS_COMPOSE_GLOBS:
        for path in sorted(compose_root.rglob(glob)):
            if path.is_file():
                paths.append(path)
    return paths


def _collect_tools_env_inline_default_issues(root: Path, path: Path) -> list:
    """Return inline default duplication issues for one governed tool config file."""
    issues = []
    rel = path.relative_to(root).as_posix()
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    for line_no, line in enumerate(text.splitlines(), 1):
        for match in TOOLS_ENV_INLINE_DEFAULT_PATTERN.finditer(line):
            key = match.group(1)
            issues.append(
                'Tools env default must live in {0}, not inline in {1}:{2}: {3}'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    rel,
                    line_no,
                    key,
                )
            )
        for match in TOOLS_ENV_JINJA_ENV_VAR_DEFAULT_PATTERN.finditer(line):
            key = match.group(1)
            issues.append(
                'Tools env default must live in {0}, not inline in {1}:{2}: {3}'.format(
                    TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                    rel,
                    line_no,
                    key,
                )
            )
    return issues


def _check_integration_env_contract(root: Path) -> list:
    """Ensure integration compose env references are declared in integration env template."""
    issues = []
    env_example = root / INTEGRATION_ENV_EXAMPLE_PATH
    if not env_example.is_file():
        issues.append(
            'Missing integration env example: {0}'.format(INTEGRATION_ENV_EXAMPLE_PATH.as_posix())
        )
        return issues

    compose_path = root / INTEGRATION_COMPOSE_PATH
    if not compose_path.is_file():
        issues.append(
            'Missing integration compose file for env contract: {0}'.format(
                INTEGRATION_COMPOSE_PATH.as_posix()
            )
        )
        return issues

    env_keys = _parse_env_keys(env_example)
    compose_refs = _collect_env_refs_from_file(root, compose_path)
    for key in sorted(compose_refs):
        if key in env_keys:
            continue
        first_ref = compose_refs[key][0]
        issues.append(
            'Integration env contract missing key in {0}: '.format(
                INTEGRATION_ENV_EXAMPLE_PATH.as_posix()
            )
            + '{0} (referenced by {1})'.format(key, first_ref)
        )
    return issues


def _match_tools_python_env_default_key(line: str) -> str:
    """Return tracked env key when one Python line embeds an inline default."""
    for pattern in TOOLS_PYTHON_ENV_DEFAULT_PATTERNS:
        match = pattern.search(line)
        if match is not None:
            return str(match.group(1) or '').strip()
    return ''


def _check_shared_integration_env_alignment(root: Path) -> list:
    """Ensure shared integration keys stay aligned across tools and integration env templates."""
    issues = []
    integration_env = root / INTEGRATION_ENV_EXAMPLE_PATH
    tools_env = root / TOOLS_ENV_EXAMPLE_PATH
    if not integration_env.is_file() or not tools_env.is_file():
        return issues

    integration_values = _parse_env_key_values(integration_env)
    tools_values = _parse_env_key_values(tools_env)
    shared_keys = sorted(set(integration_values) & set(tools_values))
    for key in shared_keys:
        if key in INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS:
            continue
        integration_value = integration_values[key]
        tools_value = tools_values[key]
        if integration_value == tools_value:
            continue
        issues.append(
            'Shared integration env key mismatch between {0} and {1}: {2} '
            '(integration={3!r}, tools={4!r})'.format(
                INTEGRATION_ENV_EXAMPLE_PATH.as_posix(),
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                key,
                integration_value,
                tools_value,
            )
        )
    return issues


def _check_compose_published_host_ports(root: Path) -> list:
    """Ensure compose-published host ports are env-governed instead of numeric literals."""
    issues = []
    for path in _iter_tools_compose_paths(root):
        rel_path = path.relative_to(root)
        rel = rel_path.as_posix()
        env_path = (
            INTEGRATION_ENV_EXAMPLE_PATH
            if rel_path == INTEGRATION_COMPOSE_PATH
            else TOOLS_ENV_EXAMPLE_PATH
        )
        lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
        in_ports_block = False
        ports_indent = 0
        for line_no, line in enumerate(lines, 1):
            stripped = line.lstrip()
            indent = len(line) - len(stripped)
            if stripped == 'ports:':
                in_ports_block = True
                ports_indent = indent
                continue
            if (
                in_ports_block
                and stripped
                and not stripped.startswith('-')
                and indent <= ports_indent
            ):
                in_ports_block = False
            if not in_ports_block:
                continue
            match = COMPOSE_NUMERIC_HOST_PORT_PATTERN.match(stripped)
            if match is None:
                continue
            issues.append(
                'Compose published host port must be env-governed via {0}, not a numeric literal in '
                '{1}:{2}: {3}:{4}'.format(
                    env_path.as_posix(),
                    rel,
                    line_no,
                    match.group(1),
                    match.group(2),
                )
            )
    return issues


def _check_tools_env_endpoint_port_alignment(root: Path) -> list:
    """Ensure host-facing tool URLs stay aligned with their canonical port keys."""
    env_path = root / TOOLS_ENV_EXAMPLE_PATH
    return _check_env_endpoint_port_alignment(
        env_path=env_path,
        contracts=TOOLS_ENV_ENDPOINT_PORT_CONTRACTS,
        label=TOOLS_ENV_EXAMPLE_PATH.as_posix(),
        issue_prefix='Tools env endpoint contract mismatch',
    )


def _check_integration_env_endpoint_port_alignment(root: Path) -> list:
    """Ensure integration connection endpoints stay aligned with their canonical port keys."""
    env_path = root / INTEGRATION_ENV_EXAMPLE_PATH
    return _check_env_endpoint_port_alignment(
        env_path=env_path,
        contracts=INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS,
        label=INTEGRATION_ENV_EXAMPLE_PATH.as_posix(),
        issue_prefix='Integration env endpoint contract mismatch',
    )


def _check_tools_env_datahub_kafka_contract(root: Path) -> list:
    """Ensure DataHub Kafka env keys keep internal, broker, and host ports coherent."""
    issues = []
    env_path = root / TOOLS_ENV_EXAMPLE_PATH
    if not env_path.is_file():
        return issues
    values = _parse_env_key_values(env_path)
    contract = TOOLS_ENV_DATAHUB_KAFKA_CONTRACT
    internal_port_key = contract['internal_port_key']
    broker_port_key = contract['broker_port_key']
    host_port_key = contract['host_port_key']
    bootstrap_key = contract['bootstrap_key']
    listeners_key = contract['advertised_listeners_key']
    bootstrap_value = str(values.get(bootstrap_key) or '').strip()
    listeners_value = str(values.get(listeners_key) or '').strip()
    raw_internal_port = str(values.get(internal_port_key) or '').strip()
    raw_broker_port = str(values.get(broker_port_key) or '').strip()
    raw_host_port = str(values.get(host_port_key) or '').strip()
    if not bootstrap_value or not listeners_value:
        return issues
    try:
        internal_port = int(raw_internal_port)
        broker_port = int(raw_broker_port)
        host_port = int(raw_host_port)
    except ValueError:
        return issues
    bootstrap_endpoint = _extract_endpoint_host_port(bootstrap_value, endpoint_type='host_port')
    if bootstrap_endpoint is None:
        issues.append(
            'Tools env DataHub Kafka contract mismatch in {0}: could not parse {1}={2!r}'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                bootstrap_key,
                bootstrap_value,
            )
        )
        return issues
    bootstrap_host, bootstrap_port, _ = bootstrap_endpoint
    if bootstrap_host != contract['internal_host'] or bootstrap_port != internal_port:
        issues.append(
            'Tools env DataHub Kafka contract mismatch in {0}: {1} -> {2}:{3} '
            '(expected {4}:{5} from {6})'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                bootstrap_key,
                bootstrap_host,
                bootstrap_port,
                contract['internal_host'],
                internal_port,
                internal_port_key,
            )
        )
    listener_pairs = []
    for raw_listener in listeners_value.split(','):
        item = raw_listener.strip()
        if not item:
            continue
        if '://' not in item:
            continue
        _label, endpoint = item.split('://', 1)
        pair = _extract_endpoint_host_port(endpoint, endpoint_type='host_port')
        if pair is not None:
            listener_pairs.append(pair)
    expected_internal = (contract['internal_host'], internal_port)
    expected_external = (contract['external_host'], host_port)
    actual_pairs = {(host, port) for host, port, _ in listener_pairs}
    if expected_internal not in actual_pairs:
        issues.append(
            'Tools env DataHub Kafka contract mismatch in {0}: {1} must advertise {2}:{3} '
            'from {4}'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                listeners_key,
                contract['internal_host'],
                internal_port,
                internal_port_key,
            )
        )
    if expected_external not in actual_pairs:
        issues.append(
            'Tools env DataHub Kafka contract mismatch in {0}: {1} must advertise {2}:{3} '
            'from {4}'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                listeners_key,
                contract['external_host'],
                host_port,
                host_port_key,
            )
        )
    if broker_port == host_port:
        issues.append(
            'Tools env DataHub Kafka contract mismatch in {0}: {1} and {2} should represent '
            'distinct container-vs-host listener ports'.format(
                TOOLS_ENV_EXAMPLE_PATH.as_posix(),
                broker_port_key,
                host_port_key,
            )
        )
    return issues


def _collect_env_refs_from_file(root: Path, path: Path) -> dict:
    """Return env references from one file with repo-relative locations."""
    refs = {}
    rel = path.relative_to(root).as_posix()
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    for line_no, line in enumerate(text.splitlines(), 1):
        for match in TOOLS_COMPOSE_ENV_REF_PATTERN.finditer(line):
            key = match.group(1)
            refs.setdefault(key, []).append('{0}:{1}'.format(rel, line_no))
        for match in TOOLS_ENV_JINJA_ENV_VAR_PATTERN.finditer(line):
            key = match.group(1)
            refs.setdefault(key, []).append('{0}:{1}'.format(rel, line_no))
    return refs


def _collect_compose_service_env_aliases(
    root: Path,
    path: Path,
    *,
    service_name: str,
    issues: List[str],
) -> dict:
    """Return runtime env alias mappings for one compose service."""
    rel = path.relative_to(root).as_posix()
    try:
        import yaml  # type: ignore[import-untyped]

        payload = yaml.safe_load(read_text(path, encoding='utf-8-sig', errors='replace'))
    except Exception as exc:  # noqa: BLE001 - validation path
        issues.append('Failed to parse compose env aliases {0}: {1}'.format(rel, exc))
        return {}

    if not isinstance(payload, dict):
        issues.append('Invalid compose env aliases payload: {0}'.format(rel))
        return {}
    services = payload.get('services')
    if not isinstance(services, dict):
        issues.append('Compose services block missing for env alias contract: {0}'.format(rel))
        return {}
    service = services.get(service_name)
    if not isinstance(service, dict):
        issues.append(
            'Compose service missing for env alias contract in {0}: {1}'.format(rel, service_name)
        )
        return {}
    environment = service.get('environment')
    aliases = {}
    if isinstance(environment, dict):
        for runtime_key, raw_value in environment.items():
            if not isinstance(runtime_key, str) or not isinstance(raw_value, str):
                continue
            match = TOOLS_COMPOSE_ENV_REF_PATTERN.fullmatch(raw_value.strip())
            if match is not None:
                aliases[runtime_key] = match.group(1)
        return aliases
    if isinstance(environment, list):
        for raw_value in environment:
            if not isinstance(raw_value, str) or '=' not in raw_value:
                continue
            runtime_key, value = raw_value.split('=', 1)
            match = TOOLS_COMPOSE_ENV_REF_PATTERN.fullmatch(value.strip())
            if match is not None:
                aliases[runtime_key.strip()] = match.group(1)
        return aliases

    issues.append('Compose environment block missing for env alias contract: {0}'.format(rel))
    return aliases


def _parse_env_keys(path: Path) -> set:
    """Parse key names from a dotenv-like file."""
    return set(_parse_env_key_values(path))


def _parse_env_key_values(path: Path) -> dict:
    """Parse dotenv key/value pairs from one file."""
    values = {}
    text = read_text(path, encoding='utf-8-sig', errors='replace')
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        name = key.strip()
        if not name:
            continue
        values[name] = value.strip()
    return values


def _check_env_endpoint_port_alignment(
    *,
    env_path: Path,
    contracts: tuple,
    label: str,
    issue_prefix: str,
) -> list:
    """Ensure tracked endpoint values keep host/port/path aligned with canonical env keys."""
    issues = []
    if not env_path.is_file():
        return issues
    values = _parse_env_key_values(env_path)
    for contract in contracts:
        value_key = str(contract.get('value_key') or '').strip()
        port_key = str(contract.get('port_key') or '').strip()
        endpoint_type = str(contract.get('type') or '').strip()
        expected_host = str(contract.get('host') or '').strip()
        expected_path = contract.get('path')
        raw_value = str(values.get(value_key) or '').strip()
        raw_port = str(values.get(port_key) or '').strip()
        if not value_key or not port_key or not endpoint_type or not raw_value or not raw_port:
            continue
        try:
            expected_port = int(raw_port)
        except ValueError:
            issues.append(
                '{0} in {1}: {2} must be an integer-like port, got {3!r}'.format(
                    issue_prefix,
                    label,
                    port_key,
                    raw_port,
                )
            )
            continue
        endpoint = _extract_endpoint_host_port(raw_value, endpoint_type=endpoint_type)
        if endpoint is None:
            issues.append(
                '{0} in {1}: could not parse {2}={3!r}'.format(
                    issue_prefix,
                    label,
                    value_key,
                    raw_value,
                )
            )
            continue
        actual_host, actual_port, actual_path = endpoint
        expected_display = _format_expected_endpoint(
            host=expected_host or actual_host,
            port=expected_port,
            path=expected_path if isinstance(expected_path, str) else actual_path,
        )
        actual_display = _format_expected_endpoint(
            host=actual_host,
            port=actual_port,
            path=actual_path,
        )
        if expected_host and actual_host != expected_host:
            issues.append(
                '{0} in {1}: {2} -> {3} (expected host {4!r} from {5})'.format(
                    issue_prefix,
                    label,
                    value_key,
                    actual_display,
                    expected_host,
                    port_key,
                )
            )
            continue
        if actual_port != expected_port:
            issues.append(
                '{0} in {1}: {2} -> {3} (expected {4} from {5})'.format(
                    issue_prefix,
                    label,
                    value_key,
                    actual_display,
                    expected_display,
                    port_key,
                )
            )
            continue
        if isinstance(expected_path, str) and actual_path != expected_path:
            issues.append(
                '{0} in {1}: {2} -> {3} (expected path {4!r})'.format(
                    issue_prefix,
                    label,
                    value_key,
                    actual_display,
                    expected_path,
                )
            )
    return issues


def _extract_endpoint_host_port(
    value: str, *, endpoint_type: str
) -> Optional[Tuple[str, int, str]]:
    """Extract host/port/path from one governed endpoint string."""
    if endpoint_type == 'url':
        parsed = urlparse(value)
        if parsed.hostname is None or parsed.port is None:
            return None
        return (parsed.hostname, parsed.port, parsed.path or '')
    if endpoint_type == 'host_port':
        match = HOST_PORT_VALUE_PATTERN.fullmatch(value)
        if match is None:
            return None
        return (match.group(1), int(match.group(2)), '')
    if endpoint_type == 'mssql_dsn':
        match = MSSQL_DSN_SERVER_PATTERN.search(value)
        if match is None or match.group(2) is None:
            return None
        return (match.group(1), int(match.group(2)), '')
    return None


def _format_expected_endpoint(*, host: str, port: int, path: str) -> str:
    """Return a compact host/port/path string for endpoint contract messages."""
    suffix = path if path else ''
    return '{0}:{1}{2}'.format(host, port, suffix)


def _parse_env_section_titles(path: Path) -> list:
    """Parse section titles in '# ===' / '# Title' / '# ===' blocks."""
    titles = []
    lines = read_text(path, encoding='utf-8-sig', errors='replace').splitlines()
    line_count = len(lines)
    for index in range(line_count - 2):
        if not ENV_SECTION_SEPARATOR_RE.match(lines[index].strip()):
            continue
        title_match = ENV_SECTION_TITLE_RE.match(lines[index + 1].strip())
        if title_match is None:
            continue
        if not ENV_SECTION_SEPARATOR_RE.match(lines[index + 2].strip()):
            continue
        title = title_match.group(1).strip()
        if not title:
            continue
        titles.append((title, index + 2))
    return titles


def _is_git_tracked(root: Path, rel_path: Path) -> bool:
    """Return whether one repo-relative path is tracked by git."""
    rel = rel_path.as_posix()
    try:
        result = subprocess.run(
            ['git', 'ls-files', '--error-unmatch', rel],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


def _check_learning_automation_config(root: Path) -> list:
    """Validate unattended learning source/allowlist config under .config/tooling/automation."""
    issues = []
    config_path = root / LEARNING_CONFIG_PATH
    legacy_paths = [
        root / LEGACY_LEARNING_ALLOWLIST_PATH,
        root / LEGACY_LEARNING_SOURCES_PATH,
    ]
    for legacy_path in legacy_paths:
        if legacy_path.exists():
            issues.append(
                'Deprecated learning config path still exists: {0}'.format(
                    legacy_path.relative_to(root).as_posix()
                )
            )

    payload: dict = {}
    if not config_path.is_file():
        issues.append(f'Missing learning automation config: {LEARNING_CONFIG_PATH.as_posix()}')
        return issues
    try:
        payload = tomllib.loads(read_text(config_path, encoding='utf-8-sig', errors='replace'))
    except Exception as exc:
        issues.append(
            f'Failed to parse learning automation TOML {LEARNING_CONFIG_PATH.as_posix()}: {exc}'
        )
        return issues
    learning = payload.get('learning') if isinstance(payload, dict) else None
    if not isinstance(learning, dict):
        issues.append(
            'Learning automation config must define table [learning]: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )
        return issues

    raw_allowlist = learning.get('allowlist')
    if not isinstance(raw_allowlist, list):
        issues.append('learning.allowlist must be an array of domain strings')
        raw_allowlist = []

    allowlist: List[str] = []
    seen_allowlist = set()
    for item in raw_allowlist:
        if not isinstance(item, str):
            issues.append('learning.allowlist entries must be strings')
            continue
        token = item.strip().lstrip('\ufeff').lower()
        if not token:
            continue
        if token in seen_allowlist:
            issues.append(f'Duplicate learning allowlist entry: {token}')
            continue
        seen_allowlist.add(token)
        if '://' in token or '/' in token:
            issues.append(f'Invalid learning allowlist entry (must be bare domain): {token}')
            continue
        if _ALLOWLIST_DOMAIN_RE.match(token) is None:
            issues.append(f'Invalid learning allowlist domain token: {token}')
            continue
        allowlist.append(token)
    if not allowlist:
        issues.append(
            'Learning allowlist must contain at least one domain: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )

    raw_sources = learning.get('sources')
    if not isinstance(raw_sources, list):
        issues.append('learning.sources must be an array of URLs')
        return issues
    sources: List[str] = []
    seen_sources = set()
    for item in raw_sources:
        if not isinstance(item, str):
            issues.append('learning.sources entries must be strings')
            continue
        url = item.strip().lstrip('\ufeff')
        if not url:
            continue
        if url in seen_sources:
            issues.append(f'Duplicate learning source URL: {url}')
            continue
        seen_sources.add(url)
        sources.append(url)

    if not sources:
        issues.append(
            'Learning sources config must include at least one URL: {0}'.format(
                LEARNING_CONFIG_PATH.as_posix()
            )
        )
        return issues

    for url in sources:
        parsed = urlparse(url)
        if parsed.scheme not in {'http', 'https'}:
            issues.append(f'Learning source URL must use http/https: {url}')
            continue
        host = (parsed.netloc or '').lower().split(':', 1)[0]
        if not host:
            issues.append(f'Learning source URL missing host: {url}')
            continue
        if host in {'localhost', '127.0.0.1', '::1'}:
            issues.append(f'Learning source URL host must not be local-only: {url}')
            continue
        if _ALLOWLIST_DOMAIN_RE.match(host) is None:
            issues.append(f'Learning source host is not a valid domain: {url}')
            continue
        if allowlist and not _host_allowlisted(host, allowlist):
            issues.append(
                'Learning source host is not allowlisted in {0}: {1}'.format(
                    LEARNING_CONFIG_PATH.as_posix(),
                    url,
                )
            )
    return issues


def _check_agent_automation_config(root: Path) -> list:
    """Validate .config/tooling/agents/automation file formats."""
    issues = []
    config_dir = root / AGENT_AUTOMATION_DIR
    if not config_dir.exists():
        return issues

    for path in sorted(config_dir.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        if suffix == '.txt':
            issues.append(f'Deprecated text automation config path still exists: {rel}')
            continue
        if suffix and suffix in AGENT_AUTOMATION_ALLOWED_SUFFIXES:
            continue
        issues.append(
            'Unsupported automation config format under .config/tooling/agents/automation: {0}'.format(
                rel
            )
        )
    return issues


def _check_tooling_repo_registries(root: Path) -> list:
    """Validate tooling repo registries used by governance checks."""
    issues = []
    for rel_token, label in TOOLING_REPO_REQUIRED_FILES:
        rel_path = TOOLING_REPO_DIR / rel_token
        path = root / rel_path
        if not path.is_file():
            issues.append(f'Missing {label}: {rel_path.as_posix()}')
            continue
        try:
            payload = tomllib.loads(read_text(path, encoding='utf-8-sig', errors='replace'))
        except Exception as exc:
            issues.append(f'Failed to parse {label} {rel_path.as_posix()}: {exc}')
            continue
        if not isinstance(payload, dict):
            issues.append(f'Invalid {label} structure (expected TOML table): {rel_path.as_posix()}')
    return issues


def _host_allowlisted(host: str, allowlist: List[str]) -> bool:
    """Return True when host matches one allowlist domain or subdomain."""
    return any(host == entry or host.endswith('.' + entry) for entry in allowlist)


def _check_deprecated_ide_module(root: Path) -> list:
    """Check for deprecated IDE module templates."""
    if (root / DEPRECATED_IDE_MODULE).exists():
        return [
            'Deprecated PyCharm module template still exists: .config/ide/pycharm/di-effect.iml'
        ]
    return []


def _check_lint_baselines(root: Path) -> list:
    """Check that lint baselines live under rules/lint/baselines."""
    issues = []
    lint_dir = root / LINT_DIR
    if lint_dir.is_dir():
        for path in iter_paths_by_glob(lint_dir, [LINT_BASELINE_PATTERN]):
            rel_path = path.relative_to(root)
            issues.append(f'Lint baselines must live in rules/lint/baselines: {rel_path}')
    return issues


def _check_lint_layout(root: Path) -> list:
    """Check lint directory layout and required files."""
    issues = []
    lint_root = root / LINT_DIR
    if not lint_root.exists():
        issues.append('Missing lint config root: .config/lint')
        return issues

    issues.extend(_check_lint_root_entries(root, lint_root))
    issues.extend(_check_lint_required_files(root))
    issues.extend(_check_lint_forbidden_paths(root))
    issues.extend(_check_format_style_consistency(root))
    return issues


def _check_lint_root_entries(root: Path, lint_root: Path) -> list:
    """Check lint root entries against allowed lists."""
    issues = []
    for entry in lint_root.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            if entry.name not in LINT_ALLOWED_DIRS:
                issues.append(f'Unexpected lint subdirectory: {rel}')
                continue
            issues.extend(_check_lint_subdir(root, entry))
            continue
        if entry.is_file() and entry.name not in LINT_ALLOWED_FILES:
            issues.append(f'Unexpected lint file: {rel}')
    return issues


def _check_lint_subdir(root: Path, lint_dir: Path) -> list:
    """Check lint subdirectory contents against allowed lists."""
    issues = []
    allowed = set(LINT_ALLOWED_SUBDIR_FILES.get(lint_dir.name, ()))
    for entry in lint_dir.iterdir():
        rel = entry.relative_to(root).as_posix()
        if entry.is_dir():
            issues.append(f'Unexpected lint nested directory: {rel}')
            continue
        if entry.is_file() and entry.name not in allowed:
            issues.append(f'Unexpected lint file: {rel}')
    missing = sorted(name for name in allowed if not (lint_dir / name).exists())
    for name in missing:
        rel = (lint_dir / name).relative_to(root).as_posix()
        issues.append(f'Missing lint config: {rel}')
    return issues


def _check_lint_required_files(root: Path) -> list:
    """Check that required lint config files exist."""
    issues = []
    for rel_token in LINT_REQUIRED_FILES:
        rel_path = Path(rel_token)
        if not (root / rel_path).is_file():
            issues.append(f'Missing lint config: {rel_path.as_posix()}')
    return issues


def _check_lint_forbidden_paths(root: Path) -> list:
    """Check for deprecated lint config paths."""
    issues = []
    for rel_token in LINT_FORBIDDEN_PATHS:
        rel_path = Path(rel_token)
        if (root / rel_path).exists():
            issues.append(f'Deprecated lint path still exists: {rel_path.as_posix()}')
    return issues


def _scope_label(changed_paths: Optional[Set[str]]) -> str:
    """Return the human-facing scope label for this run."""
    if changed_paths is None:
        return CONFIG_LAYOUT_SCOPE_REPO
    return CONFIG_LAYOUT_SCOPE_MANIFEST


def _render_failure_report(*, issues: List[str], changed_paths: Optional[Set[str]]) -> str:
    """Render one structured config-layout failure report."""
    return render_report(
        CHECK_TITLE,
        [
            render_section(
                'Summary',
                rows=[
                    ('Status', 'failed'),
                    ('Scope', _scope_label(changed_paths)),
                    ('Issues', len(issues)),
                ],
            ),
            render_section('Issues', bullets=issues),
            render_section('Hint', bullets=CONFIG_LAYOUT_HINT_BULLETS),
        ],
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run config layout checks and report violations.

    Returns:
        int: Exit code.
    """
    root = repo_root()
    changed_paths = _resolve_changed_scope(root)
    config_scope = _scope_matches(
        changed_paths,
        exact=(ROOT_PRE_COMMIT.as_posix(),),
        prefixes=(CONFIG_ROOT.as_posix() + '/',),
    )
    runtime_env_scope = _scope_matches(
        changed_paths,
        prefixes=(RUNTIME_ENV_DIR.as_posix() + '/',),
    )
    tools_env_scope = _scope_matches(
        changed_paths,
        exact=(TOOLS_ENV_EXAMPLE_PATH.as_posix(),),
        prefixes=(TOOLS_COMPOSE_ROOT.as_posix() + '/',),
    )
    integration_env_scope = _scope_matches(
        changed_paths,
        exact=(INTEGRATION_ENV_EXAMPLE_PATH.as_posix(),),
        prefixes=(INTEGRATION_COMPOSE_PATH.parent.as_posix() + '/',),
    )
    lint_scope = _scope_matches(
        changed_paths,
        exact=(ROOT_PRE_COMMIT.as_posix(),),
        prefixes=(LINT_DIR.as_posix() + '/',),
    )
    learning_scope = _scope_matches(
        changed_paths,
        prefixes=(TOOLING_AUTOMATION_DIR.as_posix() + '/',),
    )
    agent_automation_scope = _scope_matches(
        changed_paths,
        prefixes=(AGENT_AUTOMATION_DIR.as_posix() + '/',),
    )
    tooling_repo_scope = _scope_matches(
        changed_paths,
        prefixes=(TOOLING_REPO_DIR.as_posix() + '/',),
    )
    runtime_literal_scope = _scope_has_python_targets(
        changed_paths,
        scan_dirs=RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS,
        allowed_files=RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES,
    )
    artifact_literal_scope = _scope_has_python_targets(
        changed_paths,
        scan_dirs=ARTIFACT_LITERAL_SCAN_DIRS,
        allowed_files=ARTIFACT_LITERAL_ALLOWED_FILES,
    )
    shared_integration_env_scope = tools_env_scope or integration_env_scope
    active_scopes = (
        config_scope,
        runtime_env_scope,
        tools_env_scope,
        integration_env_scope,
        lint_scope,
        learning_scope,
        agent_automation_scope,
        tooling_repo_scope,
        runtime_literal_scope,
        artifact_literal_scope,
    )
    if changed_paths is not None and not any(active_scopes):
        emit_check_skip(CHECK_TITLE, reason='no governed config or layout files in scope')
        return 0
    issues = []
    literal_issues_by_policy: Dict[str, List[str]] = {}
    if runtime_literal_scope or artifact_literal_scope:
        literal_policies = []
        if runtime_literal_scope:
            literal_policies.append(_runtime_env_literal_scan_policy())
        if artifact_literal_scope:
            literal_policies.extend(_artifact_literal_scan_policies())
        literal_issues_by_policy = _scan_python_literal_policies(
            root,
            policies=tuple(literal_policies),
        )
    if config_scope:
        issues.extend(_check_root_files(root))
        issues.extend(_check_config_root_entries(root))
        issues.extend(_check_deprecated_ide_module(root))
    if runtime_env_scope:
        issues.extend(_check_runtime_env(root))
    if runtime_literal_scope:
        issues.extend(literal_issues_by_policy.get(_RUNTIME_ENV_LITERAL_POLICY_KEY, ()))
    if artifact_literal_scope:
        for key in _ARTIFACT_LITERAL_POLICIES:
            issues.extend(literal_issues_by_policy.get(key, ()))
    if tools_env_scope:
        issues.extend(_check_tools_env_contract(root))
        issues.extend(_check_tools_env_mcp_template_contract(root))
        issues.extend(_check_tools_env_inline_defaults(root))
        issues.extend(_check_tools_shell_env_defaults(root))
        issues.extend(_check_tools_python_env_defaults(root))
        issues.extend(_check_compose_published_host_ports(root))
        issues.extend(_check_lineage_runtime_env_contract(root))
        issues.extend(_check_tools_env_local_pointer_contract(root))
        issues.extend(_check_tools_env_section_order(root))
        issues.extend(_check_tools_env_mcp_memory_contract(root))
        issues.extend(_check_tools_env_endpoint_port_alignment(root))
        issues.extend(_check_tools_env_datahub_kafka_contract(root))
    if integration_env_scope:
        issues.extend(_check_integration_env_contract(root))
        issues.extend(_check_integration_env_endpoint_port_alignment(root))
    if shared_integration_env_scope:
        issues.extend(_check_shared_integration_env_alignment(root))
    if learning_scope:
        issues.extend(_check_learning_automation_config(root))
    if agent_automation_scope:
        issues.extend(_check_agent_automation_config(root))
    if tooling_repo_scope:
        issues.extend(_check_tooling_repo_registries(root))
    if lint_scope:
        issues.extend(_check_lint_baselines(root))
        issues.extend(_check_lint_layout(root))

    if issues:
        emit_report(
            _render_failure_report(issues=issues, changed_paths=changed_paths),
            level='error',
        )
        return 1

    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
