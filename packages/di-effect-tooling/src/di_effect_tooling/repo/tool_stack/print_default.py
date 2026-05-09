"""Print one canonical tool-stack default value."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import run_app
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.arguments.access import namespace_str
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.tool_stack.compose.identity import autonomy_gate_image
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_RUNTIME_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import DATAHUB_COMPOSE_REL

# ============================================================================
# Types and Constants
# ============================================================================

_STATIC_SUPPORTED_DEFAULTS: Dict[str, str] = {
    'autonomy.ci_service': AUTONOMY_CI_GATE_SERVICE,
    'autonomy.compose_rel': AUTONOMY_COMPOSE_REL,
    'autonomy.project_name': AUTONOMY_COMPOSE_PROJECT_NAME,
    'autonomy.runtime_service': AUTONOMY_RUNTIME_SERVICE,
    'datahub.compose_rel': DATAHUB_COMPOSE_REL,
    'datahub.project_name': DATAHUB_COMPOSE_PROJECT_NAME,
}
_DYNAMIC_SUPPORTED_DEFAULT_KEYS = ('autonomy.gate_image',)
_SUPPORTED_DEFAULT_KEYS = tuple(
    sorted((*tuple(_STATIC_SUPPORTED_DEFAULTS), *_DYNAMIC_SUPPORTED_DEFAULT_KEYS))
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Print one canonical tool-stack default value.', add_completion=False)

_KEY_ARGUMENT = typer.Argument(
    ...,
    metavar='KEY',
    help='Supported tool-stack default key.',
)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    key: str = _KEY_ARGUMENT,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Print one supported tool-stack default value."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _emit_default_usage_report(title: str, *, body: str, key: str = '') -> None:
    rows = [('Message', body)]
    if key:
        rows.append(('Key', key))
    sections = [
        section_payload('Summary', rows=rows),
        section_payload(
            'Supported Keys',
            body=[', '.join(_SUPPORTED_DEFAULT_KEYS)],
        ),
    ]
    emit_report(
        render_report_payload(title, sections),
        level='error',
        report_type='tool_stack_default_usage',
        report_title=title,
        report_sections=sections,
    )


def _resolve_default_value(key: str) -> str:
    if key == 'autonomy.gate_image':
        return autonomy_gate_image()
    return str(_STATIC_SUPPORTED_DEFAULTS[key])


def _run_key(key: str) -> int:
    key_token = str(key).strip()
    if key_token not in _SUPPORTED_DEFAULT_KEYS:
        _emit_default_usage_report(
            'Tool Stack Default Key Error',
            body='Unsupported tool-stack default key.',
            key=key_token,
        )
        return 2
    emit_line(_resolve_default_value(key_token))
    return 0


def _run(args: RuntimeNamespace) -> int:
    return _run_key(namespace_str(args, 'key'))


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Print one supported tool-stack default value."""
    if argv is None:
        return run_app(app)
    args = list(argv)
    if len(args) != 1:
        _emit_default_usage_report(
            'Tool Stack Default Usage Error',
            body='Expected exactly one tool-stack default key.',
        )
        return 2
    return _run_key(str(args[0]))
