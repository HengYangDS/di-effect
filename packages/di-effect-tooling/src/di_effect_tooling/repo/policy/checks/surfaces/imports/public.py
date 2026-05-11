"""Public import contract scan helpers.

Responsibility: scan governed docs and Python surfaces for drift from canonical import paths.
Usage: import from package-owned CLI surfaces or focused runtime tests.
Boundary: repository scan logic only; no script bootstrap or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import di_effect_tooling.repo.policy.contracts.imports.public.loading.contracts as public_import_contracts
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import comment_fragment
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import (
    compute_supported_targets_fingerprint,
)
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import (
    iter_supported_markdown_blocks,
)
from di_effect_tooling.repo.policy.checks.surfaces.imports.scanning import iter_supported_targets
from di_effect_tooling.repo.policy.contracts.imports.public.loading.model import (
    PublicImportContract,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.model import (
    PublicImportModuleContract,
)
from di_effect_tooling.repo.policy.contracts.imports.public.loading.settings import (
    PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Public import contract'
CHECK_HINT = (
    'use canonical concrete-module imports; do not import declaration-only package roots or '
    'add package-root alias surfaces'
)
CACHE_ENV = 'DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PUBLIC_IMPORT_CONTRACTS_CACHE_PATH'
CACHE_VERSION = 1
CACHE_KEY = 'public-import-contracts'
DEFAULT_CACHE_PATH = Path('var/cache/repo/public_import_contracts.json')
_FROM_IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?from\s+([A-Za-z_][A-Za-z0-9_.]*)\s+import\s+(.+)$')
_IMPORT_RE = re.compile(r'^\s*(?:>>> ?)?import\s+(.+)$')
_IMPORTLIB_IMPORT_RE = re.compile(
    r'importlib\.import_module\(\s*[\'"]([A-Za-z_][A-Za-z0-9_.]*)[\'"]\s*\)'
)
_DUNDER_IMPORT_RE = re.compile(r'__import__\(\s*[\'"]([A-Za-z_][A-Za-z0-9_.]*)[\'"]\s*\)')

# ============================================================================
# Public API
# ============================================================================


def collect_public_import_contract_issues(
    root: Path,
    paths: Optional[Sequence[str]] = None,
) -> List[str]:
    """Collect public import contract drift issues."""
    contracts_by_symbol = {
        contract.symbol: contract
        for contract in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_CONTRACTS
    }
    module_contracts_by_module = {
        contract.module: contract
        for contract in public_import_contracts.PUBLIC_IMPORT_MODULE_CONTRACTS
    }
    issues: List[str] = []
    for path in iter_supported_targets(root, paths or ()):
        rel = path.relative_to(root).as_posix()
        text = _read_existing_target_text(path)
        if text is None or not _contains_import_token(text):
            continue
        if path.suffix == '.md':
            issues.extend(
                _scan_markdown(
                    rel,
                    text,
                    contracts_by_symbol=contracts_by_symbol,
                    module_contracts_by_module=module_contracts_by_module,
                    root=root,
                )
            )
            continue
        lines = text.splitlines()
        numbered_lines = [(idx, line) for idx, line in enumerate(lines, 1)]
        issues.extend(
            _scan_numbered_lines(
                rel,
                numbered_lines,
                contracts_by_symbol=contracts_by_symbol,
                module_contracts_by_module=module_contracts_by_module,
            )
        )
    return issues


def compute_public_import_contract_fingerprint(
    root: Path,
    paths: Optional[Sequence[str]] = None,
) -> Optional[str]:
    """Return a fingerprint for public-import contract scan inputs."""
    return compute_supported_targets_fingerprint(
        root,
        paths or (),
        cache_key=CACHE_KEY,
        cache_version=CACHE_VERSION,
        extra_paths=(Path(__file__).resolve(), PUBLIC_IMPORT_CONTRACTS_POLICY_DEFAULT_PATH),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _read_existing_target_text(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    try:
        return read_text(path, encoding='utf-8')
    except FileNotFoundError:
        return None


def _contains_import_token(text: str) -> bool:
    return 'import' in text.lower()


def _allow_context_tokens() -> Tuple[str, ...]:
    return tuple(
        str(token).strip().lower()
        for token in public_import_contracts.PUBLIC_IMPORT_CONTRACTS_ALLOW_CONTEXT_TOKENS
    )


def _allows_context(
    comment_fragment_text: str,
    previous_line: str,
    allow_context_tokens: Tuple[str, ...],
) -> bool:
    haystack = '\n'.join(part for part in (previous_line, comment_fragment_text) if part)
    return any(token in haystack for token in allow_context_tokens)


def _split_imported_symbols(raw: str) -> Tuple[str, ...]:
    commentless = raw.split('#', 1)[0].replace('(', ' ').replace(')', ' ').strip()
    if not commentless:
        return ()
    symbols = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        base = token.split(' as ', 1)[0].strip()
        if base:
            symbols.append(base)
    return tuple(symbols)


def _split_import_modules(raw: str) -> Tuple[Tuple[str, str], ...]:
    commentless = raw.split('#', 1)[0].strip()
    if not commentless:
        return ()
    bindings = []
    for chunk in commentless.split(','):
        token = chunk.strip()
        if not token:
            continue
        parts = token.split(' as ', 1)
        module = parts[0].strip()
        if not module:
            continue
        alias = parts[1].strip() if len(parts) > 1 and parts[1].strip() else ''
        bindings.append((module, alias))
    return tuple(bindings)


def _boundary_module_issue(
    *,
    rel_path: str,
    line_no: int,
    module: str,
    import_form: str,
) -> str:
    return (
        f'{rel_path}:{line_no}: declaration-only boundary package `{module}` must import a concrete submodule '
        f'instead of `{import_form}`'
    )


def _boundary_module_import_issues(
    *,
    rel_path: str,
    line_no: int,
    line: str,
    module_contracts_by_module: Dict[str, PublicImportModuleContract],
) -> List[str]:
    issues: List[str] = []

    from_match = _FROM_IMPORT_RE.match(line)
    if from_match is not None:
        module = str(from_match.group(1)).strip()
        imported_symbols = _split_imported_symbols(str(from_match.group(2) or ''))
        if module in module_contracts_by_module and (
            '*' in imported_symbols or not imported_symbols
        ):
            import_tail = str(from_match.group(2) or '').split('#', 1)[0].strip()
            issues.append(
                _boundary_module_issue(
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    import_form='from {} import {}'.format(module, import_tail or '*'),
                )
            )
        return issues

    import_match = _IMPORT_RE.match(line)
    if import_match is not None:
        for module, alias in _split_import_modules(str(import_match.group(1) or '')):
            if module not in module_contracts_by_module:
                continue
            import_form = f'import {module}'
            if alias:
                import_form = f'{import_form} as {alias}'
            issues.append(
                _boundary_module_issue(
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    import_form=import_form,
                )
            )

    for pattern, template in (
        (_IMPORTLIB_IMPORT_RE, "importlib.import_module('{module}')"),
        (_DUNDER_IMPORT_RE, "__import__('{module}')"),
    ):
        for match in pattern.finditer(line):
            module = str(match.group(1)).strip()
            if module not in module_contracts_by_module:
                continue
            issues.append(
                _boundary_module_issue(
                    rel_path=rel_path,
                    line_no=line_no,
                    module=module,
                    import_form=template.format(module=module),
                )
            )
    return issues


def _scan_numbered_lines(
    rel_path: str,
    numbered_lines: Sequence[Tuple[int, str]],
    *,
    contracts_by_symbol: Dict[str, PublicImportContract],
    module_contracts_by_module: Dict[str, PublicImportModuleContract],
) -> List[str]:
    issues: List[str] = []
    previous_line = ''
    allow_context_tokens = _allow_context_tokens()
    for line_no, raw_line in numbered_lines:
        line = str(raw_line or '')
        lower = line.lower()
        if 'import' not in lower:
            previous_line = lower.strip() if line.strip() else ''
            continue
        comment_text = comment_fragment(lower)
        context_allowed = _allows_context(comment_text, previous_line, allow_context_tokens)
        if not context_allowed:
            issues.extend(
                _boundary_module_import_issues(
                    rel_path=rel_path,
                    line_no=line_no,
                    line=line,
                    module_contracts_by_module=module_contracts_by_module,
                )
            )
        match = _FROM_IMPORT_RE.match(line)
        if match is not None and not context_allowed:
            module = str(match.group(1)).strip()
            for symbol in _split_imported_symbols(str(match.group(2) or '')):
                contract = contracts_by_symbol.get(symbol)
                if contract is None:
                    continue
                if module not in contract.forbidden_from:
                    continue
                issues.append(
                    f'{rel_path}:{line_no}: public symbol `{symbol}` must use `{contract.canonical_import}` instead of '
                    f'`from {module} import {symbol}`'
                )
        previous_line = lower.strip() if line.strip() else ''
    return issues


def _scan_markdown(
    rel_path: str,
    text: str,
    *,
    contracts_by_symbol: Dict[str, PublicImportContract],
    module_contracts_by_module: Dict[str, PublicImportModuleContract],
    root: Optional[Path] = None,
) -> List[str]:
    _ = root
    issues: List[str] = []
    for _language, block in iter_supported_markdown_blocks(text):
        issues.extend(
            _scan_numbered_lines(
                rel_path,
                block,
                contracts_by_symbol=contracts_by_symbol,
                module_contracts_by_module=module_contracts_by_module,
            )
        )
    return issues
