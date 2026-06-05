# Streaming Examples

`streaming/` owns data-platform examples for event and micro-batch processing.
The public module is a payload runner: `main()` returns `dict[str, object]`.

## Public Example

| File                               | Focus                                                                            |
| ---------------------------------- | -------------------------------------------------------------------------------- |
| [`micro_batch.py`](micro_batch.py) | Kafka-style micro-batches with PIT parity, checkpoints, and monitoring payloads. |

Private `_micro_batch/` holds implementation support for the public module.

## Run

```bash
di-effect repo workflow examples --example examples.data_platform.streaming.micro_batch
```
