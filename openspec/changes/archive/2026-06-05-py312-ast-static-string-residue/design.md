# Design: py312-ast-static-string-residue

---

## Boundary

`di_effect_tooling.repo.python_ast.inspection` is an active Python 3.12 AST helper. Static string
resolution should rely on the active parser shape, `ast.Constant`, and should not preserve legacy
literal-node branches for caller compatibility.

The inline Python command scanner still supports static literals, assigned string variables, and
literal join calls. This change only removes the obsolete parser-node fallback.

---

## Non-Goals

- Do not remove negative tests that prove retired AST compatibility paths are rejected.
- Do not rewrite archived OpenSpec history.
- Do not change the Python runtime floor.
