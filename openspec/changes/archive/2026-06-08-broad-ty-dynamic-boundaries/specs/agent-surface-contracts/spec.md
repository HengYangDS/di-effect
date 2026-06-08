## MODIFIED Requirements

### Requirement: Terminal Agent Capsule Projects Bounded Contract Context

The terminal architecture MUST expose a bounded agent capsule projection over the existing terminal
architecture contract. The capsule MUST preserve terminal flow, support-claim boundaries, subject
cards, IR family summaries, framework role membranes, first style pilots, and native hot-path
proof-pack summaries without becoming a new semantic authority.

#### Scenario: capsule count validation keeps dynamic payload keys typed

- GIVEN a terminal agent capsule payload is validated from a dynamic JSON-like mapping
- WHEN the validator reads the synchronized `counts` entries
- THEN it MUST narrow the payload to string-key mapping semantics before keyed lookup
- AND Python 3.12 ty validation MUST NOT infer an impossible key type for those lookups
- AND missing `counts` mappings MUST still fail validation
