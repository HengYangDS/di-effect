# Design: policy-mcp-auth-fallback-constant-residue

---

## Decision

Policy constants no longer export MCP auth fallback environment keys. The fallback was already
retired at the command surface, so retaining policy env names creates split authority without a
runtime consumer.

Residue-boundary now treats policy constants and environment keys containing the retired MCP auth
fallback marker as active-source residue.

---

## Rejected Alternatives

- Keep the constants as inert documentation of old environment keys.

  Rejected because inactive constants make a retired fallback look like supported policy
  configuration.

- Leave active operational examples unchanged as historical evidence.

  Rejected because these blueprint files are active operator guidance. Historical evidence belongs
  in archive records, not current invocation examples.
