# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Strict Push Command Text Uses Command-Plane Registry Builders

Strict push proof lanes MUST derive public command display text in changed command surfaces from the
tracked command-plane registry rather than hard-coded command strings.

#### Scenario: strict push command-literal repair keeps parser text registered

- GIVEN a changed command surface needs default parser command text
- WHEN strict branch publication evaluates command-literal governance
- THEN that command text MUST be built from the registered semantic tool id
- AND the public command path MUST remain synchronized with the command-plane registry

#### Scenario: transition workcell parser text uses registry builder

- GIVEN `di-effect repo transition workcell` is registered as semantic tool id
  `repo.transition.workcell`
- WHEN the transition workcell CLI prepares its default parser command name
- THEN it MUST build the display text from the command-plane registry builder for that tool id
- AND it MUST NOT hard-code the public command string in the command surface

#### Scenario: agentic transition command text uses registry builders

- GIVEN agentic long-run and transition-pack command surfaces are registered on the command plane
- WHEN parser defaults or bounded context payloads expose public command text
- THEN they MUST build that text from the registered semantic tool id
- AND full command-literal governance MUST pass without command-text exceptions for those surfaces

#### Scenario: transition continuation payload command text uses registry builders

- GIVEN transition explain, plan, template, or readiness payloads expose registered public command
  invocations as next actions or context refs
- WHEN those payloads render command text for humans or agents
- THEN the command text MUST be built from the registered semantic tool id
- AND manual string assembly MUST NOT be the source of public command truth
