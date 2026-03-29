"""Validate that registered machine documents have sidecar metadata files.

Each machine-doc entry in registry.toml should have a co-located
``<filename>.meta.toml`` sidecar containing at minimum: ``owner``,
``description``, ``doc_type``.

Usage::

    python -m scripts.checks.check_doc_sidecars
    python -m scripts.checks.check_doc_sidecars --registry docs/_meta/registry.toml
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_REGISTRY = Path('docs/_meta/registry.toml')
_REQUIRED_FIELDS = ('owner', 'description', 'doc_type')

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate that registered machine documents have sidecar metadata files.',
    add_completion=False,
)

REGISTRY_OPTION = typer.Option(
    _DEFAULT_REGISTRY.as_posix(),
    '--registry',
    help='Path to registry.toml',
)


@app.command()
def run(
    ctx: typer.Context,
    registry: str = REGISTRY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the machine document sidecar validation."""
    args = SimpleNamespace(registry=registry)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args)


# ============================================================================
# Public API
# ============================================================================


def _check_doc_sidecars(
    root: Path = Path('.'),
    registry_path: Path = _DEFAULT_REGISTRY,
) -> List[str]:
    """Return list of violation messages (empty == pass)."""
    reg_file = root / registry_path
    text = reg_file.read_text('utf-8')
    data = tomllib.loads(text)
    docs = data.get('documents')
    if not isinstance(docs, list):
        docs = data.get('entries', [])

    violations: List[str] = []

    for entry in docs:
        if not isinstance(entry, dict):
            continue
        etype = entry.get('type', '')
        if not etype.startswith('machine'):
            continue
        epath = entry.get('path', '')
        full = root / epath
        if not full.is_file():
            continue

        sidecar = full.with_suffix(full.suffix + '.meta.toml')
        if not sidecar.is_file():
            violations.append(f'{epath}: missing sidecar {sidecar.name}')
            continue

        try:
            sc_data = tomllib.loads(sidecar.read_text('utf-8'))
        except Exception as exc:
            violations.append(f'{epath}: sidecar parse error: {exc}')
            continue

        for field in _REQUIRED_FIELDS:
            val = sc_data.get(field, '')
            if not val or not str(val).strip():
                violations.append(
                    f'{epath}: sidecar missing required field "{field}"',
                )
    return violations


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Execute the machine document sidecar validation."""
    root = repo_root()
    try:
        violations = _check_doc_sidecars(
            root=root,
            registry_path=Path(args.registry),
        )
    except Exception as exc:  # pragma: no cover - defensive runtime path
        emit_check_error('Doc sidecars', reason=str(exc))
        return 2
    if violations:
        issues = list(violations[:20])
        if len(violations) > 20:
            issues.append('... and {0} more'.format(len(violations) - 20))
        emit_check_failure_report(
            'Doc sidecars',
            issues=issues,
            hint='add sidecar metadata files with owner, description, and doc_type for each machine document',
        )
        return 1
    emit_check_success('Doc sidecars')
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
