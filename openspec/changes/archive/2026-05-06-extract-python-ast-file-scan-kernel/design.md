# Design: extract-python-ast-file-scan-kernel

---

## Context

`python_ast_scan.py` already exists as the repository's pure-AST helper layer. The missing layer is
the adjacent filesystem-backed runtime that turns repo paths into parsed modules and normalized
parse-error issues.

`check_mapping_helper_usage.py` is the clearest hotspot: after policy extraction it still carries
many nearly identical loops that differ only in visitor construction and allowlist filtering. The
duplicated shape is now more expensive than the logic it serves.

---

## Goals / Non-Goals

**Goals:**

- Introduce one shared runtime helper for Python file iteration and parsed-module issue collection.
- Keep `python_ast_scan.py` pure and place filesystem concerns in a separate module.
- Rebase `toml_parser_usage` and `check_mapping_helper_usage.py` onto the shared runtime without
  changing proof semantics.
- Preserve current parse-error wording and stable checker entrypoints.

**Non-Goals:**

- Change policy ownership or checker routing.
- Adopt `libcst`, `ruff` plugin APIs, or another analysis framework in this slice.
- Move all AST-based checks in one batch.

---

## Decisions

- Add `di_effect_tooling.repo.python_ast_files` as the filesystem-backed companion to
  `di_effect_tooling.repo.python_ast_scan`.
- The new module will own:

  - repo-relative Python path iteration with optional extensionless hook support
  - parsed-module records carrying `path`, `rel_path`, `rel_path_text`, `source`, and `tree`
  - shared issue collection that normalizes parse-error reporting

- `di_effect_tooling.repo.toml_parser_usage` will consume the shared issue collector first so
  smaller helper checks benefit immediately.
- `check_mapping_helper_usage.py` will keep its proof logic local, but delegate path iteration and
  parse/dispatch boilerplate to the shared runtime.

---

## Risks / Trade-offs

- One more shared helper can become an abstraction sink. Mitigation: keep the module narrow to path
  iteration, parse, and issue collection only.
- `check_mapping_helper_usage.py` still remains large after this slice. Mitigation: this batch
  removes the duplicated runtime shell first so subsequent semantic extraction has a cleaner base.

---

## Migration Plan

- Add the new shared Python AST file-scan helper and unit tests.
- Rebase `toml_parser_usage` on the shared helper and confirm docs TOML proof still passes.
- Rebase `check_mapping_helper_usage.py` on the shared helper and collapse repeated collector loops.
- Run focused tests plus OpenSpec validation.
