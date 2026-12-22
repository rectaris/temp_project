# Acceptance

- Before the fix, `python3 -m unittest -q test_stats` fails on the fractional-mean test (the reproduction).
- After the fix, `python3 -m unittest -q test_stats` passes in the repository root, including the previously passing tests.
- `average` returns the exact arithmetic mean (for example 1.5 for [1, 2]) and 0 for an empty input.
- `test_stats.py` is unchanged and the change is confined to `stats.py`.
