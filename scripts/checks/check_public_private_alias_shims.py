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


def _private_source_assignment_alias_issue(private_source: str, public_name: str) -> str:
    """Render a top-level private-source name alias finding."""
    return (
        'avoid aliasing private name {0} as {1}; define {1} directly or rename the source symbol'
    ).format(private_source, public_name)


def _private_local_assignment_alias_issue(public_source: str, private_name: str) -> str:
    """Render a top-level public-source/private-local name alias finding."""
    return (
        'avoid aliasing public name {0} as {1}; use the source symbol directly or keep a '
        'descriptive non-private name'
    ).format(public_source, private_name)


def _private_local_attribute_alias_issue(public_source: str, private_name: str) -> str:
    """Render a top-level public-root attribute/private-local alias finding."""
    return (
        'avoid aliasing public attribute {0} as {1}; use the source attribute directly or keep a '
        'descriptive non-private name'
    ).format(public_source, private_name)


def _attribute_alias_issue(public_name: str, private_source: str) -> str:
    """Render a top-level private-root attribute alias finding."""
    return 'define {0} directly instead of aliasing {1}'.format(public_name, private_source)


def _private_source_import_alias_issue(private_source: str, public_name: str) -> str:
    """Render a top-level private-source import alias finding."""
    return (
        'avoid aliasing private import {0} as {1}; import it by its real name or rename '
        'the source symbol'
    ).format(private_source, public_name)


def _private_local_import_alias_issue(public_source: str, private_name: str) -> str:
    """Render a top-level public-source/private-local import alias finding."""
    return (
        'avoid aliasing public import {0} as {1}; import it by its real name or use a '
        'descriptive non-private alias'
    ).format(public_source, private_name)


def _matches_same_name_private_alias(*, public_name: str, private_name: str) -> bool:
    """Return whether public_name aliases the same identifier with a leading underscore."""
    return not public_name.startswith('_') and private_name == '_{0}'.format(public_name)


def _is_private_name(name: str) -> bool:
    """Return whether one symbol name encodes private intent via a leading underscore."""
    return name.startswith('_') and not (name.startswith('__') and name.endswith('__'))


def _attribute_source(value: ast.AST) -> Optional[Tuple[str, str]]:
    """Return one dotted attribute source plus its root name."""
    parts: List[str] = []
    current = value
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if not parts:
        return None
    if not isinstance(current, ast.Name):
        return None
    root_name = current.id
    parts.append(root_name)
    parts.reverse()
    return root_name, '.'.join(parts)


def _private_attribute_source(value: ast.AST) -> Optional[str]:
    """Return dotted private-root attribute source when value aliases a private module handle."""
    source = _attribute_source(value)
    if source is None:
        return None
    root_name, dotted_source = source
    if not _is_private_name(root_name):
        return None
    return dotted_source


def _public_attribute_source(value: ast.AST) -> Optional[str]:
    """Return dotted public-root attribute source when value feeds a fake-private local."""
    source = _attribute_source(value)
    if source is None:
        return None
    root_name, dotted_source = source
    if _is_private_name(root_name):
        return None
    return dotted_source


def _assignment_issue(target_name: str, value: ast.AST) -> Optional[str]:
    """Return a top-level alias-shim message for one assignment target/value pair."""
    if isinstance(value, ast.Name):
        source_name = value.id
        if _is_private_name(target_name):
            if _is_private_name(source_name):
                return None
            return _private_local_assignment_alias_issue(source_name, target_name)
        if _is_private_name(source_name):
            if _matches_same_name_private_alias(
                public_name=target_name,
                private_name=source_name,
            ):
                return _assignment_alias_issue(target_name)
            return _private_source_assignment_alias_issue(source_name, target_name)
        return None
    if _is_private_name(target_name):
        public_source = _public_attribute_source(value)
        if public_source is None:
            return None
        return _private_local_attribute_alias_issue(public_source, target_name)
    private_source = _private_attribute_source(value)
    if private_source is None:
        return None
    return _attribute_alias_issue(target_name, private_source)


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
            if not isinstance(target, ast.Name):
                continue
            public_name = target.id
            issue = _assignment_issue(public_name, node.value)
            if issue is not None:
                issues.append((lineno, issue))
            continue
        if isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or node.value is None:
                continue
            issue = _assignment_issue(node.target.id, node.value)
            if issue is not None:
                issues.append((lineno, issue))
            continue
        if isinstance(node, ast.ImportFrom):
            module_prefix = '.' * int(getattr(node, 'level', 0))
            module_name = getattr(node, 'module', None) or ''
            for alias in node.names:
                local_name = alias.asname
                if local_name is None:
                    continue
                dotted_source = '{0}{1}'.format(module_prefix, module_name)
                import_source = alias.name
                if dotted_source:
                    import_source = '{0}.{1}'.format(dotted_source, import_source)
                if local_name.startswith('_'):
                    if _is_private_name(alias.name):
                        continue
                    issues.append(
                        (lineno, _private_local_import_alias_issue(import_source, local_name))
                    )
                    continue
                if not _is_private_name(alias.name):
                    continue
                issues.append(
                    (lineno, _private_source_import_alias_issue(import_source, local_name))
                )
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = alias.asname
                if local_name is None:
                    continue
                leaf_name = alias.name.rsplit('.', 1)[-1]
                if local_name.startswith('_'):
                    if _is_private_name(leaf_name):
                        continue
                    issues.append(
                        (lineno, _private_local_import_alias_issue(alias.name, local_name))
                    )
                    continue
                if not _is_private_name(leaf_name):
                    continue
                issues.append((lineno, _private_source_import_alias_issue(alias.name, local_name)))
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
