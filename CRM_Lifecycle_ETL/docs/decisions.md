# Decisions and operations

## Cleaning and assumptions
- Trim text; lowercase emails and validate their basic format. Strip phone punctuation and accept 10–15 digits (not proof of ownership or country validity). Retain leads with at least one valid contact method. Invalid optional fields are recorded in the reject audit with action retained.
- Match only valid normalized email, not names or phones. First usable source row is canonical; duplicate lead IDs are rejected and duplicate emails are merged. Child IDs are remapped before loading. First valid child ID wins. Conflicting duplicate attributes are not reconciled; raw rows remain in the audit. Missing company size is treated as zero for routing, unknown country as Unknown.
- Parse dates using the dictionary formats, including day-first slash dates. Reject future actual events and invalid dates; allow future expected close dates and contract ends. Amounts are nonnegative, assumed to be in one currency. Lifetime value is total historical order revenue, not forecast profit.
- An unresolved ticket means Open, Pending or Escalated. The latest contract end determines renewal/lapse; first order determines onboarding. A closed-won opportunity without an order is not a customer. SQL-or-better includes SQL, open opportunities and all customer stages. These are assumptions, not confirmed business policy.
- Rejects includes quarantined, merged and retained rows; it is an audit, not just a count of removed records. No rejected records are deleted from the original extracts. The SQLite database uses unique indexes and checks child links before publishing; it is a snapshot, not a historical warehouse.

## Nightly production
Schedule the pipeline after all five exports arrive (for example at 2 AM using cron or Task Scheduler). Validate file freshness, schema, counts, rejected percentage, unique IDs, child references and queue totals. Compare with previous successful runs and alert the owner for missing files, unexpected count changes or high reject rates. Stop publication on failure and keep the last successful snapshot. In production, publish database and all queues together from a staging directory; this demo replaces the database first and then writes queues, so queue publication is not atomic.

For a rule change, store thresholds and weights with a rule version and effective date. Keep append-only daily routing snapshots keyed by date, lead ID and rule version. Apply new rules to future snapshots without changing old results. This demo uses a fixed date and replaces the current snapshot; history/versioning is a proposed production improvement.

With more time: add schema constraints, stronger phone validation, duplicate conflict review, incremental loads, automated monitoring and snapshot history.
