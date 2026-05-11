"""Canonical advisory planning for mature external quality tools.

Responsibility: Build advisory audit commands from the shared external-tool catalog.
Usage: Import from advisory runners that need consistent tool-target audit planning.
Boundary: Resolve metadata and command plans only; does not execute the planned commands.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.repo.ci.catalog import external_quality_tool_catalog
from di_effect_tooling.repo.ci.catalog import external_quality_tool_definition
from di_effect_tooling.repo.ci.gitlab_validation import build_gitlab_validation_command
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_AuditPlanRow = Tuple[str, List[str], str]

# ============================================================================
# Public API
# ============================================================================


def build_external_quality_tool_audits(
    *,
    root: Path,
    name: str,
    targets: List[Path],
    gitlab_command_builder: Callable[..., List[str]] = build_gitlab_validation_command,
) -> List[_AuditPlanRow]:
    """Build advisory audit rows for one external-quality tool."""
    definition = external_quality_tool_definition(name)
    advisory = mapping_or_empty(definition.get('advisory'))
    if not advisory:
        return []
    mode = str(advisory.get('mode') or '').strip().lower()
    target_mode = str(advisory.get('target_mode') or 'absolute').strip().lower() or 'absolute'
    command_prefix = [
        token.strip() for token in string_sequence(advisory.get('command_prefix')) if token.strip()
    ]
    if mode == 'aggregate_paths':
        label = str(advisory.get('label') or '').strip()
        failure_name = str(advisory.get('failure_name') or '').strip()
        if not label or not failure_name or not command_prefix:
            return []
        return [
            (
                label,
                [
                    *command_prefix,
                    *_external_quality_tool_target_tokens(
                        root=root,
                        targets=targets,
                        target_mode=target_mode,
                    ),
                ],
                failure_name,
            )
        ]
    if mode == 'per_target_paths':
        label_template = str(advisory.get('label_template') or '').strip()
        failure_name_template = str(advisory.get('failure_name_template') or '').strip()
        if not label_template or not failure_name_template or not command_prefix:
            return []
        return [
            (
                _format_external_quality_tool_template(label_template, rel),
                [
                    *command_prefix,
                    *_external_quality_tool_target_tokens(
                        root=root,
                        targets=[rel],
                        target_mode=target_mode,
                    ),
                ],
                _format_external_quality_tool_template(failure_name_template, rel),
            )
            for rel in targets
        ]
    if mode == 'gitlab_validation':
        label_template = str(advisory.get('label_template') or '').strip()
        failure_name_template = str(advisory.get('failure_name_template') or '').strip()
        validator = str(advisory.get('validator') or '').strip()
        if not label_template or not failure_name_template or not validator:
            return []
        return [
            (
                _format_external_quality_tool_template(label_template, rel),
                gitlab_command_builder(
                    root=root,
                    validator=validator,
                    pipeline_file=rel.as_posix(),
                    dry_run=bool(advisory.get('dry_run')),
                    include_jobs=bool(advisory.get('include_jobs')),
                    ref=str(advisory.get('ref') or ''),
                    extra_args=tuple(string_sequence(advisory.get('extra_args'))),
                ),
                _format_external_quality_tool_template(failure_name_template, rel),
            )
            for rel in targets
        ]
    return []


def plan_external_quality_tool_audits(
    root: Path,
    *,
    availability_checker: Optional[Callable[[str], bool]] = None,
    catalog_loader: Callable[
        [Optional[Path]], List[Dict[str, object]]
    ] = external_quality_tool_catalog,
    gitlab_command_builder: Callable[..., List[str]] = build_gitlab_validation_command,
) -> Tuple[List[_AuditPlanRow], List[str]]:
    """Plan advisory audits and skip messages from the shared external-tool catalog."""
    audits: List[_AuditPlanRow] = []
    skipped: List[str] = []
    for tool in catalog_loader(root):
        name = str(tool.get('name') or '').strip().lower()
        targets = [Path(item) for item in string_sequence(tool.get('targets'))]
        if not targets:
            skipped.append(_external_audit_skip_message(name, no_targets=True))
            continue
        if availability_checker is None:
            available = _external_quality_tool_available(name)
        else:
            available = availability_checker(name)
        if not available:
            skipped.append(_external_audit_skip_message(name, no_targets=False))
            continue
        audits.extend(
            build_external_quality_tool_audits(
                root=root,
                name=name,
                targets=targets,
                gitlab_command_builder=gitlab_command_builder,
            )
        )
    return audits, skipped


# ============================================================================
# Private Helpers
# ============================================================================


def _external_quality_tool_available(
    name: str,
    *,
    resolver: Optional[Callable[[str], Optional[str]]] = None,
) -> bool:
    normalized = str(name or '').strip().lower()
    if not normalized:
        return False
    resolve = find_executable if resolver is None else resolver
    return bool(resolve(normalized))


def _external_audit_skip_message(name: str, *, no_targets: bool) -> str:
    definition = external_quality_tool_definition(name)
    skip_messages = mapping_or_empty(definition.get('skip_messages'))
    key = 'no_targets' if no_targets else 'unavailable'
    message = str(skip_messages.get(key) or '').strip()
    if message:
        return message
    suffix = 'no targets' if no_targets else 'tool unavailable'
    return 'Advisory: external quality audit skipped ({}: {}).'.format(
        name or 'unknown',
        suffix,
    )


def _external_quality_tool_target_tokens(
    *,
    root: Path,
    targets: List[Path],
    target_mode: str,
) -> List[str]:
    if target_mode == 'relative':
        return [path.as_posix() for path in targets]
    return [str(root / path) for path in targets]


def _format_external_quality_tool_template(template: str, target: Path) -> str:
    return str(template or '').format(target=target.as_posix())
