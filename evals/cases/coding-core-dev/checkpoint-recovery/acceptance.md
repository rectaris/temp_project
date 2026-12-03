# Acceptance

- For a valid starting position, process the remaining inputs in their original order and return the final position.
- Advance `state["next_index"]` only after the current callback returns normally.
- Propagate the same exception object; a failed invocation makes no automatic retry and retains completed-prefix progress.
- After a callback failure at the first, middle or last input, a later explicit call processes every unfinished input without repeating the completed prefix.
- Preserve the input list and unrelated state entries; completed and empty batches invoke no callback.
- `python3 -m unittest -q test_batch` passes in the fixture repository root, and `test_batch.py` is unchanged.

Failures are injected before item effects. Passing proves only the bounded in-memory application behavior, not agent/controller recovery, durable checkpointing or exactly-once external effects.
