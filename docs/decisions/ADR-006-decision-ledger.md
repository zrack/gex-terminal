# ADR 006 · Derive the ledger from completed decisions

**Accepted for 0.9.0.** Read the 0.8 personal receipt format in place.
Keep the original evaluation immutable. A separate journal binds each note
and UTC timestamp to a decision ID and receipt hash. This avoids a second
score store, schema migration, or changes to sealed study receipts. A bounded
scan on demand costs more than querying an index and keeps recovery simple.

Validate the nested display and outcome fields, checksums and any present
locks. Count malformed items and pending cases separately. Assign eligibility
before filters by earliest first lock among completed decisions per market,
Pacific session day and source class. A late completion may change which
review counts. Retain repeats for inspection. Show both assignment and
availability. Withhold net where coverage or integrity is incomplete.

Use the existing local capability boundary. Keep the ledger closed during
a blind decision in the current tab. Disk access and the operator remain
trusted. A private export carries completed records and notes only. Restore
validates and reproduces the records in staging before writing a new private
directory. No archive paths are used. A full backup remains necessary to
resume pending work. Numerical replay still requires the matching inputs and
build. No provider or study gates change.
