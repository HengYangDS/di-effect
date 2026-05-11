"""Portability-import failure report helpers.

Responsibility: render structured portability-import failure reports from runtime results.
Usage: import from package-owned CLI commands or focused report tests.
Boundary: presentation only; no repo scanning, cache mutation, or CLI dispatch.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.python_portability.imports.policy as portability_imports_policy
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Portability import check'

# ============================================================================
# Public API
# ============================================================================


def render_failure_report(
    root: Path,
    *,
    violations: Sequence[Tuple[Path, int, str]],
    disallowed_portability_module_paths: Sequence[Path],
    dependency_violations: Sequence[Path],
) -> str:
    """Render one structured portability-import failure report."""
    return render_report_payload(
        CHECK_TITLE,
        build_failure_report_sections(
            root,
            violations=violations,
            disallowed_portability_module_paths=disallowed_portability_module_paths,
            dependency_violations=dependency_violations,
        ),
    )


def build_failure_report_sections(
    root: Path,
    *,
    violations: Sequence[Tuple[Path, int, str]],
    disallowed_portability_module_paths: Sequence[Path],
    dependency_violations: Sequence[Path],
) -> List[dict]:
    """Build structured portability-import failure report sections."""
    total_issues = (
        len(violations) + len(disallowed_portability_module_paths) + len(dependency_violations)
    )
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Import violations', len(violations)),
                ('Disallowed python portability modules', len(disallowed_portability_module_paths)),
                ('Missing runtime dependencies', len(dependency_violations)),
                ('Issues', total_issues),
            ],
        )
    ]
    if violations:
        sections.append(
            section_payload(
                'Import violations',
                bullets=_render_violation_bullets(root, violations),
            )
        )
    if disallowed_portability_module_paths:
        sections.append(
            section_payload(
                'Disallowed python portability modules',
                bullets=_render_module_bullets(root, disallowed_portability_module_paths),
            )
        )
    if dependency_violations:
        sections.append(
            section_payload(
                'Missing runtime dependencies',
                bullets=_render_dependency_bullets(root, dependency_violations),
            )
        )
    sections.append(section_payload('Guidance', bullets=_guidance_bullets()))
    return sections


# ============================================================================
# Private Helpers
# ============================================================================


def _defaults() -> RuntimeNamespace:
    defaults = portability_imports_policy.DEFAULTS
    if defaults is None:
        raise RuntimeError('Portability import defaults failed to load.')
    return defaults


def _render_violation_bullets(
    root: Path,
    violations: Iterable[Tuple[Path, int, str]],
) -> List[str]:
    return [f'{format_path(path, root)}:{line_no}: {line}' for path, line_no, line in violations]


def _render_module_bullets(root: Path, paths: Iterable[Path]) -> List[str]:
    return [
        f'{format_path(path, root)}: disallowed python portability module definition'
        for path in paths
    ]


def _render_dependency_bullets(root: Path, paths: Iterable[Path]) -> List[str]:
    return [
        (
            f'{format_path(path, root)}: package imports {PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module} but does not declare runtime dependency `{PORTABILITY_IMPORT_DEFAULTS.required_typing_extensions_dependency}`'
        )
        for path in paths
    ]


def _guidance_bullets() -> Sequence[str]:
    return [
        ('use di_effect_compat.<capability> wrappers instead of direct stdlib or backport imports'),
        f'use {PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module} instead of typing backports from typing',
        'use di_effect_compat.runtime.attrs instead of attrs or dataclasses',
        f'declare runtime dependency `{PORTABILITY_IMPORT_DEFAULTS.required_typing_extensions_dependency}` when importing {PORTABILITY_IMPORT_DEFAULTS.typing_backport_canonical_module}',
        (
            'fixed config readers must use '
            'di_effect_stdlib.config.loaders.formats.toml.load_toml_mapping, '
            'di_effect_stdlib.config.loaders.formats.toml.load_optional_toml_mapping, '
            'di_effect_stdlib.config.loaders.formats.json.load_json_mapping, '
            'or di_effect_stdlib.config.loaders.formats.json.load_optional_json_mapping'
        ),
    ]


# ============================================================================
# Module State
# ============================================================================

PORTABILITY_IMPORT_DEFAULTS = _defaults()
