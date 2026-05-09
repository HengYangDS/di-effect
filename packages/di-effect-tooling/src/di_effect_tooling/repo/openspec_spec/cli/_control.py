"""Shared control-plane helpers for OpenSpec package CLIs.

Responsibility: keep host-env control option forwarding consistent across OpenSpec public commands.
Usage: import from sibling CLI modules that expose package-owned OpenSpec workflows.
Boundary: control-plane option forwarding only; command-specific behavior stays in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace

# ============================================================================
# Public API
# ============================================================================


def attach_control_args(
    args: object,
    *,
    config_path: Optional[str],
    config_section: Optional[str],
    log_json: bool,
) -> object:
    """Retain shared control-plane options on one prepared-args namespace."""
    namespace = require_runtime_namespace(args)
    namespace.config_path = config_path
    namespace.config_section = config_section
    namespace.log_json = bool(log_json)
    return namespace


def build_control_reexec_argv(args: object, *tokens: str) -> Sequence[str]:
    """Return one canonical argv tuple including shared control-plane options."""
    argv = [str(token) for token in tokens if str(token).strip()]
    config_path = str(getattr(args, 'config_path', '') or '').strip()
    if config_path:
        argv.extend(['--config', config_path])
    config_section = str(getattr(args, 'config_section', '') or '').strip()
    if config_section:
        argv.extend(['--config-section', config_section])
    if bool(getattr(args, 'log_json', False)):
        argv.append('--log-json')
    return tuple(argv)
