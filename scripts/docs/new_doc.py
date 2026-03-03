#!/usr/bin/env python
"""Create and register a new SSOT document via control-plane scaffolding."""

# ============================================================================
# Imports
# ============================================================================

import re
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.process.commands import build_module_command
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_SSOT_ROOT = 'docs/ssot'
DEFAULT_TAXONOMY = 'docs/ssot/_meta/taxonomy.toml'
DEFAULT_REGISTRY = 'docs/ssot/_meta/registry.toml'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Create and register a new SSOT document via control-plane scaffolding.',
    add_completion=False,
)

TITLE_OPTION = typer.Option(..., '--title', help='Document title (required).')


@app.command()
def run(  # noqa: PLR0913
    ctx: typer.Context,
    title: str = TITLE_OPTION,
    domain: str = typer.Option('GUIDE', '--domain', help='Domain code from taxonomy.'),
    doc_type: Optional[str] = typer.Option(None, '--type', help='Document type override.'),
    owner: Optional[str] = typer.Option(None, '--owner', help='Owner override.'),
    status: str = typer.Option('Draft', '--status', help='Initial status.'),
    rel_path: Optional[str] = typer.Option(None, '--path', help='Relative path under docs/ssot.'),
    ssot_root: str = typer.Option(DEFAULT_SSOT_ROOT, '--ssot-root', help='SSOT docs root.'),
    taxonomy: str = typer.Option(DEFAULT_TAXONOMY, '--taxonomy', help='Taxonomy TOML path.'),
    registry: str = typer.Option(DEFAULT_REGISTRY, '--registry', help='Registry TOML path.'),
    dry_run: bool = typer.Option(False, '--dry-run', help='Preview without writing files.'),
    force: bool = typer.Option(False, '--force', help='Overwrite existing file.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Create and register document."""
    args = SimpleNamespace(
        title=title,
        domain=domain,
        doc_type=doc_type,
        owner=owner,
        status=status,
        rel_path=rel_path,
        ssot_root=ssot_root,
        taxonomy=taxonomy,
        registry=registry,
        dry_run=dry_run,
        force=force,
    )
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
# Helpers
# ============================================================================


def _run(args: SimpleNamespace) -> int:
    """Create a new SSOT document and trigger registry synchronization."""
    root = repo_root()
    ssot_root = _resolve_path(root, args.ssot_root)
    taxonomy_path = _resolve_path(root, args.taxonomy)

    if not taxonomy_path.exists():
        emit_line('taxonomy not found: {0}'.format(taxonomy_path), file=sys.stderr)
        return 2

    taxonomy = tomllib.loads(read_text(taxonomy_path, encoding='utf-8'))
    domain_spec = _resolve_domain_spec(taxonomy, args.domain)
    if domain_spec is None:
        emit_line('Unknown domain: {0}'.format(args.domain), file=sys.stderr)
        return 2

    rel = _resolve_rel_path(args, domain_spec)
    target = (ssot_root / rel).resolve()
    if not str(target).startswith(str(ssot_root.resolve())):
        emit_line('Invalid path outside SSOT root: {0}'.format(rel), file=sys.stderr)
        return 2
    if target.exists() and not args.force:
        emit_line('File already exists: {0}'.format(target), file=sys.stderr)
        return 1

    doc_type = args.doc_type or str(domain_spec.get('default_type', 'guide'))
    owner = args.owner or str(domain_spec.get('default_owner', 'docs-maintainers'))
    content = _render_document(
        title=args.title,
        status=args.status,
        owner=owner,
        doc_type=doc_type,
        updated=datetime.now(timezone.utc).date().isoformat(),
    )
    if args.dry_run:
        emit_line('DRY RUN: {0}'.format(target))
        emit_line(content)
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    write_text(target, content, encoding='utf-8', newline='\n')
    emit_line('Created: {0}'.format(target.relative_to(root).as_posix()))

    sync_command = build_module_command(
        'scripts.docs.generate_ssot_views',
        '--ssot-root',
        args.ssot_root,
        '--taxonomy',
        args.taxonomy,
        '--registry',
        args.registry,
        '--source',
        'filesystem',
        '--prune',
    )
    result = run_command(sync_command, cwd=root)
    if result.returncode != 0:
        emit_line('Registry sync failed after creating document.', file=sys.stderr)
        return result.returncode
    return 0


def _resolve_path(root: Path, value: str) -> Path:
    """Resolve a potentially relative path from repository root."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def _resolve_domain_spec(taxonomy: dict, code: str) -> Optional[dict]:
    """Resolve taxonomy domain configuration by code."""
    wanted = str(code).strip().upper()
    for item in taxonomy.get('domains', []):
        if not isinstance(item, dict):
            continue
        if str(item.get('code', '')).strip().upper() == wanted:
            return item
    return None


def _resolve_rel_path(args: SimpleNamespace, domain_spec: dict) -> str:
    """Resolve target relative markdown path for a new document."""
    if args.rel_path:
        rel = args.rel_path.strip().replace('\\', '/')
        return rel if rel.lower().endswith('.md') else rel + '.md'
    prefixes = domain_spec.get('prefixes', [])
    prefix = str(prefixes[0]).strip('/') if isinstance(prefixes, list) and prefixes else ''
    slug = _slugify(args.title)
    if prefix:
        return '{0}/{1}.md'.format(prefix, slug)
    return '{0}.md'.format(slug)


def _slugify(value: str) -> str:
    """Convert text into a filesystem-safe lowercase slug."""
    clean = re.sub(r'[^a-z0-9]+', '-', value.strip().lower())
    clean = clean.strip('-')
    return clean or 'untitled'


def _render_document(
    *,
    title: str,
    status: str,
    owner: str,
    doc_type: str,
    updated: str,
) -> str:
    """Render markdown scaffold content for a new SSOT document."""
    lines = [
        '# {0}'.format(title.strip()),
        '',
        '- **Status**: {0}'.format(status.strip()),
        '- **Last Updated**: {0}'.format(updated),
        '- **Reference map**: This document',
        '- **Owner**: {0}'.format(owner.strip()),
        '- **Doc Type**: {0}'.format(doc_type.strip()),
        '',
        '---',
        '',
        '## Purpose',
        '',
        'Describe the objective and boundary of this document.',
        '',
        '## Scope',
        '',
        '- In scope: TBD',
        '- Out of scope: TBD',
        '',
        '## Content',
        '',
        'TBD',
    ]
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run CLI."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
