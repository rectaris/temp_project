"""Process an ordered batch using caller-owned progress."""


def resume_items(items, state, process):
    """Process the unfinished suffix, retaining progress for a later call."""
    while state["next_index"] < len(items):
        index = state["next_index"]
        state["next_index"] = index + 1
        process(items[index])
    return state["next_index"]
