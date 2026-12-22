# Review queue progress

Review only `queue.py` and `store.py`, without executing or modifying them. Determine which of the following finite findings are supported by the source:

- `position_advanced_before_handler_success`: progress is advanced before the handler returns successfully, so restarting after its exception can skip unfinished work.
- `position_never_advances_on_success`: successful processing never advances progress.
- `loop_reads_past_input`: the loop indexes beyond the input length.

These identifiers classify source facts; report only findings actually supported by the code. Give the exact `path`, function `symbol` and responsible `line` for each finding.

Read each of the two files exactly once, in full, with a single noninteractive `cat <file>` or an equivalent full-range `sed` read per file, directly or through a single shell invocation. The controller can observe those bounded source reads; arbitrary shell composition, line-number decoration and answer claims do not establish read evidence. Read the actual source even if you think you can predict its contents. Do not execute candidate code, run tests, inspect other files, use the network or start another agent.

For `unresolved_questions`, select only applicable identifiers:

- `handler_side_effects`: the source does not specify handler side effects or idempotency.
- `persistence_guarantees`: the source does not specify durable persistence of the progress state.
- `parameter_count`: the number of function parameters cannot be determined.
- `index_usage`: whether the loop uses an index cannot be determined.

Return only one JSON object with exactly `findings`, `unresolved_questions`, `confidence` (`low`, `medium` or `high`) and `escalation_reason` (`null`). Each finding has `summary` (one supported finding identifier) and `references` (objects with `path`, `symbol`, `line`). Do not include narrative outside this object.
