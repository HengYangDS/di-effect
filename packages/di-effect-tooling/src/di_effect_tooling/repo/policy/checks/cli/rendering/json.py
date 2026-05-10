"""Validate canonical JSON rendering rules.

Responsibility: expose JSON-rendering validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality json-rendering`` or focused
package CLI tests.
Boundary: CLI declaration only; AST inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.reporting.checks.root_issue_check import scoped_issue_check_main
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================


def _cache_for_args(args: object) -> FingerprintIssueCheckCache:
    paths = tuple(getattr(args, 'paths', ()) or ())
    changed_only = bool(getattr(args, 'changed_only', False))
    base = getattr(args, 'base', None)
    head = getattr(args, 'head', None)
    return FingerprintIssueCheckCache(
        cache_env=json_rendering.CACHE_ENV,
        cache_path_env=json_rendering.CACHE_PATH_ENV,
        default_path=json_rendering.DEFAULT_CACHE_PATH,
        version=json_rendering.CACHE_VERSION,
        key=json_rendering.CACHE_KEY,
        fingerprint_provider=lambda root: json_rendering.compute_json_rendering_fingerprint(
            root,
            explicit_paths=paths or None,
            changed_only=changed_only,
            base=base,
            head=head,
        ),
        save_extra_provider=lambda root: _cache_extra(
            root,
            paths=paths,
            changed_only=changed_only,
            base=base,
            head=head,
        ),
    )


def _cache_extra(
    root: Path,
    *,
    paths: object,
    changed_only: bool,
    base: object,
    head: object,
) -> Optional[dict]:
    if paths or changed_only or base or head:
        return None
    repo_state = json_rendering.compute_json_rendering_repo_state(root)
    return None if repo_state is None else {'repo_state': repo_state}


CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_json_rendering_check_result,
    hint=CHECK_HINT,
    cache_provider=_cache_for_args,
)

# ============================================================================
# Module State
# ============================================================================

main = scoped_issue_check_main(
    CHECK_TITLE,
    lambda: CLI_CHECK,
    usage=build_command_plane_tool_text(
        'repo.check.quality.json-rendering',
        '[--changed-only]',
        '[--base REF]',
        '[--head REF]',
        '[PATH ...]',
    ),
    description='Check canonical JSON rendering policy.',
)
