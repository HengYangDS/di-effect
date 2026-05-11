"""AI-signature residue cache inputs.

Responsibility: resolve tracked text inputs and cache fingerprints for AI-signature residue
checks without importing the CLI surface.
Usage: import from the CLI check and policy runtime preflight.
Boundary: tracked-file scope and fingerprinting only; text pattern matching stays in the CLI.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_core.runtime.fingerprints.content import digest_tokens
from di_effect_stdlib.io.paths import existing_files
from di_effect_tooling.lint.text_suffixes import TEXT_SUFFIXES
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.policy.contracts.fingerprint import compute_path_fingerprint

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_AI_SIGNATURE_RESIDUE_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_AI_SIGNATURE_RESIDUE_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'ai_signature_residue.full'
DEFAULT_CACHE_PATH = Path('var/cache/repo/ai_signature_residue.json')
EXCLUDED_PATHS = {
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/ai_signature_residue.py',
    'tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/language/test_ai_signature_residue.py',
}
ALWAYS_SCAN_FILENAMES = {
    '.aiignore',
    '.gitattributes',
    '.gitignore',
    '.gitmodules',
    'AGENTS.md',
    'Dockerfile',
    'LICENSE',
    'NOTICE.md',
    'README.md',
    'justfile',
}
_CLI_ENTRYPOINT_PATH = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/'
    'governance/language/ai_signature_residue.py'
)

# ============================================================================
# Public API
# ============================================================================


def tracked_paths(root: Path) -> List[str]:
    """Return tracked repository paths considered by the AI-signature check."""
    result = run_command(
        ['git', 'ls-files', '-z'],
        cwd=root,
        check=False,
        capture_output=True,
    )
    if int(command_exit_code(result)) != 0:
        return []
    raw = str(result.stdout or '')
    items = [token.strip().replace('\\', '/') for token in raw.split('\x00')]
    existing: List[str] = []
    for item in items:
        if not item:
            continue
        if not (root / item).exists():
            continue
        existing.append(item)
    return existing


def should_scan_path(path: str) -> bool:
    """Return whether one tracked path is a governed AI-signature scan input."""
    normalized = str(path or '').strip().replace('\\', '/')
    if not normalized or normalized in EXCLUDED_PATHS:
        return False
    name = Path(normalized).name
    if name in ALWAYS_SCAN_FILENAMES:
        return True
    return Path(normalized).suffix.lower() in TEXT_SUFFIXES


def compute_ai_signature_residue_fingerprint(root: Path) -> Optional[str]:
    """Return a fingerprint for full-scope AI-signature residue inputs."""
    scan_paths = [root / rel for rel in tracked_paths(root) if should_scan_path(rel)]
    scope_fingerprint = compute_path_fingerprint(
        existing_files((*scan_paths, root / _CLI_ENTRYPOINT_PATH, Path(__file__)))
    )
    if not scope_fingerprint:
        return None
    return digest_tokens(('ai_signature_residue', str(CACHE_VERSION), scope_fingerprint))
