"""Fail if repo config layout deviates from policy."""

# ============================================================================
# Imports
# ============================================================================

import csv
import os
import re
import subprocess
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple
from urllib.parse import urlparse

from di_effect_data.ir.constants import DEFAULT_IR_CAS_ROOT
from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.path_scan import iter_paths_by_glob
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.git.commands import git_changed_files
from di_effect_tooling.lint.paths import LINT_DIR
from di_effect_tooling.lint.paths import MARKDOWNLINT_CONFIG
from di_effect_tooling.lint.paths import MDFORMAT_CONFIG
from di_effect_tooling.repo.bootstrap import bootstrap_script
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
from di_effect_tooling.repo.collaboration_artifact_defaults import AGENTIC_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import COMPLIANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import HANDOFFS_ARTIFACTS_ROOT
from di_effect_tooling.repo.collaboration_artifact_defaults import MAINTENANCE_ARTIFACTS_ROOT
from di_effect_tooling.repo.completions_artifact_defaults import COMPLETIONS_ARTIFACTS_ROOT
from di_effect_tooling.repo.diagrams_artifact_defaults import DIAGRAMS_ARTIFACTS_ROOT
from di_effect_tooling.repo.docs_artifact_defaults import DOCS_ARTIFACTS_ROOT
from di_effect_tooling.repo.e2e_artifact_defaults import E2E_ARTIFACTS_ROOT
from di_effect_tooling.repo.env import INTEGRATION_ENV_EXAMPLE_REL
from di_effect_tooling.repo.env import INTEGRATION_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env import INTEGRATION_ENV_ENDPOINT_PORT_CONTRACTS
from di_effect_tooling.repo.env import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.repo.env import INTEGRATION_TOOLS_ENV_ALLOWED_DIFFERING_KEYS
from di_effect_tooling.repo.env import TOOLS_ENV_DATAHUB_KAFKA_CONTRACT
from di_effect_tooling.repo.env import TOOLS_ENV_DAG_SECTION_ORDER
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
TOOLS_ENV_JINJA_ENV_VAR_DEFAULT_PATTERN = re.compile(
    r'env_var\(\s*[\'"]([A-Z0-9_]+)[\'"]\s*,'
)
MCP_TEMPLATE_DIR = Path('packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp')
MCP_TEMPLATE_GLOB = 'mcp*.json'
MCP_TEMPLATE_STRUCTURAL_KEYS = frozenset(
    ('REPO_ROOT', 'MCP_PYTHON', 'PATHSEP', 'REPO_PYTHONPATH')
)
MCP_TEMPLATE_DERIVED_KEYS = frozenset(
    (
        'DI_EFFECT_IT_MYSQL_CONNECTION_STRING',
        'DI_EFFECT_IT_MSSQL_SERVER_NAME',
        'DI_EFFECT_IT_MSSQL_DATABASE_NAME',
        'DI_EFFECT_IT_MSSQL_SQL_AUTH_MODE',
        'DI_EFFECT_IT_MSSQL_USERNAME',
        'DI_EFFECT_IT_MSSQL_PASSWORD',
    )
)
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
    path
    for policy in _ARTIFACT_LITERAL_POLICIES.values()
    for path in policy['allowed_files']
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
                path.name.removesuffix(RUNTIME_ENV_EXAMPLE_SUFFIX) + RUNTIME_ENV_LOCAL_SUFFIX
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
                if ENV_DEMO_PASSWORD_URL_PATTERN.search(value) or ENV_DEMO_PASSWORD_DSN_PATTERN.search(
                    value
                ):
                    issues.append(
                        'Runtime env connection string must not embed demo password literals: '
                        '{0}:{1} ({2})'.format(rel_path.as_posix(), line_no, key)
                    )
    return issues


def _check_runtime_env_path_literals(root: Path) -> list:
    """Check that source code references runtime env paths via shared constants."""
    issues = []
    for scan_dir in RUNTIME_ENV_PATH_LITERAL_SCAN_DIRS:
        target_dir = root / scan_dir
        if not target_dir.is_dir():
            continue
        for path in sorted(target_dir.rglob('*.py')):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if rel_path in RUNTIME_ENV_PATH_LITERAL_ALLOWED_FILES:
                continue
            text = read_text(path, encoding='utf-8-sig', errors='replace')
            for line_no, line in enumerate(text.splitlines(), 1):
                for literal in RUNTIME_ENV_PATH_LITERALS:
                    if literal not in line:
                        continue
                    issues.append(
                        'Runtime env path literal should use di_effect_tooling.repo.env constants: '
                        + '{0}:{1} ({2})'.format(rel_path.as_posix(), line_no, literal)
                    )
    return issues


def _scan_python_literal_issues(
    root: Path,
    *,
    scan_dirs,
    allowed_files,
    literals,
    issue_builder: Callable[[Path, int, str], str],
) -> list:
    """Scan Python files and collect hard-coded literal issues."""
    issues = []
    for scan_dir in scan_dirs:
        target_dir = root / scan_dir
        if not target_dir.is_dir():
            continue
        for path in sorted(target_dir.rglob('*.py')):
            if not path.is_file():
                continue
            rel_path = path.relative_to(root)
            if rel_path in allowed_files:
                continue
            text = read_text(path, encoding='utf-8-sig', errors='replace')
            for line_no, line in enumerate(text.splitlines(), 1):
                matched_literal = ''
                for literal in literals:
                    if literal in line:
                        matched_literal = literal
                        break
                if not matched_literal:
                    continue
                issues.append(issue_builder(rel_path, line_no, matched_literal))
    return issues


def _artifact_literal_policy(key: str) -> dict:
    """Return one artifact literal policy by key."""
    return _ARTIFACT_LITERAL_POLICIES[key]


def _check_artifact_path_literals_from_policy(root: Path, *, key: str) -> list:
    """Check that source code references one artifact domain via shared constants."""
    policy = _artifact_literal_policy(key)
    literal_root = str(policy['literal']).rstrip('/')
    return _scan_python_literal_issues(
        root,
        scan_dirs=ARTIFACT_LITERAL_SCAN_DIRS,
        allowed_files=policy['allowed_files'],
        literals=(literal_root, literal_root + '/'),
        issue_builder=lambda rel_path, line_no, _literal: (
            '{0} artifact path literal should use {1} constants: '.format(
                policy['label'],
                policy['module'],
            )
            + '{0}:{1}'.format(rel_path.as_posix(), line_no)
        ),
    )


def _check_all_artifact_path_literals(root: Path) -> list:
    """Check all governed artifact domains for hard-coded source literals."""
    issues = []
    for key in _ARTIFACT_LITERAL_POLICIES:
        issues.extend(_check_artifact_path_literals_from_policy(root, key=key))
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

    allowed_keys = set(MCP_TEMPLATE_STRUCTURAL_KEYS)
    allowed_keys.update(MCP_TEMPLATE_DERIVED_KEYS)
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
    paths = {path for path in _iter_tools_compose_paths(root)}
    for rel_path in TOOLS_ENV_CONTRACT_DIRECT_REL_PATHS:
        path = root / rel_path
        if path.is_file():
            paths.add(path)
    return sorted(paths)


def _iter_tools_env_inline_default_paths(root: Path) -> list:
    """Return governed tool config files that must not inline env defaults."""
    paths = {path for path in _iter_tools_compose_paths(root)}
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
            if in_ports_block and stripped and not stripped.startswith('-') and indent <= ports_indent:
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


def _extract_endpoint_host_port(value: str, *, endpoint_type: str) -> Optional[Tuple[str, int, str]]:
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
            capture_output=True,
            text=True,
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
        payload = tomllib.loads(read_text(config_path, encoding='utf-8', errors='replace'))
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
            payload = tomllib.loads(read_text(path, encoding='utf-8', errors='replace'))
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


def _check_format_style_consistency(root: Path) -> list:
    """Check style profile consistency across formatter configs."""
    issues = []
    style_path = root / LINT_DIR / 'toml' / 'format-style.toml'
    taplo_path = root / LINT_DIR / 'toml' / 'taplo.toml'
    pre_commit_path = root / ROOT_PRE_COMMIT

    style_payload = _load_toml_payload(style_path, issues, label='format style profile')
    taplo_payload = _load_toml_payload(taplo_path, issues, label='taplo config')
    if style_payload is None or taplo_payload is None:
        return issues

    style_global = _table(style_payload, 'global')
    style_principles = _table(style_payload, 'principles')
    style_toml = _table(style_payload, 'toml')
    style_json = _table(style_payload, 'json')
    style_yaml = _table(style_payload, 'yaml')
    style_markdown = _table(style_payload, 'markdown')
    taplo_formatting = _table(taplo_payload, 'formatting')

    mdformat_path = root / MDFORMAT_CONFIG
    mdformat_payload = _load_toml_payload(mdformat_path, issues, label='mdformat config')

    markdownlint_path = root / MARKDOWNLINT_CONFIG
    markdownlint_payload = _load_yaml_payload(
        markdownlint_path,
        issues,
        label='markdownlint config',
    )

    yamllint_path = root / LINT_DIR / 'yaml' / 'yamllint.yaml'
    yamllint_payload = _load_yaml_payload(
        yamllint_path,
        issues,
        label='yamllint config',
    )

    style_column = _int_value(style_global, 'column_width')
    taplo_column = _int_value(taplo_formatting, 'column_width')
    if style_column is not None and taplo_column is not None and style_column != taplo_column:
        issues.append(
            'taplo column_width must match .config/lint/toml/format-style.toml [global.column_width]'
        )

    style_indent = _int_value(style_global, 'indent')
    taplo_indent = _indent_size(_str_value(taplo_formatting, 'indent_string'))
    if style_indent is not None and taplo_indent is not None and style_indent != taplo_indent:
        issues.append(
            'taplo indent_string width must match .config/lint/toml/format-style.toml [global.indent]'
        )

    _check_bool_match(
        issues,
        style_toml,
        'reorder_keys',
        taplo_formatting,
        'reorder_keys',
        'taplo reorder_keys',
    )
    _check_bool_match(
        issues,
        style_toml,
        'align_entries',
        taplo_formatting,
        'align_entries',
        'taplo align_entries',
    )
    _check_bool_match(
        issues,
        style_toml,
        'trailing_comma',
        taplo_formatting,
        'trailing_comma',
        'taplo trailing_comma',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_trailing_comma',
        taplo_formatting,
        'array_trailing_comma',
        'taplo array_trailing_comma',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_expand',
        taplo_formatting,
        'array_auto_expand',
        'taplo array_auto_expand',
    )
    _check_bool_match(
        issues,
        style_toml,
        'array_auto_collapse',
        taplo_formatting,
        'array_auto_collapse',
        'taplo array_auto_collapse',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_arrays',
        taplo_formatting,
        'compact_arrays',
        'taplo compact_arrays',
    )
    _check_bool_match(
        issues,
        style_toml,
        'compact_inline_tables',
        taplo_formatting,
        'compact_inline_tables',
        'taplo compact_inline_tables',
    )
    _check_bool_match(
        issues,
        style_toml,
        'inline_table_expand',
        taplo_formatting,
        'inline_table_expand',
        'taplo inline_table_expand',
    )
    _check_int_match(
        issues,
        style_toml,
        'allowed_blank_lines',
        taplo_formatting,
        'allowed_blank_lines',
        'taplo allowed_blank_lines',
    )
    _check_bool_match(
        issues,
        style_global,
        'final_newline',
        taplo_formatting,
        'trailing_newline',
        'taplo trailing_newline',
    )
    _check_taplo_newline_mode(issues, style_global, taplo_formatting)
    _check_principle_consistency(
        issues,
        style_principles=style_principles,
        style_global=style_global,
        style_toml=style_toml,
        style_json=style_json,
        style_yaml=style_yaml,
        style_markdown=style_markdown,
    )
    _check_lint_toml_inline_arrays(issues, root, style_toml)
    _check_markdown_style_consistency(issues, style_global, style_markdown, mdformat_payload)
    _check_markdownlint_style_consistency(issues, style_markdown, markdownlint_payload)
    _check_yamllint_style_consistency(issues, style_yaml, yamllint_payload)

    if not pre_commit_path.exists():
        return issues
    pre_commit_text = read_text(pre_commit_path, encoding='utf-8')
    pre_commit_hooks = _collect_pre_commit_hooks(pre_commit_text)
    _check_pre_commit_json_style(issues, style_json, pre_commit_hooks)
    _check_pre_commit_yaml_style(issues, style_yaml, pre_commit_hooks)
    _check_pre_commit_line_endings(issues, style_global, pre_commit_hooks)
    _check_pre_commit_final_newline(issues, style_global, pre_commit_hooks)
    return issues


def _load_toml_payload(path: Path, issues: list, *, label: str):
    """Load TOML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        return tomllib.loads(read_text(path, encoding='utf-8'))
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None


def _load_yaml_payload(path: Path, issues: list, *, label: str):
    """Load YAML payload and collect parse issues."""
    if not path.exists():
        issues.append(f'Missing {label}: {path.as_posix()}')
        return None
    try:
        import yaml  # type: ignore[import-untyped]

        payload = yaml.safe_load(read_text(path, encoding='utf-8'))
    except Exception:  # noqa: BLE001 - validation path
        issues.append(f'Failed to parse {label}: {path.as_posix()}')
        return None
    if payload is None:
        return {}
    if isinstance(payload, dict):
        return payload
    issues.append(f'Invalid {label}: {path.as_posix()}')
    return None


def _table(payload: object, key: str) -> dict:
    """Return table payload when present."""
    if isinstance(payload, dict):
        table = payload.get(key)
        if isinstance(table, dict):
            return table
    return {}


def _int_value(payload: dict, key: str):
    """Return integer value when present and valid."""
    value = payload.get(key)
    if isinstance(value, int):
        return value
    return None


def _str_value(payload: dict, key: str):
    """Return string value when present and valid."""
    value = payload.get(key)
    if isinstance(value, str):
        return value
    return None


def _bool_value(payload: dict, key: str):
    """Return boolean value when present and valid."""
    value = payload.get(key)
    if isinstance(value, bool):
        return value
    return None


def _indent_size(value: object):
    """Return indent width from indent string."""
    if not isinstance(value, str):
        return None
    if value and all(ch == ' ' for ch in value):
        return len(value)
    return None


def _check_bool_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check boolean value equality between style and target tables."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_bool_value,
        reference_key=left_key,
    )


def _check_int_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
) -> None:
    """Check integer value equality between style and target tables."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_int_value,
        reference_key=left_key,
    )


def _check_str_match(
    issues: list,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    *,
    section: str = 'toml',
) -> None:
    """Check string value equality between style and target tables."""
    _check_scalar_match(
        issues,
        left=left,
        left_key=left_key,
        right=right,
        right_key=right_key,
        label=label,
        value_extractor=_str_value,
        reference_key=f'{section}.{left_key}',
    )


def _check_scalar_match(
    issues: list,
    *,
    left: dict,
    left_key: str,
    right: dict,
    right_key: str,
    label: str,
    value_extractor: Callable[[dict, str], object],
    reference_key: str,
) -> None:
    """Check scalar equality between style and target tables."""
    left_value = value_extractor(left, left_key)
    right_value = value_extractor(right, right_key)
    if left_value is None or right_value is None:
        return
    if left_value != right_value:
        issues.append(f'{label} must match .config/lint/toml/format-style.toml [{reference_key}]')


def _check_taplo_newline_mode(issues: list, style_global: dict, taplo_formatting: dict) -> None:
    """Check taplo newline mode against format-style newline policy."""
    newline = _str_value(style_global, 'newline')
    taplo_crlf = _bool_value(taplo_formatting, 'crlf')
    if newline is None or taplo_crlf is None:
        return
    expected_crlf = newline.lower() == 'crlf'
    if taplo_crlf != expected_crlf:
        issues.append('taplo crlf must match .config/lint/toml/format-style.toml [global.newline]')


def _check_principle_consistency(
    issues: list,
    *,
    style_principles: dict,
    style_global: dict,
    style_toml: dict,
    style_json: dict,
    style_yaml: dict,
    style_markdown: dict,
) -> None:
    """Validate abstract style principles against concrete style settings."""
    if _bool_value(style_principles, 'tiered_line_width'):
        markdown_width = _int_value(style_markdown, 'line_length')
        global_width = _int_value(style_global, 'column_width')
        yaml_width = _int_value(style_yaml, 'line_length')
        if (
            markdown_width is not None
            and global_width is not None
            and yaml_width is not None
            and not (markdown_width <= global_width <= yaml_width)
        ):
            issues.append(
                'principles.tiered_line_width requires markdown.line_length <= global.column_width <= yaml.line_length'
            )

    if _bool_value(style_principles, 'stable_order'):
        if _bool_value(style_toml, 'reorder_keys') is True:
            issues.append('principles.stable_order requires toml.reorder_keys = false')
        if _bool_value(style_json, 'sort_keys') is True:
            issues.append('principles.stable_order requires json.sort_keys = false')

    if _bool_value(style_principles, 'multiline_structures'):
        if _bool_value(style_toml, 'array_auto_collapse') is not False:
            issues.append(
                'principles.multiline_structures requires toml.array_auto_collapse = false'
            )
        min_items = _int_value(style_toml, 'multiline_arrays_min_items')
        if min_items is not None and min_items < 2:
            issues.append(
                'principles.multiline_structures requires toml.multiline_arrays_min_items >= 2'
            )

    if _bool_value(style_principles, 'deterministic_lists'):
        if _str_value(style_markdown, 'ordered_list_style') != 'one':
            issues.append(
                'principles.deterministic_lists requires markdown.ordered_list_style = "one"'
            )
        if _str_value(style_markdown, 'unordered_list_style') != 'dash':
            issues.append(
                'principles.deterministic_lists requires markdown.unordered_list_style = "dash"'
            )

    if _bool_value(style_principles, 'low_noise_whitespace'):
        blank_lines = _int_value(style_toml, 'allowed_blank_lines')
        if blank_lines is not None and blank_lines > 1:
            issues.append('principles.low_noise_whitespace requires toml.allowed_blank_lines <= 1')
        if _bool_value(style_global, 'final_newline') is not True:
            issues.append('principles.low_noise_whitespace requires global.final_newline = true')


def _check_lint_toml_inline_arrays(issues: list, root: Path, style_toml: dict) -> None:
    """Require multi-item inline arrays to use multiline form in lint TOML configs."""
    min_items = _int_value(style_toml, 'multiline_arrays_min_items')
    if min_items is None or min_items < 2:
        return

    lint_root = root / LINT_DIR
    if not lint_root.exists():
        return

    for path in sorted(lint_root.rglob('*.toml')):
        rel = path.relative_to(root)
        text = read_text(path, encoding='utf-8-sig', errors='replace')
        for line_no, line in enumerate(text.splitlines(), 1):
            if _line_has_multi_item_inline_array(line, min_items):
                issues.append(
                    f'{rel.as_posix()}:{line_no} inline arrays with >= {min_items} items must be multiline'
                )


def _line_has_multi_item_inline_array(line: str, min_items: int) -> bool:
    """Return whether a TOML assignment line has an inline array with >= min_items."""
    content = _extract_inline_array_content(line)
    if content is None:
        return False
    return len(_split_toml_array_items(content)) >= min_items


def _extract_inline_array_content(line: str) -> Optional[str]:
    """Return inline array content for assignment lines, otherwise None."""
    source = _strip_toml_comment(line)
    assign_index = _find_unquoted_char(source, '=')
    if assign_index < 0:
        return None
    rhs = source[assign_index + 1 :].strip()
    if not rhs.startswith('['):
        return None

    end_index = _find_matching_bracket(rhs, 0)
    if end_index <= 0:
        return None

    trailing = rhs[end_index + 1 :].strip()
    if trailing:
        return None
    return rhs[1:end_index]


def _find_unquoted_char(text: str, token: str) -> int:
    """Return first unquoted token index in text, or -1 when missing."""
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(text):
        if quote is None:
            if ch in {'"', "'"}:
                quote = ch
                continue
            if ch == token:
                return idx
            continue

        if quote == '"' and ch == '\\' and not escape:
            escape = True
            continue
        if ch == quote and (quote != '"' or not escape):
            quote = None
        escape = False
    return -1


def _find_matching_bracket(text: str, start: int) -> int:
    """Return index of matching bracket for text[start] == '['; else -1."""
    quote: Optional[str] = None
    escape = False
    depth = 0
    for idx in range(start, len(text)):
        ch = text[idx]
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '[':
            depth += 1
            continue
        if ch == ']':
            depth -= 1
            if depth == 0:
                return idx
            continue
    return -1


def _strip_toml_comment(line: str) -> str:
    """Strip TOML comment marker (#) unless inside a quoted string."""
    quote: Optional[str] = None
    escape = False
    for idx, ch in enumerate(line):
        if quote is not None:
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            continue
        if ch == '#':
            return line[:idx]
    return line


def _split_toml_array_items(content: str) -> List[str]:
    """Split a TOML array content string into top-level items."""
    items: List[str] = []
    chunk: List[str] = []
    quote: Optional[str] = None
    escape = False
    square_depth = 0
    curly_depth = 0
    paren_depth = 0

    for ch in content:
        if quote is not None:
            chunk.append(ch)
            if quote == '"' and ch == '\\' and not escape:
                escape = True
                continue
            if ch == quote and (quote != '"' or not escape):
                quote = None
            escape = False
            continue

        if ch in {'"', "'"}:
            quote = ch
            chunk.append(ch)
            continue
        if ch == '[':
            square_depth += 1
            chunk.append(ch)
            continue
        if ch == ']':
            square_depth = max(0, square_depth - 1)
            chunk.append(ch)
            continue
        if ch == '{':
            curly_depth += 1
            chunk.append(ch)
            continue
        if ch == '}':
            curly_depth = max(0, curly_depth - 1)
            chunk.append(ch)
            continue
        if ch == '(':
            paren_depth += 1
            chunk.append(ch)
            continue
        if ch == ')':
            paren_depth = max(0, paren_depth - 1)
            chunk.append(ch)
            continue
        if ch == ',' and square_depth == 0 and curly_depth == 0 and paren_depth == 0:
            value = ''.join(chunk).strip()
            if value:
                items.append(value)
            chunk = []
            continue
        chunk.append(ch)

    value = ''.join(chunk).strip()
    if value:
        items.append(value)
    return items


def _rule_table(payload: object, rule_key: str) -> dict:
    """Return markdownlint rule table from config payload."""
    config = _table(payload, 'config')
    return _table(config, rule_key)


def _check_markdown_style_consistency(
    issues: list,
    style_global: dict,
    style_markdown: dict,
    mdformat_payload: object,
) -> None:
    """Check mdformat config against markdown and global style profile."""
    if not isinstance(mdformat_payload, dict):
        return

    style_line = _int_value(style_markdown, 'line_length')
    md_wrap = _int_value(mdformat_payload, 'wrap')
    if style_line is not None and md_wrap is not None and style_line != md_wrap:
        issues.append(
            'mdformat wrap must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_newline = _str_value(style_global, 'newline')
    md_newline = _str_value(mdformat_payload, 'end_of_line')
    if style_newline is not None and md_newline is not None and style_newline != md_newline:
        issues.append(
            'mdformat end_of_line must match .config/lint/toml/format-style.toml [global.newline]'
        )

    ordered_style = _str_value(style_markdown, 'ordered_list_style')
    md_number = _bool_value(mdformat_payload, 'number')
    if ordered_style == 'one' and md_number is not None and not md_number:
        issues.append('mdformat number must be true when markdown.ordered_list_style is "one"')


def _check_markdownlint_style_consistency(
    issues: list,
    style_markdown: dict,
    markdownlint_payload: object,
) -> None:
    """Check markdownlint rules against markdown style profile."""
    if not isinstance(markdownlint_payload, dict):
        return

    line_rule = _rule_table(markdownlint_payload, 'MD013')
    list_indent_rule = _rule_table(markdownlint_payload, 'MD007')
    ordered_rule = _rule_table(markdownlint_payload, 'MD029')
    unordered_rule = _rule_table(markdownlint_payload, 'MD004')
    heading_rule = _rule_table(markdownlint_payload, 'MD003')
    thematic_rule = _rule_table(markdownlint_payload, 'MD035')
    em_open_rule = _rule_table(markdownlint_payload, 'MD049')
    em_close_rule = _rule_table(markdownlint_payload, 'MD050')

    style_line = _int_value(style_markdown, 'line_length')
    rule_line = _int_value(line_rule, 'line_length')
    if style_line is not None and rule_line is not None and style_line != rule_line:
        issues.append(
            'markdownlint MD013.line_length must match .config/lint/toml/format-style.toml [markdown.line_length]'
        )

    style_indent = _int_value(style_markdown, 'list_indent')
    rule_indent = _int_value(list_indent_rule, 'indent')
    if style_indent is not None and rule_indent is not None and style_indent != rule_indent:
        issues.append(
            'markdownlint MD007.indent must match .config/lint/toml/format-style.toml [markdown.list_indent]'
        )

    _check_str_match(
        issues,
        style_markdown,
        'ordered_list_style',
        ordered_rule,
        'style',
        'markdownlint MD029.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'unordered_list_style',
        unordered_rule,
        'style',
        'markdownlint MD004.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'heading_style',
        heading_rule,
        'style',
        'markdownlint MD003.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'thematic_break',
        thematic_rule,
        'style',
        'markdownlint MD035.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_open_rule,
        'style',
        'markdownlint MD049.style',
        section='markdown',
    )
    _check_str_match(
        issues,
        style_markdown,
        'emphasis_marker',
        em_close_rule,
        'style',
        'markdownlint MD050.style',
        section='markdown',
    )


def _check_yamllint_style_consistency(
    issues: list,
    style_yaml: dict,
    yamllint_payload: object,
) -> None:
    """Check yamllint rules against yaml style profile."""
    if not isinstance(yamllint_payload, dict):
        return

    rules = _table(yamllint_payload, 'rules')
    line_length = _table(rules, 'line-length')
    indentation = _table(rules, 'indentation')

    _check_int_match(
        issues,
        style_yaml,
        'line_length',
        line_length,
        'max',
        'yamllint line-length.max',
    )
    _check_str_match(
        issues,
        style_yaml,
        'indent_sequences',
        indentation,
        'indent-sequences',
        'yamllint indentation.indent-sequences',
        section='yaml',
    )


def _collect_pre_commit_hooks(content: str) -> dict:
    """Return pre-commit hook payloads keyed by hook id."""
    hooks = {}
    lines = content.splitlines()
    current_hook = None
    line_count = len(lines)
    index = 0
    while index < line_count:
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith('- id: '):
            current_hook = stripped[6:].strip()
            hooks.setdefault(current_hook, {})
            index += 1
            continue
        if current_hook is None or not stripped.startswith('args:'):
            index += 1
            continue

        payload = hooks.setdefault(current_hook, {})
        args_text = stripped[5:].strip()
        if args_text:
            payload['args'] = _parse_inline_list(args_text)
            index += 1
            continue

        args = []
        args_indent = len(line) - len(line.lstrip(' '))
        index += 1
        while index < line_count:
            next_line = lines[index]
            next_stripped = next_line.strip()
            if not next_stripped:
                index += 1
                continue
            next_indent = len(next_line) - len(next_line.lstrip(' '))
            if next_indent <= args_indent:
                break
            if next_stripped.startswith('- '):
                token = next_stripped[2:].strip().strip('"').strip("'")
                args.append(token)
                index += 1
                continue
            break
        payload['args'] = args
    return hooks


def _parse_inline_list(value: str) -> list:
    """Parse an inline YAML list value into items."""
    text = value.strip()
    if not text.startswith('[') or not text.endswith(']'):
        return []
    inner = text[1:-1].strip()
    if not inner:
        return []
    try:
        row = next(csv.reader([inner], skipinitialspace=True))
    except Exception:  # noqa: BLE001 - validation helper
        return []
    return [item.strip() for item in row if item.strip()]


def _hook_args(hooks: dict, hook_id: str):
    """Return args list for hook id."""
    payload = hooks.get(hook_id)
    if not isinstance(payload, dict):
        return None
    args = payload.get('args')
    if not isinstance(args, list):
        return None
    return [str(item) for item in args]


def _arg_has_value(args: list, flag: str, expected: str) -> bool:
    """Return whether args contain flag with expected value."""
    pair = '{0}={1}'.format(flag, expected)
    for idx, arg in enumerate(args):
        if arg == pair:
            return True
        if arg == flag and idx + 1 < len(args) and args[idx + 1] == expected:
            return True
    return False


def _check_pre_commit_json_style(issues: list, style_json: dict, hooks: dict) -> None:
    """Check JSON formatter args in pre-commit config."""
    hook_id = 'pretty-format-json'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_pre_commit_indent_flag(issues, style_json, args, hook_id)
    sort_keys = _bool_value(style_json, 'sort_keys')
    if sort_keys is False and '--no-sort-keys' not in args:
        issues.append('pretty-format-json must disable key sorting per format-style.toml')


def _check_pre_commit_yaml_style(issues: list, style_yaml: dict, hooks: dict) -> None:
    """Check YAML formatter args in pre-commit config."""
    hook_id = 'pretty-format-yaml'
    args = _required_hook_args(issues, hooks, hook_id)
    if args is None:
        return
    _check_pre_commit_indent_flag(issues, style_yaml, args, hook_id)
    preserve_quotes = _bool_value(style_yaml, 'preserve_quotes')
    if preserve_quotes and '--preserve-quotes' not in args:
        issues.append('pretty-format-yaml must preserve quotes per format-style.toml')


def _check_pre_commit_line_endings(issues: list, style_global: dict, hooks: dict) -> None:
    """Check line-ending fixer args in pre-commit config."""
    args = _required_hook_args(issues, hooks, 'mixed-line-ending')
    if args is None:
        return
    newline = _str_value(style_global, 'newline')
    if newline == 'lf' and not _arg_has_value(args, '--fix', 'lf'):
        issues.append('mixed-line-ending hook must enforce LF per format-style.toml')


def _required_hook_args(issues: list, hooks: dict, hook_id: str):
    """Return hook args and report missing hook with a consistent message."""
    args = _hook_args(hooks, hook_id)
    if args is not None:
        return args
    issues.append(f'Missing pre-commit hook: {hook_id}')
    return None


def _check_pre_commit_indent_flag(
    issues: list,
    style_payload: dict,
    args: list,
    hook_id: str,
) -> None:
    """Check pre-commit formatter indent argument against style profile."""
    indent = _int_value(style_payload, 'indent')
    if indent is None or _arg_has_value(args, '--indent', str(indent)):
        return
    issues.append(f'{hook_id} indent must match .config/lint/toml/format-style.toml')


def _check_pre_commit_final_newline(issues: list, style_global: dict, hooks: dict) -> None:
    """Check final newline policy in pre-commit config."""
    if _bool_value(style_global, 'final_newline') and 'end-of-file-fixer' not in hooks:
        issues.append('end-of-file-fixer hook must enforce final_newline per format-style.toml')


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
    issues = []
    if config_scope:
        issues.extend(_check_root_files(root))
        issues.extend(_check_config_root_entries(root))
        issues.extend(_check_deprecated_ide_module(root))
    if runtime_env_scope:
        issues.extend(_check_runtime_env(root))
    if runtime_literal_scope:
        issues.extend(_check_runtime_env_path_literals(root))
    if artifact_literal_scope:
        issues.extend(_check_all_artifact_path_literals(root))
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
        emit_line('Config layout violations detected:')
        for issue in issues:
            emit_line(f'- {issue}')
        emit_line(
            'Keep runtime templates in .config/env, tooling envs in .config/tooling, and lint configs under'
            ' .config/lint/{python,markdown,prose} with the approved filenames; learning automation config'
            ' must stay in .config/tooling/automation, agent automation config must avoid .txt, and'
            ' tools/integration compose variables must map to their .config/env templates, with canonical'
            ' tools env section order and local-env pointer keys preserved, shared integration env keys'
            ' aligned between tools/integration templates except documented network-address variants, tool env defaults defined only'
            ' in the tracked tools env example (including tool shell launchers), compose-published host ports env-governed,'
            ' host-facing endpoint URLs/DSNs aligned with their canonical port keys, DataHub Kafka internal/broker/host ports coherent, and lineage runtime env aliases mapped through'
            ' tools/lineage/docker-compose.marquez.yml. Use shared defaults modules for governed'
            ' artifact/tool-stack paths instead of hard-coded literals.'
        )
        return 1

    emit_line('Config layout check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
