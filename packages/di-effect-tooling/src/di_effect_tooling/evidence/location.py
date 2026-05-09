"""Evidence location selection.

Responsibility: define CLI options and resolve the directory used for evidence artifacts.
Usage: import from command surfaces that accept evidence-directory controls.
Boundary: path resolution only; assumption IO and session lifecycle stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_tooling.cli.runtime_support.entrypoint import EVIDENCE_DIR_ENV
from di_effect_tooling.cli.runtime_support.entrypoint import EVIDENCE_LOG_ENV
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.paths.state.directories import (
    resolve_evidence_dir as resolve_repo_evidence_dir,
)

# ============================================================================
# Types and Constants
# ============================================================================

EVIDENCE_DIR_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--evidence-dir',
        help='Write evidence logs to a specific directory.',
    )
)
EVIDENCE_TAG_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--evidence-tag',
        help='Write evidence logs to var/evidence/<tag>.',
    )
)

# ============================================================================
# Public API
# ============================================================================


def evidence_dir_option(
    *,
    default: object = None,
    help_text: str = 'Write evidence logs to a specific directory.',
) -> DynamicValue:
    """Build the shared evidence-directory Typer option."""
    return as_dynamic(typer.Option(default, '--evidence-dir', help=help_text))


def evidence_tag_option(
    *,
    default: object = None,
    help_text: str = 'Write evidence logs to var/evidence/<tag>.',
) -> DynamicValue:
    """Build the shared evidence-tag Typer option."""
    return as_dynamic(typer.Option(default, '--evidence-tag', help=help_text))


def validate_evidence_options(evidence_dir: Optional[str], evidence_tag: Optional[str]) -> None:
    """Validate that evidence directory options do not conflict."""
    if evidence_dir and evidence_tag:
        raise typer.BadParameter('--evidence-dir and --evidence-tag are mutually exclusive')


def resolve_evidence_dir(
    root: Path,
    evidence_dir: Optional[str],
    evidence_tag: Optional[str],
) -> Optional[Path]:
    """Resolve the evidence directory from args or environment."""
    if evidence_tag:
        return resolve_repo_evidence_dir(root) / evidence_tag
    env_dir = os.environ.get(EVIDENCE_DIR_ENV)
    env_log = os.environ.get(EVIDENCE_LOG_ENV)
    raw_path = evidence_dir or env_dir or env_log
    if not raw_path:
        return None
    path = Path(raw_path)
    if not path.is_absolute():
        path = root / path
    return path if (evidence_dir or env_dir) else path.parent


def assumptions_path(evidence_dir: Optional[Path]) -> Optional[Path]:
    """Return the assumptions file path under the evidence directory."""
    if not evidence_dir:
        return None
    return evidence_dir / 'assumptions.json'
