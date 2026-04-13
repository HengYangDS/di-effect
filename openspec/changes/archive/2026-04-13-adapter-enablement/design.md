# Design: Adapter Enablement and IR Substrate

## Goals
- Decouple pipeline logic from engine-specific execution.
- Enable bit-for-bit auditability via CAS-friendly IR.

## Architecture
The IR substrate consists of:
1. **Pipeline IR**: DAG of execution steps.
2. **Audit Envelope**: Wrapper for IR with governance metadata.
3. **Engine Adapter**: Protocol for consuming IR and emitting results.

## Integration
- `di-effect-core` provides the models.
- `di-effect-data` provides the builder and runner.
- `di-effect-db` provides the DuckDB binding.
