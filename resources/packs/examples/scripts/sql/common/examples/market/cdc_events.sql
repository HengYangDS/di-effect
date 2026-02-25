-- CDC events (example)
SELECT
  event_id,
  source_table,
  op,
  pk,
  source_ts,
  source_seq,
  payload
FROM cdc_events
WHERE source_ts >= :start_ts
  AND source_ts < :end_ts
ORDER BY source_ts, source_seq;
