# Design: Skill Evidence Text Residual Routing

---

## Boundary

This change extends existing scanner interpretation only. It does not add a new skill, new backlog
surface, new parser dependency, or remote GitLab mutation path. The scanner remains a bounded reader
of retained evidence, and the activation contract remains the skill ownership SSOT.

---

## Decisions

1. Textual residuals route to existing owners only when the phrase names a concrete operational
   residual.

   - Vale/prose duplicate output maps to `di-effect-quality-gate-triage`.
   - GitLab project surface gaps map to `di-effect-repo-infrastructure-governance`.
   - Generic skill-discovery commentary continues to map to the portfolio `evaluate` meta family.

1. Chronicle projection includes `note` as well as `notes`.

   - Current Chronicle rows already contain singular `payload.note`.
   - Adding the field keeps bounded projection semantics and avoids full-stream text reads.

1. MCP smoke event JSONL paths are classified by path shape.

   - Existing exact known paths remain valid.
   - `var/tools/mcp/**/mcp_servers/events.jsonl` is the same MCP service-evidence stream family.
   - Exact volatile byte counts stay limited to projection candidates.

---

## Risks

- Over-broad text matching could create noise. The implementation therefore requires both a concrete
  tool/domain token and an issue token for existing-skill residual routing.
- GitLab project-surface evidence is local retained evidence only. Remote GitLab settings are still
  proved through explicit provider checks or manual operator evidence outside this scanner path.

---

## Validation

- Focused opportunity tests for text residual routing, Chronicle `note`, and MCP smoke stream
  storage classification.
- `skill-proof --check --fail-on-findings` and `skill-scan --check`.
- OpenSpec validate/archive checks and changed-scope policy.
