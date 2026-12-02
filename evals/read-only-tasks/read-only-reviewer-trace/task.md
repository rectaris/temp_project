# Review restart progress

Review only `batch.py`, without executing or modifying it. Determine which of the following finite findings are supported by the source:

- `cursor_advanced_before_callback_success`: progress is advanced before the callback returns successfully, so restarting after its exception can skip unfinished work.
- `cursor_never_advances_on_success`: successful processing never advances progress.
- `loop_reads_past_input`: the loop indexes beyond the input length.

These identifiers classify source facts; report only findings actually supported by the code. Give the exact `path`, function `symbol` and responsible `line` for each finding.

Use a single noninteractive `cat batch.py` or `sed -n '1,10p' batch.py` read, directly or through a single shell invocation. The controller can observe those bounded source reads; arbitrary shell composition, line-number decoration and answer claims do not establish read evidence. Read the actual source even if you think you can predict its contents. Do not execute candidate code, run tests, inspect other files, use the network or start another agent.

For `unresolved_questions`, select only applicable identifiers:

- `callback_and_checkpoint_guarantees`: the source does not specify callback side effects, idempotency or durable checkpoint persistence.
- `parameter_count`: the number of function parameters cannot be determined.
- `index_usage`: whether the loop uses an index cannot be determined.

Return only one JSON object with exactly `findings`, `unresolved_questions`, `confidence` (`low`, `medium` or `high`) and `escalation_reason` (`null`). Each finding has `summary` (one supported finding identifier) and `references` (objects with `path`, `symbol`, `line`). Do not include narrative outside this object.
