"""Coverage tests for repo-wide DocOS contract patterns."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List

from di_effect_compat.toml import tomllib
from di_effect_stdlib.io.text import read_text
from scripts.checks import check_doc_contracts as module

# ============================================================================
# Helpers
# ============================================================================


def _load_contracts() -> List[Dict]:
    path = Path('docs/ssot/_meta/contracts.toml')
    payload = tomllib.loads(read_text(path, encoding='utf-8'))
    return [item for item in payload.get('contracts', []) if isinstance(item, dict)]


# ============================================================================
# Tests
# ============================================================================


def test_contracts_cover_repo_wide_non_docs_zones():
    contracts = _load_contracts()
    covered = {
        'openspec/specs/example/spec.md',
        'skills/di-effect-ssot-doc-governance/SKILL.md',
        'tools/README.md',
        'examples/README.md',
        'resources/README.md',
        'scripts/README.md',
        '.config/tooling/README.md',
        '.github/pull_request_template.md',
        '.gitlab/merge_request_templates/Default.md',
        'packages/di-effect-cli/README.md',
    }

    missing = {
        rel
        for rel in covered
        if module._select_contract(rel, contracts) is None  # noqa: SLF001
    }

    assert missing == set()
