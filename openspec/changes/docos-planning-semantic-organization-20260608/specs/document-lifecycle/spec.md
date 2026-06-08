# document-lifecycle Delta

## ADDED Requirements

### Requirement: Planning Sediment Belongs To Owning Domains

Active governed planning material MUST move to the narrowest owning documentation domain once its
current role is known, while `docs/planning/` preserves historical planning evidence and transition
routing.

#### Scenario: active execution contracts do not remain under planning

- GIVEN a governed document can guide current operational execution
- WHEN it is no longer a rough planning packet
- THEN it MUST live under the owning operations or reference domain
- AND `docs/planning/` MUST link to that authority instead of preserving a duplicate live authority

#### Scenario: historical planning packets remain discoverable

- GIVEN a planning document is retained for traceability only
- WHEN registry and navigation surfaces describe it
- THEN its state MUST be historical or archived
- AND the planning index MUST present it as evidence rather than current action authority
