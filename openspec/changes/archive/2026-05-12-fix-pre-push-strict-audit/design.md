# Design: Fix Pre-Push Strict Audit

---

## Context

The pre-push gate runs a full policy lane for governance-sensitive changes before mutating protected
remote branches. That lane includes strict quality profile audits. A branch publication attempt
failed locally because strict Ruff rejected explicit dynamic typing and missing annotations in the
MCP smoke command/test surface.

---

## Decisions

- Use concrete runtime types for MCP smoke command configuration inputs where local model classes
  already exist.
- Keep tests typed with `pytest.MonkeyPatch`, explicit fake-command signatures, and local casts at
  assertion boundaries instead of broad `Any`.
- Keep the generated quality tooling inventory synchronized with the command surface graph.
- Preserve the existing branch publication policy. The fix makes the policy pass; it does not weaken
  the policy.

---

## Validation

- Run focused Ruff format/check on changed Python files.
- Run `di-effect repo check quality strict-audits --no-cache --continue-on-failure`.
- Run focused tests for MCP smoke command, repo command routing, startup bootstrap, and env command
  surfaces.
- Run working-tree changed tests before closeout.
