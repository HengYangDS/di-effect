## ADDED Requirements

### Requirement: DolphinDB Scripts Receive Their Inputs By Name

A DolphinDB script that the adapter runs MUST receive a parameter mapping that is not empty as the
dictionary variable `params` and a sink's data as the table variable `data`, uploaded through the
client before the run and removed from the session after it. The adapter MUST NOT pass a mapping to
the client as a positional argument. A run whose script returns no value MUST be a successful run;
only a caller that needs a value MAY treat a missing one as an error.

#### Scenario: a script without a result succeeds

- GIVEN a DolphinDB script whose last statement assigns a variable or undefines one
- WHEN the adapter runs it
- THEN the run MUST succeed and return no value

#### Scenario: a script reads its parameters by key

- GIVEN a parameter mapping that holds `ddb.target.table`
- WHEN the adapter runs a script with it
- THEN the script MUST read the value as `params["ddb.target.table"]`
- AND after the run the session MUST hold no variable `params`

#### Scenario: the sink hands its rows to the script

- GIVEN a DolphinDB sink with a client and a list of row mappings
- WHEN the sink writes
- THEN its script MUST receive the rows as the table `data`
- AND a read of the target table after the write MUST return those rows

#### Scenario: a sink without rows runs no script

- GIVEN a DolphinDB sink with a client and an empty list of rows
- WHEN the sink writes
- THEN it MUST run no script and report zero rows written

#### Scenario: a source needs a value

- GIVEN a DolphinDB source whose script returns no value
- WHEN the source reads
- THEN the read MUST fail with an error that names the missing result
