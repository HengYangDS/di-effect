"""Fail on public names that alias private implementations via top-level alias indirection."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_SCAN_ROOTS
from di_effect_tooling.repo.paths.strings import relative_posix_path_or_empty
from di_effect_tooling.repo.python_ast.files import has_python_shebang
from di_effect_tooling.repo.python_ast.files import iter_repo_python_paths
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Public/private alias boundary'
DEFAULT_COMMAND = build_command_plane_tool_text(
    'repo.check.governance.public-private-alias-boundary'
)
CHECK_DESCRIPTION = 'Fail on governed Python surfaces that alias private implementations via top-level alias indirection.'
_SCAN_ROOTS = (
    Path('packages'),
    Path('tests'),
    Path('tools'),
    Path('examples'),
    Path('.githooks'),
)
_GIT_SCAN_PATHSPECS = tuple(path.as_posix() for path in _SCAN_ROOTS)
_GIT_EXTENSIONLESS_GITHOOK_PATHSPECS = tuple(
    path.as_posix() for path in GITHOOK_EXTENSIONLESS_ENTRYPOINT_PATHS
)
SCAN_SUFFIXES = ('.py',)

# ============================================================================
# Private Helpers
# ============================================================================


def _iter_scan_paths(root: Path) -> List[Path]:
    if not (root / '.git').exists():
        return _iter_filesystem_scan_paths(root)
    git_python_paths = git_ls_files(
        root,
        _GIT_SCAN_PATHSPECS,
        include_untracked=True,
        suffixes=SCAN_SUFFIXES,
    )
    git_githook_paths = git_ls_files(
        root,
        _GIT_EXTENSIONLESS_GITHOOK_PATHSPECS,
        include_untracked=True,
        suffixes=None,
    )
    if git_python_paths is None or git_githook_paths is None:
        return _iter_filesystem_scan_paths(root)
    found = {}
    for path in git_python_paths:
        rel = relative_posix_path_or_empty(root, path)
        if not rel:
            continue
        found[rel] = path
    for path in git_githook_paths:
        rel = relative_posix_path_or_empty(root, path)
        if not rel or not has_python_shebang(path):
            continue
        found.setdefault(rel, path)
    return [found[key] for key in sorted(found)]


def _iter_filesystem_scan_paths(root: Path) -> List[Path]:
    return sorted(
        iter_repo_python_paths(
            root,
            _SCAN_ROOTS,
            include_extensionless_roots=GITHOOK_EXTENSIONLESS_SCAN_ROOTS,
        ),
        key=lambda item: item.as_posix(),
    )


def _assignment_alias_issue(public_name: str) -> str:
    return f'define {public_name} directly instead of aliasing _{public_name}'


def _private_source_assignment_alias_issue(private_source: str, public_name: str) -> str:
    return f'avoid aliasing private name {private_source} as {public_name}; define {public_name} directly or rename the source symbol'


def _private_local_assignment_alias_issue(public_source: str, private_name: str) -> str:
    return (
        f'avoid aliasing public name {public_source} as {private_name}; use the source symbol directly or keep a '
        'descriptive non-private name'
    )


def _private_local_attribute_alias_issue(public_source: str, private_name: str) -> str:
    return (
        f'avoid aliasing public attribute {public_source} as {private_name}; use the source attribute directly or keep a '
        'descriptive non-private name'
    )


def _attribute_alias_issue(public_name: str, private_source: str) -> str:
    return f'define {public_name} directly instead of aliasing {private_source}'


def _private_source_import_alias_issue(private_source: str, public_name: str) -> str:
    return (
        f'avoid aliasing private import {private_source} as {public_name}; import it by its real name or rename '
        'the source symbol'
    )


def _private_local_import_alias_issue(public_source: str, private_name: str) -> str:
    return (
        f'avoid aliasing public import {public_source} as {private_name}; import it by its real name or use a '
        'descriptive non-private alias'
    )


def _matches_same_name_private_alias(*, public_name: str, private_name: str) -> bool:
    return not public_name.startswith('_') and private_name == f'_{public_name}'


def _is_private_name(name: str) -> bool:
    return name.startswith('_') and not (name.startswith('__') and name.endswith('__'))


def _attribute_source(value: ast.AST) -> Optional[Tuple[str, str]]:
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
    source = _attribute_source(value)
    if source is None:
        return None
    root_name, dotted_source = source
    if not _is_private_name(root_name):
        return None
    return dotted_source


def _public_attribute_source(value: ast.AST) -> Optional[str]:
    source = _attribute_source(value)
    if source is None:
        return None
    root_name, dotted_source = source
    if _is_private_name(root_name):
        return None
    return dotted_source


def _has_main_guard(tree: ast.AST) -> bool:
    body = getattr(tree, 'body', ())
    if not isinstance(body, list):
        return False
    for node in body:
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if not isinstance(test, ast.Compare):
            continue
        if not isinstance(test.left, ast.Name) or test.left.id != '__name__':
            continue
        if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
            continue
        if len(test.comparators) != 1:
            continue
        comparator = test.comparators[0]
        if isinstance(comparator, ast.Constant) and comparator.value == '__main__':
            return True
    return False


def _main_import_alias_issue(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.ImportFrom):
        for alias in node.names:
            if alias.asname == 'main' and alias.name != 'main':
                return (
                    'do not alias imported callables to main in executable surfaces; import the '
                    'canonical callable directly'
                )
        return None
    if not isinstance(node, ast.Import):
        return None
    for alias in node.names:
        if alias.asname == 'main':
            return (
                'do not alias imported modules or callables to main in executable surfaces; '
                'call the canonical surface directly'
            )
    return None


def _main_assignment_alias_issue(target_name: str, value: ast.AST) -> Optional[str]:
    if target_name != 'main' or not isinstance(value, (ast.Name, ast.Attribute)):
        return None
    return (
        'do not bind main via alias assignment in executable surfaces; define main() or call '
        'the canonical callable directly'
    )


def _assignment_issue(target_name: str, value: ast.AST) -> Optional[str]:  # noqa: PLR0911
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


def _iter_module_issues(tree: ast.AST) -> List[Tuple[int, str]]:  # noqa: C901, PLR0912, PLR0915
    issues: List[Tuple[int, str]] = []
    body = getattr(tree, 'body', ())
    if not isinstance(body, list):
        return issues
    has_main_guard = _has_main_guard(tree)
    for node in body:
        lineno = int(getattr(node, 'lineno', 1))
        if isinstance(node, ast.Assign):
            if len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name):
                continue
            public_name = target.id
            if has_main_guard:
                issue = _main_assignment_alias_issue(public_name, node.value)
                if issue is not None:
                    issues.append((lineno, issue))
                    continue
            issue = _assignment_issue(public_name, node.value)
            if issue is not None:
                issues.append((lineno, issue))
            continue
        if isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or node.value is None:
                continue
            if has_main_guard:
                issue = _main_assignment_alias_issue(node.target.id, node.value)
                if issue is not None:
                    issues.append((lineno, issue))
                    continue
            issue = _assignment_issue(node.target.id, node.value)
            if issue is not None:
                issues.append((lineno, issue))
            continue
        if isinstance(node, ast.ImportFrom):
            if has_main_guard:
                issue = _main_import_alias_issue(node)
                if issue is not None:
                    issues.append((lineno, issue))
                    continue
            module_prefix = '.' * int(getattr(node, 'level', 0))
            module_name = getattr(node, 'module', None) or ''
            for alias in node.names:
                local_name = alias.asname
                if local_name is None:
                    continue
                dotted_source = f'{module_prefix}{module_name}'
                import_source = alias.name
                if dotted_source:
                    import_source = f'{dotted_source}.{import_source}'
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
            if has_main_guard:
                issue = _main_import_alias_issue(node)
                if issue is not None:
                    issues.append((lineno, issue))
                    continue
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
    issues: List[str] = []
    for path in _iter_scan_paths(root):
        if not path.is_file():
            continue
        rel = relative_posix_path_or_empty(root, path)
        if not rel:
            continue
        text = read_text(path, encoding='utf-8')
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError:
            continue
        for lineno, message in _iter_module_issues(tree):
            issues.append(f'{rel}:{lineno}: {message}')
    return issues


# ============================================================================
# Module State
# ============================================================================

CLI_CHECK = RootIssueCheck(
    CHECK_TITLE,
    collect_issues=_collect_issues,
    usage=DEFAULT_COMMAND,
    description=CHECK_DESCRIPTION,
)
