# Module Layout Quick Rules

- **Status**: Active

- **Last Updated**: 2026-03-02

- **Reference map**: [Developer Cheat Sheet](../02_DEVELOPER_CHEATSHEET.md)

- Section headers are a closed, context-specific vocabulary. Canonical names and order live in
  `rules/lint/module_layout.schema.json`.

- Use exact Title Case names; header names are case-sensitive. Allowed alias: `Types & Constants`
  -> `Types and Constants`.

- New headers require schema + rules updates; do not invent new header names in code.

- Header order (canonical):

| Context                           | Header order                                                                                                                                                                |
| --------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Library (packages/)               | Imports -> Type Checking -> Dependency Guard -> Local Imports -> Exports -> Types and Constants -> Exceptions -> Protocols -> Public API -> Private Helpers -> Module State |
| Entrypoint (packages/ entrypoint) | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Module State -> Main                               |
| Script (scripts/)                 | Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants -> Config -> CLI -> Public API -> Helpers -> Definitions -> Tests -> Module State -> Main       |
| Tool (tools/)                     | same as Script                                                                                                                                                              |
| Example (examples/)               | same as Script                                                                                                                                                              |
| Test (tests/)                     | Imports -> Type Checking -> Test Data -> Fixtures -> Fakes -> Helpers -> Tests -> Module State                                                                              |

- Section header names are strict: library modules use `Private Helpers`;
  entrypoints/scripts/tools/examples/tests use `Helpers` (do not mix).

- Unknown headers are violations in library/entrypoint/script/tool/test/example modules.

- No composite or catch-all headers (no "Imports & Config", "Misc", or "Utilities").

- Exports live only in `Exports` (`__all__` stays there; never in `Public API`).

- Exceptions, Protocols, and Types always stay in their own sections, even if public.

- When dividers are present, `__all__` must be defined inside `Exports`, and `Exports` contains no
  other top-level statements.

- Public API is behavior only (functions/classes), not constants or type aliases.

- Entrypoints/scripts/tools/examples: `Main` section contains only `main()` and the
  `if __name__ == '__main__':`
  guard.

- `main()` returns `int` and is invoked with `raise SystemExit(main())`.

- Helpers, factories, and definitions live outside `Main` (prefer `_` prefix for non-CLI helpers).

- Public = no leading underscore. Scripts/tools should only expose CLI callbacks and `main()`;
  everything else is private.

- Module State is runtime/mutable state only; constants and config defaults are not Module State.

- Bootstrap sys.path only via `bootstrap_repo_paths(Path(__file__))`; avoid ad-hoc `sys.path` edits.

- Divider blocks are `# ============================================================================`,
  `# Section Name`, and `# ============================================================================`.

- No blank lines between divider lines.

- Divider spacing: two blank lines before a divider when adjacent to a top-level def/class, one
  blank line otherwise.

- No empty or repeated section headers.

- If reordering or spacing would be noisy, use
  `python -m scripts.maintenance.normalize_module_layout --apply`.

- Run RUN-95 after layout work; use `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full scans.

## Script/Example Skeleton

```python
"""Short module summary."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _helper(path: Path) -> None:
    _ = path


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    _helper(Path("."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
