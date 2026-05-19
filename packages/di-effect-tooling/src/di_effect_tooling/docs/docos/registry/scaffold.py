"""DocOS governed-document scaffolding."""

# ============================================================================
# Imports
# ============================================================================

import re
from collections.abc import Mapping
from pathlib import Path

from di_effect_stdlib.config.loaders.formats.toml import load_optional_toml_mapping
from di_effect_tooling.docs.docos.registry.models import RegistryScaffoldRequest
from di_effect_tooling.docs.docos.runtime.clock import utc_today_iso
from di_effect_tooling.repo.runtime.artifacts.writing.text import write_text_path
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def scaffold_registry_document(root: Path, *, request: RegistryScaffoldRequest) -> dict:
    """Create or preview one governed document under the DocOS docs root."""
    root = root.resolve()
    domain = _resolve_domain(root, request)
    rel_path = _resolve_repo_rel_path(request, domain)
    target_path = (root / rel_path).resolve()
    if target_path.exists() and not request.force and not request.dry_run:
        raise FileExistsError(target_path)
    doc_type = request.doc_type or str(domain.get('default_type') or 'guide')
    owner = request.owner or str(domain.get('default_owner') or 'architecture-committee')
    content = _render_document(request, owner=owner, doc_type=doc_type)
    if not request.dry_run:
        write_text_path(target_path, content, encoding='utf-8')
    return {
        'dry_run': request.dry_run,
        'repo_path': rel_path,
        'target_path': target_path,
        'content': content,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_domain(root: Path, request: RegistryScaffoldRequest) -> Mapping[str, object]:
    taxonomy_path = root / request.taxonomy
    payload = load_optional_toml_mapping(taxonomy_path)
    domain_token = request.domain.strip().upper()
    for item in mapping_sequence(payload.get('domains')):
        code = str(item.get('code', '')).strip().upper()
        name = str(item.get('name', '')).strip().upper()
        if domain_token in {code, name}:
            return item
    return {'code': domain_token or 'GUIDE', 'prefixes': ['guides/']}


def _resolve_repo_rel_path(request: RegistryScaffoldRequest, domain: Mapping[str, object]) -> str:
    if request.rel_path:
        rel = request.rel_path.replace('\\', '/').lstrip('./')
        return rel if rel.startswith(request.ssot_root + '/') else request.ssot_root + '/' + rel
    prefix = _first_prefix(domain)
    return f'{request.ssot_root}/{prefix}{_slugify(request.title)}.md'


def _first_prefix(domain: Mapping[str, object]) -> str:
    prefixes = domain.get('prefixes', ['guides/'])
    if isinstance(prefixes, list) and prefixes:
        value = str(prefixes[0]).strip().strip('/')
        return value + '/' if value else ''
    return 'guides/'


def _slugify(value: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')
    return slug or 'untitled'


def _render_document(request: RegistryScaffoldRequest, *, owner: str, doc_type: str) -> str:
    return (
        f'# {request.title}\n\n'
        f'- **Status**: {request.status}\n'
        f'- **Owner**: {owner}\n'
        f'- **Doc Type**: {doc_type}\n'
        f'- **Last Updated**: {utc_today_iso()}\n\n'
        '## Purpose\n\n'
        'TBD.\n'
    )
