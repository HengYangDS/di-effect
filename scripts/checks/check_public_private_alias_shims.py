"""Fail on public names that alias private implementations via top-level shims."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.check_reporting import emit_check_failure_report
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

_ = bootstrap_script(Path(__file__))

CHECK_TITLE = 'Public/private alias shims'
SCAN_SUFFIXES = ('.py',)

# ============================================================================
# Helpers
# ============================================================================


def _normalize_rel(root: Path, path: Path) -> str:
    """Return normalized repo-relative path string."""
    try:
        rel = path.relative_to(root)
    except ValueError:
        return ''
    return rel.as_posix()


def _iter_scan_paths(root: Path) -> List[Path]:
    """Return repository Python files using default repo skip rules."""
    return iter_repo_paths_by_suffix(root, suffixes=SCAN_SUFFIXES)


def _assignment_alias_issue(public_name: str) -> str:
    """Render a top-level same-name private alias finding."""
    return 'define {0} directly instead of aliasing _{0}'.format(public_name)


def _import_alias_issue(private_source: str, public_name: str) -> str:
    """Render a top-level private-import alias finding."""
    return (
        'avoid aliasing private import {0} as {1}; import it by its real name or rename '
        'the source symbol'
    ).format(private_source, public_name)


def _matches_same_name_private_alias(*, public_name: str, private_name: str) -> bool:
    """Return whether public_name aliases the same identifier with a leading underscore."""
    return not public_name.startswith('_') and private_name == '_{0}'.format(public_name)


def _is_private_name(name: str) -> bool:
    """Return whether one symbol name encodes private intent via a leading underscore."""
    return name.startswith('_') and not (name.startswith('__') and name.endswith('__'))


def _iter_module_issues(tree: ast.AST) -> List[Tuple[int, str]]:
    """Collect top-level alias-shim findings from one parsed module."""
    issues: List[Tuple[int, str]] = []
    body = getattr(tree, 'body', ())
    if not isinstance(body, list):
        return issues
    for node in body:
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name) or not isinstance(node.value, ast.Name):
                continue
            public_name = target.id
            private_name = node.value.id
            if _matches_same_name_private_alias(
                public_name=public_name,
                private_name=private_name,
            ):
                issues.append((lineno, _assignment_alias_issue(public_name)))
            continue
        if isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or not isinstance(node.value, ast.Name):
                continue
            public_name = node.target.id
            private_name = node.value.id
            if _matches_same_name_private_alias(
                public_name=public_name,
                private_name=private_name,
            ):
                issues.append((lineno, _assignment_alias_issue(public_name)))
            continue
        if isinstance(node, ast.ImportFrom):
            module_prefix = '.' * int(getattr(node, 'level', 0))
            module_name = getattr(node, 'module', None) or ''
            for alias in node.names:
                public_name = alias.asname
                if public_name is None or public_name.startswith('_'):
                    continue
                private_source = alias.name
                if not _is_private_name(private_source):
                    continue
                dotted_source = '{0}{1}'.format(module_prefix, module_name)
                if dotted_source:
                    private_source = '{0}.{1}'.format(dotted_source, private_source)
                issues.append((lineno, _import_alias_issue(private_source, public_name)))
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                public_name = alias.asname
                if public_name is None or public_name.startswith('_'):
                    continue
                leaf_name = alias.name.rsplit('.', 1)[-1]
                if not _is_private_name(leaf_name):
                    continue
                issues.append((lineno, _import_alias_issue(alias.name, public_name)))
    return issues


def _collect_issues(root: Path) -> List[str]:
    """Collect public/private alias shim violations."""
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        rel = _normalize_rel(root, path)
        if not rel:
            continue
        text = read_text(path, encoding='utf-8', errors='ignore')
        if text.startswith('\ufeff'):
            text = text.lstrip('\ufeff')
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError:
            continue
        for lineno, message in _iter_module_issues(tree):
            issues.append('{0}:{1}: {2}'.format(rel, lineno, message))
    return issues


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    _ = argv
    root = repo_root()
    issues = _collect_issues(root)
    if issues:
        emit_check_failure_report(CHECK_TITLE, issues=issues)
        return 1
    emit_check_success(CHECK_TITLE)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
