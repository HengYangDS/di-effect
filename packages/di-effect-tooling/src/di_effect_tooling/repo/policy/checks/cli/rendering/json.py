"""Validate canonical JSON rendering rules.

Responsibility: expose JSON-rendering validation as one package-owned CLI surface.
Usage: invoke via ``di-effect repo check quality json-rendering`` or focused
package CLI tests.
Boundary: CLI declaration only; AST inspection logic lives in package runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as json_rendering
from di_effect_tooling.cli.reporting.checks.issue_check_apps import scoped_issue_check_app
from di_effect_tooling.cli.reporting.checks.result.cache import FingerprintIssueCheckCache
from di_effect_tooling.cli.reporting.checks.root_issue_check import ScopedIssueCheck
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_HINT
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import CHECK_TITLE
from di_effect_tooling.repo.policy.checks.surfaces.rendering.json import (
    collect_json_rendering_check_result,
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
    )


CLI_CHECK = ScopedIssueCheck(
    title=CHECK_TITLE,
    collect_result=collect_json_rendering_check_result,
    hint=CHECK_HINT,
    cache_provider=_cache_for_args,
)
app = scoped_issue_check_app(
    lambda: CLI_CHECK,
    help_text='Check canonical JSON rendering policy.',
)

# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
