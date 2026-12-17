# Pinned execution-state era fixtures (stage D-5R B5, Amendment 8)

Round 3 (Amendment 12) also pinned the era routing index at
`spec-index.yaml` (source: 20110bad, path `docs/agent/spec-index.yaml`;
sha256 568ff7950920d92f2342e8b4ee0ad48b41a928532329a033d08619fd515f0bf3):
the last index routing planning work to SPEC_PRESERVED_PLANS.md,
before the live index was renamed to SPEC_EXECUTION_STATE.md. The
relocated suite's root fixtures install it as their routing index.

These offline fixtures are not live plan activation or execution
evidence. They preserve the last bytes of the plan-execution era so
the retained execution-state tests can build era-shaped fixture
repositories after the live machinery retired (issue #136, batch
D5R-B5). The pattern follows `tests/fixtures/member-snapshots/`.

## managed/ — the five-file managed toolset

Source: commit dc2c19e1 (the last head containing the full template
era set), path prefix `template/.project-agent-workflow/scripts/`.
Installed by the relocated execution-state tests into a root-layout
fixture's `.project-agent-workflow/scripts/` (Amendment 4 addendum 2
fix shape; consultation Q5).

| file | sha256 |
| --- | --- |
| complete-plan.sh | c45af85f365c5f96af982d9808da30a1622dbbf62a1bcbea78f8fddc91029151 |
| finalize-active-plan.sh | a6522e117a54e88724b521d46364b8e51d82d5dd91a728f07bc5cd7d4f95b6bf |
| lint-plan-docs.py | 0fe92faf6731f7a70f77b751deab6af5505b5e68936dc72c32bd6747e1f5fb84 |
| parallel-plan-state.py | 9b87e6c7c529a0c7ea690ad79e016c509a0b6f268fa2b73ba4485ff9b3fcef5b |
| planlib.py | 00f40a2331c27210e6fcbae6ab80a1f3b23df6bdeb561896ef49989e087489dd |

Round 2 (Amendment 11) completed the lint/format helper set so the
legacy-bridge existence rule can be satisfied from the era toolset:
source eb6158b4^ (the last template bytes before the B4 retirement).
The `.sh` wrappers and `format-plan-docs.py` were removed again by
Issue #125 PR-4 (2026-12-17): the legacy-bridge existence rule ended
with PR-3 and no remaining consumer copies or loads them. Their
bytes remain traceable in git history at the source above
(sha256: lint-plan-docs.sh ef43b845…, format-plan-docs.py
c78426af…, format-plan-docs.sh 691de3b7…).

Round 3 (Amendment 12) added the live-evidence verifier: the
Copier-update preservation scenario resolves the private evidence
directories through it. The v1.4.1 installation never shipped the
verifier (it entered the template after v1.4.1) and both live copies
retired in B4/B5, so the pin is the surviving implementation of the
evidence-layout contract. Source: commit dc2c19e1 (the last head
containing the full template era set), path
`template/.project-agent-workflow/scripts/verify-parallel-plan-sessions.py`.

| file | sha256 |
| --- | --- |
| verify-parallel-plan-sessions.py | 1bf0cc22cbb2778321df5f3814d8ca0ee17f5c473b0a1fc146a4ae2d9ca3cd42 |

Round 3 also added the group adapter for generated-layout fixtures:
the retained group tests drive `member-start` through the installed
adapter, whose live template copy retired in B4. Source: commit
dc2c19e1, path
`template/.project-agent-workflow/scripts/run-parallel-plans.py`
(byte-identical to the root copy already pinned under
`root-managed/`).

| file | sha256 |
| --- | --- |
| run-parallel-plans.py | b6e325934638bdc04017f68a3de0ce007064188a04d8181807e8fc683ded514a |

Round 3 also pinned the era wrapper for both layouts: the repair
controller authenticates the adopted wrapper at the adoption pin, and
the live control paths no longer publish one (the core is the driver
since B5). Source: commit dc2c19e1 (the root and template copies were
byte-identical); the root copy was already pinned under
`root-managed/`.

| file | sha256 |
| --- | --- |
| plan-execution-state.py | 1de9042e581324f3245f04d54801a23bab8e211543f6444fa9ff6898390b7a16 |

## root-managed/ — the era root lifecycle transitions

Source: commit 9c9711a6 (the last head whose root tree carried the root
lifecycle transitions, retired in stage D-5R B3). The era root
completion chain never invoked the generated manifest lint: it gated
through planlib, the parallel group authority and the live-evidence
verifier. Root-layout fixtures therefore install these root bytes at
`scripts/` (Amendment 10, consultation
2026-12-12-stageD5-impl-b5-followthrough), while generated-layout
fixtures keep the template toolset from `managed/`.

| file | sha256 |
| --- | --- |
| complete-plan.sh | 5c2c8bba829183c1965e79190a9d078f5b90cb413cb6811419fe3f55ea79f0e8 |
| finalize-active-plan.sh | d141b0ec4c79be7481673e04f957c770936b247d93778bcfbcc9cdbd9b7a49af |

Round 2 (Amendment 11, consultation
2026-12-12-stageD5-impl-b5-followthrough-r2) added the era root tools
that retained suites still load as their subject or fixture authority.
Sources: restructure-plan.py and run-sandboxed-plan-worker.py from
eb6158b4 (the last root bytes before the B5 retirement);
plan-execution-state.py and execution-state-core.py from dc2c19e1
(the extracted wrapper/core pair the root tree carried into the
retirement batches).

Round 3 (Amendment 12) added the group authority beside the wrapper:
the pinned wrapper loads `parallel-plan-state.py` from its own
directory at `init`, and the root-managed set did not carry it (the
same bytes were already pinned under `managed/` and `scaffolding/`).
Source: dc2c19e1, path `scripts/parallel-plan-state.py`.

| file | sha256 |
| --- | --- |
| parallel-plan-state.py | 9b87e6c7c529a0c7ea690ad79e016c509a0b6f268fa2b73ba4485ff9b3fcef5b |

| file | sha256 |
| --- | --- |
| restructure-plan.py | e41e9e2d1bdba1f58181f6b9835b0da27d8239e51a600b340d9dfb2a0c98c5fd |
| plan-execution-state.py | 1de9042e581324f3245f04d54801a23bab8e211543f6444fa9ff6898390b7a16 |
| execution-state-core.py | dbe5d5681e29cb44263b636d2ff4fb7f5585c8a851ec2c49d4952d738002b973 |

The worker bytes pinned here and for the generated layout at
`managed/run-sandboxed-plan-worker.py` (source: eb6158b4^, the last
template bytes before the B4 retirement; the root and template
copies were byte-identical mirrors, sha256
7329a9e520091addfb31a06fd35e2696d5d6db24b5848c412354f759698d76b3)
were removed by Issue #125 PR-4 (2026-12-17). Their only consumer
was NativeReviewInputsTest, whose uses were placement and identity
only apart from one execution check that PR-4 retired; the suite
now installs a generated stand-in at the runner path instead. The
bytes remain traceable in git history at the sources above.

Also added in round 2: `run-parallel-plans.py` (source: eb6158b4, the
last root bytes before the B5 retirement), the adapter the worktree
suite's member-handoff tests drive against the group authority.

| file | sha256 |
| --- | --- |
| run-parallel-plans.py | b6e325934638bdc04017f68a3de0ce007064188a04d8181807e8fc683ded514a |

## scaffolding/ — the borrowed setUp driver pair

Source: commit eb6158b4 (the B4 head; the last pre-B5 bytes), path
prefix `scripts/`. The relocated tests borrow the plan-execution
suite's setUp scaffolding, which builds a legacy-era state with the
era CLI; the era wrapper loads the core adjacent to itself, so the
pair is pinned together.

| file | sha256 |
| --- | --- |
| plan-execution-state.py | 1de9042e581324f3245f04d54801a23bab8e211543f6444fa9ff6898390b7a16 |
| execution-state-core.py | dbe5d5681e29cb44263b636d2ff4fb7f5585c8a851ec2c49d4952d738002b973 |
| restructure-plan.py | e41e9e2d1bdba1f58181f6b9835b0da27d8239e51a600b340d9dfb2a0c98c5fd |
| repair_validation.py | 41899a516af0ca55c1e72a730fa6d540acac0e368a13b5935d48800a06666054 |
| parallel-plan-state.py | 9b87e6c7c529a0c7ea690ad79e016c509a0b6f268fa2b73ba4485ff9b3fcef5b |

The scaffolding `parallel-plan-state.py` is the same pinned bytes as
the managed copy: the era wrapper loads its group authority from the
file adjacent to itself.

`restructure-plan.py` and `repair_validation.py` are the era copies
the legacy-repair baseline and the maintenance-transaction fixtures
overlay onto their era repositories (the live repair validation is
narrowed; the era closure is not).

B6 (Amendment 16) pinned the two dedicated CI suites whose fixture
scaffolding the retained execution-state suite still borrows: the
live `tests/test-plan-execution-state.py` and
`tests/test-plan-restructure.py` files retired with their CI lanes,
and the relocated suite now loads these pinned bytes instead.
Source: commit ef5f4955 (the last head carrying the live suites),
paths `tests/test-plan-execution-state.py` and
`tests/test-plan-restructure.py`. The loaders present the pinned
module under its original `tests/` path, so every path the suites
derive from `__file__` resolves exactly as it did for the live
files.

| file | sha256 |
| --- | --- |
| test-plan-execution-state.py | cb4b1d6dd9f423cfa20c0b8d7a50357098cfd9ba835f0142b06d276c20bcf187 |
| test-plan-restructure.py | 8f54f9d140ec84d363e3810f148d93f4c46289e76adfc2b43c649bf65a4b4c97 |
