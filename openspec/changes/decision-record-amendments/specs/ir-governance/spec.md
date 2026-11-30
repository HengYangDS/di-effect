## MODIFIED Requirements

### Requirement: Substrait Logical Boundary

The target architecture contract of the quant platform MUST declare Substrait as a logical query
artifact only, and DolphinDB execution as DolphinDB-native artifacts; validating the contract MUST
report a target that declares otherwise. No Substrait plan is built: the stored logical query IR
records the SQL steps in the format `sql.steps`.

#### Scenario: substrait remains logical only

- GIVEN the target architecture contract of the quant platform
- WHEN the contract is validated
- THEN a logical query artifact other than `substrait.logical` MUST be reported
- AND a warehouse execution artifact other than the DolphinDB-native one MUST be reported, so that
  no target declares DolphinDB to execute Substrait directly
