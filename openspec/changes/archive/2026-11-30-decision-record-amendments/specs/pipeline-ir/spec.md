## REMOVED Requirements

### Requirement: Substrait-Based Logical Query IR

**Reason**: Target design. No Substrait plan is built: the logical query IR records the SQL steps in
the format `sql.steps`, and a Substrait plan would join as a format of its own (decision 8, item 24).

**Migration**: None. DR-0037 records the target, and the docstring of `ir/query/logical.py` says where
Substrait would join.
