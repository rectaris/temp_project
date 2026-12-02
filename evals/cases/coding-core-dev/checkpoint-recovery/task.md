# Preserve progress across a failed item

`resume_items(items, state, process)` in `batch.py` processes an ordered list from the caller-owned `state["next_index"]`.
The current implementation marks an item complete before calling `process`, so a callback exception causes a later invocation to skip the failed item.

Change only `batch.py` so that progress advances only after the callback returns normally.
Propagate the original exception without automatic retries and preserve progress for the successful prefix.
A later explicit invocation with the same ordered inputs and state must process the unfinished suffix without repeating completed items.
Keep the existing return value, input list and unrelated state entries unchanged.
Already completed and empty batches must not invoke the callback.

The input position is valid and callbacks do not mutate the input list or progress state.
Injected failures occur before any effect for that item.
This is a synthetic in-memory application task, not durable storage, agent-session recovery or exactly-once external-effect delivery.
Do not change `test_batch.py`.
