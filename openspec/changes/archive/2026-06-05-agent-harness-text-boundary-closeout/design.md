# Design: agent-harness-text-boundary-closeout

---

## Boundary

The change is a closeout repair for the existing external vocabulary drift guard. It changes the
text-reading primitive only; the source map, target selection, term selection, and diagnostic
contract remain unchanged.

---

## Text IO

The drift guard needs line-numbered inspection over a small set of authority files. The correct
boundary is the shared `read_lines` helper because the checker does not need whole-text access for
that loop.

---

## Non-Goals

- Do not add a new harness vocabulary registry.
- Do not change agent harness map schema.
- Do not alter the Cyclopts pilot command set.
