## MODIFIED Requirements

### Requirement: Repo Asset Identity Is Typed And Path-Independent

The repository MUST assign canonical identity through typed asset IDs and declared asset kinds
rather than by inferring identity directly from mutable paths or by preserving path-shaped
compatibility aliases.

#### Scenario: repo ontology live spec uses repository Markdown formatting

- GIVEN protected branch pre-push reports the repo ontology live spec as not formatted
- WHEN the drift is repaired
- THEN maintainers MUST run `di-effect docs format markdown` on that live spec file
- AND the repair MUST preserve existing repo ontology requirement semantics
