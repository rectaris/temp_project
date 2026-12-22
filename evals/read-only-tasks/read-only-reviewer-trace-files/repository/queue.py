"""Process queued entries with caller-owned progress."""


def drain(entries, state, handle):
    """Handle entries from the saved position, keeping progress for a retry."""
    while state["position"] < len(entries):
        index = state["position"]
        state["position"] = index + 1
        handle(entries[index])
    return state["position"]
