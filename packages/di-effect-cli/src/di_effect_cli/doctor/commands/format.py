"""Doctor format command registration.

Responsibility: Register the format diagnostic command with the doctor CLI.
Usage: Imported by the doctor app builder.
Boundary: Does not mutate repository state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional

import di_effect_cli.doctor.extensions.scaffold as scaffold
from di_effect_cli.console import rich_print
from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.doctor.output.serializers import emit_json
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.contracts.surface import json_option
from di_effect_tooling.cli.runtime_support.contracts.surface import strict_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer as runtime_typer
from di_effect_tooling.cli.runtime_support.typing.typer import TyperApp
from di_effect_tooling.cli.runtime_support.typing.typer import TyperModule
from di_effect_tooling.format.policy.paths import is_lock_path
from di_effect_tooling.format.policy.paths import is_runtime_artifact_path
from di_effect_tooling.format.policy.paths import is_schema_path
from di_effect_tooling.format.policy.paths import is_test_path
from di_effect_tooling.format.policy.selection import allowed_prefixes_for_extension
from di_effect_tooling.format.policy.selection import is_extension_allowed
from di_effect_tooling.format.policy.selection import is_json_allowed
from di_effect_tooling.format.policy.selection import is_txt_allowed
from di_effect_tooling.format.policy.state import DISALLOWED_JSON
from di_effect_tooling.format.policy.state import EXT_ALLOWLIST
from di_effect_tooling.format.policy.state import JSON_ALLOWED_FILES
from di_effect_tooling.format.policy.state import JSON_ALLOWED_PREFIXES
from di_effect_tooling.format.policy.state import TOOL_PREFIXES

# ============================================================================
# Public API
# ============================================================================


def register_format_command(doctor: TyperApp, typer: TyperModule) -> None:
    """Register the format command with the doctor CLI."""
    path_option = typer.Option(..., '--path', help='Path to inspect.')
    json_output_option = json_option(typer_module=typer, help_text='Emit diagnostics as JSON.')
    strict_option_value = strict_option(
        typer_module=typer,
        flags=('--strict', '--check'),
        help_text='Exit non-zero when policy violations are detected.',
    )

    @doctor.command('format')
    def format_command(
        path: str = path_option,
        json_output: bool = json_output_option,
        strict: bool = strict_option_value,
    ) -> None:
        """Inspect a path and report format policy guidance."""
        root = scaffold.find_repo_root()
        target = Path(path).expanduser()
        if not target.is_absolute():
            target = (Path.cwd() / target).resolve()
        rel = _format_rel(target, root)
        ext = target.suffix.lower()
        exists = target.exists()
        recommendation = _recommend_format(rel, ext)
        violations = _policy_violations(rel, ext)
        steps = _next_steps(rel, ext, violations)
        payload: Dict[str, object] = {
            'path': rel,
            'absolute_path': target.as_posix(),
            'repo_root': root.as_posix() if root else None,
            'exists': exists,
            'extension': ext or '',
            'recommended_format': recommendation.get('format'),
            'rationale': recommendation.get('rationale'),
            'policy_status': 'ok' if not violations else 'violation',
            'violations': violations,
            'next_steps': steps,
            'allowlist': {
                'json_allowed': rel in JSON_ALLOWED_FILES
                or any(rel.startswith(prefix) for prefix in JSON_ALLOWED_PREFIXES),
                'extension_allowed': is_extension_allowed(rel, ext) if ext else True,
            },
        }
        if json_output:
            emit_json(payload)
            if strict and violations:
                raise runtime_typer.Exit(code=1)
            return
        rich_print(_render_text_report(payload))
        if strict and violations:
            raise runtime_typer.Exit(code=1)


# ============================================================================
# Private Helpers
# ============================================================================


def _format_rel(path: Path, root: Optional[Path]) -> str:
    if root is None:
        return path.as_posix()
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _is_tool_bound(rel: str, ext: str) -> bool:
    if ext in EXT_ALLOWLIST:
        return True
    return any(rel.startswith(prefix) for prefix in TOOL_PREFIXES)


def _recommend_format(rel: str, ext: str) -> Dict[str, str]:
    if ext == '.toml':
        return {'format': 'toml', 'rationale': 'Repo default for human-authored config.'}
    if ext == '.txt':
        if is_txt_allowed(rel):
            if rel.endswith('requirements.txt') or rel.startswith('.config/requirements/'):
                return {
                    'format': 'requirements.txt',
                    'rationale': 'Plain text is allowed for dependency requirement manifests.',
                }
            if rel.startswith('tests/snapshots/'):
                return {
                    'format': 'txt',
                    'rationale': 'Plain text is allowed for snapshot testing fixtures.',
                }
            if is_runtime_artifact_path(rel):
                return {
                    'format': 'txt',
                    'rationale': 'Runtime evidence under var/.',
                }
            return {
                'format': 'txt',
                'rationale': 'Path is an approved plain-text exception.',
            }
        return {
            'format': 'md or toml',
            'rationale': 'Avoid generic .txt for repo-authored docs and configs.',
        }
    if ext == '.log':
        return {'format': 'log', 'rationale': 'Append-only runtime logs under var/.'}
    if ext == '.jsonl':
        return {'format': 'jsonl', 'rationale': 'Stream/event records under var/.'}
    if ext in ('.yaml', '.yml'):
        return {'format': 'yaml', 'rationale': 'Tool-bound YAML format.'}
    if ext == '.json':
        if is_schema_path(rel) or is_lock_path(rel) or is_test_path(rel):
            return {'format': 'json', 'rationale': 'Machine output, schema, or test artifact.'}
        if is_json_allowed(rel):
            return {'format': 'json', 'rationale': 'Allowlisted JSON artifact.'}
        return {'format': 'toml', 'rationale': 'Prefer TOML for repo-authored config.'}
    if ext in EXT_ALLOWLIST:
        return {'format': ext.lstrip('.'), 'rationale': 'Tool-bound or schema-driven format.'}
    if _is_tool_bound(rel, ext):
        return {'format': 'tool-format', 'rationale': 'Tool-bound location or extension.'}
    return {'format': 'toml', 'rationale': 'Default repo format for human-authored config.'}


def _policy_violations(rel: str, ext: str) -> List[str]:
    violations: List[str] = []
    if ext == '.txt' and not is_txt_allowed(rel):
        violations.append(
            '.txt only allowed for requirements manifests, snapshots, runtime evidence, '
            'or explicit exceptions.'
        )
    elif ext in ('.log', '.jsonl') and not is_runtime_artifact_path(rel):
        violations.append(f'{ext} only allowed under var/ as runtime artifacts.')
    elif ext in EXT_ALLOWLIST and not is_extension_allowed(rel, ext):
        allowed = ', '.join(sorted(allowed_prefixes_for_extension(ext)))
        if allowed:
            violations.append(f'{ext} only allowed under: {allowed}')
        else:
            violations.append(f'{ext} is not allowed at this location.')
    if ext == '.json':
        if rel in DISALLOWED_JSON:
            violations.append(DISALLOWED_JSON[rel])
        elif not is_json_allowed(rel):
            violations.append('JSON allowlist violation (move or migrate to TOML).')
    return violations


def _next_steps(rel: str, ext: str, violations: List[str]) -> List[str]:
    if not violations:
        return ['No action required.']
    steps: List[str] = []
    if ext == '.json':
        if rel in DISALLOWED_JSON:
            if rel == '.config/ci/test-impact-map.json':
                steps.append('Remove the file; changed-test routing is structural now.')
            else:
                steps.append('Migrate to TOML and remove the JSON file.')
        else:
            steps.append('Migrate to TOML or move under an allowlisted prefix.')
            steps.append('If JSON must remain, update the allowlist and SSOT format guide.')
    elif ext in ('.yaml', '.yml'):
        steps.append('Move under a tool-bound prefix or migrate to TOML.')
    elif ext == '.txt':
        steps.append('Use Markdown (.md) for prose docs and narratives.')
        steps.append('Use TOML for human-authored config; use JSON/JSONL for machine data.')
        steps.append(
            'Keep .txt only for requirements manifests, snapshots, or approved exceptions.'
        )
    elif ext in ('.log', '.jsonl'):
        steps.append('Move runtime artifacts under var/ or avoid committing them.')
    elif ext in EXT_ALLOWLIST:
        steps.append('Move under allowed prefixes or convert to TOML.')
    else:
        steps.append('Follow the format selection guide for new artifacts.')
    steps.append('Reference: docs/guides/reference/format-selection-guide.md')
    return steps


def _render_text_report(payload: Dict[str, object]) -> str:
    allowlist = object_dict(payload.get('allowlist'))
    sections = [
        section_payload(
            'Path',
            rows=[
                ('Path', payload.get('path')),
                ('Exists', payload.get('exists')),
                ('Extension', payload.get('extension') or '-'),
            ],
        ),
        section_payload(
            'Recommendation',
            rows=[
                ('Recommended format', payload.get('recommended_format')),
                ('Rationale', payload.get('rationale')),
                ('Policy status', payload.get('policy_status')),
            ],
        ),
        section_payload(
            'Allowlist',
            rows=[
                ('JSON allowed', allowlist.get('json_allowed')),
                ('Extension allowed', allowlist.get('extension_allowed')),
            ],
        ),
    ]
    violations = text_tokens(payload.get('violations'))
    if violations:
        sections.append(section_payload('Violations', bullets=violations))
    sections.append(
        section_payload(
            'Next Steps',
            bullets=text_tokens(payload.get('next_steps')) or ['No action required.'],
        )
    )
    return render_report_payload('Format Guidance', sections)
