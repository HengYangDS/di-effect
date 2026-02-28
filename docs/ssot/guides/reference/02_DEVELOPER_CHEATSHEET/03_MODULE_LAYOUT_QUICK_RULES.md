# Module Layout Quick Rules

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

- Scripts/examples: `Main` section contains only `main()` and the `if __name__ == '__main__':`
  guard.

- `main()` returns `int` and is invoked with `raise SystemExit(main())`.

- Helpers, factories, and definitions live outside `Main` (prefer `_` prefix for non-CLI helpers).

- Public = no leading underscore. Scripts/tools should only expose CLI callbacks and `main()`;
  everything else is private.

- Bootstrap sys.path only via `bootstrap_repo_paths(Path(__file__))`; avoid ad-hoc `sys.path` edits.

- Divider spacing: two blank lines before a divider when adjacent to a top-level def/class, one
  blank line otherwise.

- Run RUN-95 after layout work; use `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full scans.

### Script/Example Skeleton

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

---
