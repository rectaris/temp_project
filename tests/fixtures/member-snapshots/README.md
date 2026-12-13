# Member-snapshot fixtures

`plan-execution-state.py` and `execution-state-core.py` in this
directory are pinned historical fixtures, not live code.

- Source: commit `dc2c19e1`, paths `scripts/plan-execution-state.py`
  and `scripts/execution-state-core.py` (the extracted wrapper/core
  pair the root tree carried into the retirement batches).
- SHA-256:
  `1de9042e581324f3245f04d54801a23bab8e211543f6444fa9ff6898390b7a16`
  (wrapper),
  `dbe5d5681e29cb44263b636d2ff4fb7f5585c8a851ec2c49d4952d738002b973`
  (core).
- Pinned in the stage D-5R B5 follow-through (#136), design
  Amendment 11, after the root wrapper retired in B5.
  `MemberSnapshotsTest` loads the wrapper — which loads the adjacent
  core — for the era `initial_state` its historical snapshots are
  built with.

`planlib.py` in this directory is a pinned historical fixture, not
live code.

- Source: tag `v1.6.0`, path
  `template/.project-agent-workflow/scripts/planlib.py`
- SHA-256:
  `00f40a2331c27210e6fcbae6ab80a1f3b23df6bdeb561896ef49989e087489dd`
- Pinned in stage D-5R B4 (#136), design Amendment 7, after the
  template plan machinery retired. `MemberSnapshotsTest` verifies
  that the retained member-snapshot machinery still discovers,
  loads, and uses the parser a v1.6.0-era member snapshot contains
  at its historical template path. The fixture stays pinned as the
  verifier evolves; do not update it to a newer parser.

`plan_validation_commands.py` in this directory is a pinned
historical fixture, not live code.

- Source: commit `dc2c19e1`, path
  `scripts/plan_validation_commands.py` (the same source commit as
  the wrapper/core pair above).
- SHA-256:
  `10fd013e41e2407d3c4d6b07957f4120befd8b4138cbb8fe36393862bea288e0`
- Pinned in the stage D-5R B5 follow-through round 9 (#136),
  design Amendment 20. The fixture's authority tree pairs the era
  wrapper, era core and era planlib; the parser was the one member
  still taken from the live tree, and the historical plans' raw
  vectors name `tests/root-plan-lifecycle.sh`, whose allowlist
  entry the live parser dropped with the root retirement
  (74349f33). The snapshot's fixed parser is the era parser.

`SPEC_PRESERVED_PLANS.md` in this directory is likewise pinned:

- Source: the root `docs/agent/SPEC_PRESERVED_PLANS.md` at
  `905da3a6^` — the last revision before stage D-5R B3 retired the
  root copy (last changed by 6504e176).
- SHA-256:
  `b32bb1e2d4f7f47051553d9997c0aef233b5a71dd5bb86a1a3edd72200f782c7`
- The historical plans in `MemberSnapshotsTest` declare the
  workflow specification by its pre-rename name; the fixture
  resolves that declaration to these pinned bytes because no live
  tree ships the specification under either name anymore.
