# Design: Bounded Session Output

---

## Decision

Reuse the existing agent guide contract instead of introducing another reporting policy. The tracked
contract already binds `rules/agents/agents.md` to required reporting markers, and
`di-effect control-plane check guide` is already part of rule-surface validation.

The new contract marker shifts the invariant from "every response has comprehensive Next Steps" to
"session output is state-sensitive":

- completed work reports completion evidence, decisions, residual risks, and blockers;
- blocked work reports progress plus the minimal question set;
- planning or residual work reports bounded next steps tied to real remaining work;
- completed closeout does not invent a roadmap solely to satisfy formatting.

---

## Boundary

- Machine proof artifacts that have required `next_steps` fields remain unchanged because they are
  workflow artifacts, not user-facing final messages.
- Rules remain execution interfaces over Tao, SSOT, directives, and checked policy.
- The change does not alter control-plane task lifecycle, Git branch roles, or CI observation
  requirements.

---

## Validation

- Contract-policy tests prove the loaded reporting marker uses state-sensitive closure wording and
  no longer requires the old unconditional Next Steps marker.
- `di-effect control-plane check guide` proves rules and
  `.config/tooling/repo/agent_guide_contract.toml` remain synchronized.
- Documentation checks prove the touched rules/docs remain valid Markdown and link-clean.
