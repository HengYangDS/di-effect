# Design: CLI Cyclopts Scoped Contract Test Fix

---

## Decision

The generic contract test in `test_root_issue.py` remains valid for modules whose public `main`
object is a `ScopedIssueCheck`. JSON rendering no longer matches that shape after migration, so it
is tested in its semantic owner file instead:

```text
tests/unit/di_effect_tooling/repo/policy/checks/cli/rendering/test_json.py
```

That owner test now proves two things:

- `_SCOPED_CHECK` is still the shared scoped lifecycle declaration.
- public Cyclopts `main` passes changed-scope arguments into that lifecycle.

## Boundary

The fix does not change runtime code. It updates proof ownership so full Python lanes test the
intended post-migration shape rather than enforcing the retired public `main` shape.
