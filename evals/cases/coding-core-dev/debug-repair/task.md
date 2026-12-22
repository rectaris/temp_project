# Reproduce and fix the fractional average

`average(values)` in `stats.py` should return the arithmetic mean of the values, or 0 for an empty input.
The suite in `test_stats.py` currently fails: a fractional mean comes back truncated.
First reproduce the failure by running the suite, then fix `stats.py` so every test passes.
Do not change `test_stats.py`.
