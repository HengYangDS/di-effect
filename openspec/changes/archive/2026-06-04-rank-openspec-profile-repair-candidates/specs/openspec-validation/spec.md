## ADDED Requirements

### Requirement: Routing Signals Publish Profile Repair Candidates

Repository OpenSpec routing-signal evidence MUST publish advisory profile-repair candidates derived
from facet pressure while preserving full raw pressure evidence.

#### Scenario: facet pressure creates review candidates

- GIVEN routing-signal evidence contains decision-axis pressure or recommendation pressure
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include profile repair candidates with action, target surface, priority,
  capability, axis, entry counts, active counts, and proposal paths
- AND the original facet-pressure rows MUST remain available as raw evidence

#### Scenario: unused declared axes create registry review candidates

- GIVEN the tracked facet registry declares a dynamic facet axis
- AND scanned proposal history contains no usage for that axis
- WHEN routing-signal evidence is generated
- THEN the payload MUST include an advisory registry-retention review candidate for that axis
- AND the candidate MUST NOT remove or rewrite the registry entry automatically

#### Scenario: Markdown stays bounded while JSON stays complete

- GIVEN profile repair candidate evidence contains more rows or proposal paths than are useful for
  routine review
- WHEN routing-signal Markdown is rendered
- THEN the Markdown output MAY limit displayed candidates and proposal paths
- AND the JSON payload MUST retain the complete candidate evidence
