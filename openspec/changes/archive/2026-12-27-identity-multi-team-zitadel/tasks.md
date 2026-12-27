# Tasks

## 1. Decision record

- [x] 1.1 Write DR-0087 in the record form. Done when it records Zitadel as the first-phase OIDC
      provider, the Organization-per-team model, the AGPL boundary and the DolphinDB OAuth 2.0
      bridge status, carries decision id DR-0087, status accepted, date 2026-12-27, updates
      DR-0082, and the five sections in order.
- [x] 1.2 Mark DR-0082 as updated in part. Done when it carries DR-0087 under
      `relations.updated_by` and a passage ending with an "(Added to by DR-0087.)" link.
- [x] 1.3 Record DR-0087 in the decision index. Done when `docs/decisions/README.md` shows the
      DR-0082 row updated and a DR-0087 row as Accepted on 2026-12-27, within its line ceiling.

## 2. Kit model

- [x] 2.1 Add the required `team` to `Principal`. Done when a principal of any of the four kinds
      requires a non-empty team and a missing team is refused.
- [x] 2.2 Add the required `team` to `PolicyRule` and `Grant`. Done when a rule without a team is
      refused and `compile_grants` copies the rule's team into every grant.
- [x] 2.3 Scope `AgentReadGateway` to the principal's team. Done when a rule admits only
      principals of its own team and a rule of another team with the same subject does not admit
      a read or list a table.
- [x] 2.4 Add the required `team` to `AuditEvent` and the team filter to `find_audit_records`.
      Done when an audit record carries its team and filters by it.
- [x] 2.5 Add `di_effect_governance.identity.claims`. Done when a pure mapper turns verified OIDC
      claims into one `Principal` with its team and refuses an unknown kind, a missing team and
      an invalid agent actor.

## 3. Tests

- [x] 3.1 Update the existing principals, policy declaration, gateway and audit tests for the
      required team. Done when the existing acceptance tests pass with the new fields.
- [x] 3.2 Add the new acceptance tests named in the spec delta. Done when the principals, policy
      declaration, gateway, audit record and claims tests listed in the delta pass and fail when
      the team check is removed.

## 4. DolphinDB probe

- [x] 4.1 Run a local Zitadel instance and probe DolphinDB 3.00.6 `oauthLogin` against it. Done
      when the evidence records the Zitadel version, the OAuth 2.0 client configuration, the
      DolphinDB configuration, the login outcome and whether the userinfo endpoint returns a
      stable login name; the result names whether a bridge is needed.

## 5. Documentation

- [x] 5.1 Update the governance guide's identity section. Done when it states the team on the
      principal, the claim mapping, the team-scoped gateway and grants and the Zitadel boundary.

## 6. Checks

- [x] 6.1 Run OpenSpec validation and the repository checks. Done when
      `openspec validate --all --strict --json`, the lane format check, lint and the
      governance tests pass on the changed files.
