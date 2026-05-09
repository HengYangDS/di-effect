"""Module-layout skeleton rendering helpers.

Responsibility: render new Python module skeletons from module-layout policy.
Usage: command surfaces call `render_module_scaffold` after resolving paths and policy.
Boundary: skeleton rendering only; filesystem writes and CLI reporting stay in command modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.layout.package_boundary import package_boundary_title
from di_effect_tooling.repo.layout.package_boundary import render_package_boundary_text
from di_effect_tooling.repo.module_layout.normalization.sections.ordering import reorder_sections
from di_effect_tooling.repo.module_layout.rules.constants import DIVIDER_LINE

# ============================================================================
# Types and Constants
# ============================================================================

SUPPORTED_MODULE_SCAFFOLD_KINDS = ('library', 'script', 'cli', 'package-boundary')
_KIND_CONTEXTS = {
    'library': 'library',
    'script': 'script',
    'cli': 'package_cli',
    'package-boundary': 'package_boundary',
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class ModuleScaffoldSpec:
    """Resolved scaffold request."""

    kind: str
    context: str
    title: str
    public_symbols: Tuple[str, ...]


def module_scaffold_context(kind: str) -> str:
    """Return the module-layout context for one scaffold kind."""
    normalized = normalize_module_scaffold_kind(kind)
    return _KIND_CONTEXTS[normalized]


def normalize_module_scaffold_kind(raw_kind: object, path: Optional[Path] = None) -> str:
    """Return a supported scaffold kind."""
    if path is not None and path.name == '__init__.py':
        return 'package-boundary'
    kind = str(raw_kind or '').strip().lower().replace('_', '-')
    if kind in SUPPORTED_MODULE_SCAFFOLD_KINDS:
        return kind
    return 'library'


def normalize_public_symbols(values: Sequence[object]) -> Tuple[str, ...]:
    """Return stable public symbol names."""
    symbols: List[str] = []
    for value in values:
        token = str(value or '').strip()
        if not token or token.startswith('_') or token in symbols:
            continue
        symbols.append(token)
    return tuple(symbols)


def render_module_scaffold(
    path: Path,
    *,
    schema: dict,
    kind: str,
    public_symbols: Sequence[object] = (),
) -> str:
    """Render one governed Python module scaffold."""
    spec = _resolve_spec(path, kind=kind, public_symbols=public_symbols)
    if spec.kind == 'package-boundary':
        return render_package_boundary_text(spec.title)
    sections, issues = reorder_sections(
        _section_content(spec),
        spec.context,
        schema,
    )
    if issues:
        joined = ', '.join(issues)
        raise ValueError(f'Unable to render module scaffold for {spec.context}: {joined}')
    return '\n'.join(_render_skeleton_sections([_docstring(spec.title)], sections)) + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_spec(
    path: Path,
    *,
    kind: str,
    public_symbols: Sequence[object],
) -> ModuleScaffoldSpec:
    normalized_kind = normalize_module_scaffold_kind(kind, path)
    return ModuleScaffoldSpec(
        kind=normalized_kind,
        context=module_scaffold_context(normalized_kind),
        title=package_boundary_title(path)
        if normalized_kind == 'package-boundary'
        else _module_title(path),
        public_symbols=normalize_public_symbols(public_symbols),
    )


def _section_content(spec: ModuleScaffoldSpec) -> List[Tuple[str, List[str]]]:
    sections: List[Tuple[str, List[str]]] = [('Imports', ['# Add imports here.'])]
    if spec.kind == 'cli':
        sections.append(('CLI', ['# Add command wiring here.']))
    if spec.public_symbols:
        sections.append(('Public API', _public_symbol_lines(spec.public_symbols)))
    if spec.kind in {'script', 'cli'}:
        sections.extend(
            [
                ('Main', _main_lines()),
                ('Entrypoint', _entrypoint_lines()),
            ]
        )
    if spec.kind == 'library' and not spec.public_symbols:
        sections.append(('Private Helpers', ['# Add module-local private helpers here.']))
    return sections


def _render_skeleton_sections(
    prefix: List[str],
    sections: List[Tuple[str, List[str]]],
) -> List[str]:
    output = _strip_blank_edges(prefix)
    for name, lines in sections:
        if output:
            while output and output[-1].strip() == '':
                output.pop()
            output.append('')
        output.extend([DIVIDER_LINE, f'# {name}', DIVIDER_LINE])
        body = _strip_blank_edges(lines)
        if body:
            output.append('')
            output.extend(body)
    return output


def _strip_blank_edges(lines: Sequence[str]) -> List[str]:
    output = [str(line).rstrip() for line in lines]
    while output and not output[0].strip():
        output.pop(0)
    while output and not output[-1].strip():
        output.pop()
    return output


def _docstring(title: str) -> str:
    return (
        f'"""{title}.\n\n'
        'Responsibility: TODO define the module responsibility.\n'
        'Usage: TODO describe the intended import or command usage.\n'
        'Boundary: TODO state what this module must not own.\n'
        '"""'
    )


def _public_symbol_lines(public_symbols: Tuple[str, ...]) -> List[str]:
    lines: List[str] = []
    for index, symbol in enumerate(public_symbols):
        if index:
            lines.extend(['', ''])
        lines.extend(
            [
                f'def {symbol}() -> None:',
                f'    """TODO implement {symbol}."""',
                '    raise NotImplementedError',
            ]
        )
    return lines


def _main_lines() -> List[str]:
    return [
        'def main() -> int:',
        '    """Run the command."""',
        '    return 0',
    ]


def _entrypoint_lines() -> List[str]:
    return [
        "if __name__ == '__main__':",
        '    raise SystemExit(main())',
    ]


def _module_title(path: Path) -> str:
    stem = path.stem if path.name != '__init__.py' else path.parent.name
    return stem.replace('_', ' ').replace('-', ' ').title()
