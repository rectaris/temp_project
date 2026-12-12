# Pinned execution-state era fixtures (stage D-5R B5, Amendment 8)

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

| file | sha256 |
| --- | --- |
| lint-plan-docs.sh | ef43b8450a8fd0bcbca8b2f17004cdb06956bd518901bb68b6da48e2549df41f |
| format-plan-docs.py | c78426afde7b0cb411152a596ee7e5ee3831ba618b7fd90f0fc067eba64a1325 |
| format-plan-docs.sh | 691de3b73fcf1b0a65fca87d6b274d31f1dfb309436195f1e531463ec10b9627 |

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

| file | sha256 |
| --- | --- |
| restructure-plan.py | e41e9e2d1bdba1f58181f6b9835b0da27d8239e51a600b340d9dfb2a0c98c5fd |
| plan-execution-state.py | 1de9042e581324f3245f04d54801a23bab8e211543f6444fa9ff6898390b7a16 |
| execution-state-core.py | dbe5d5681e29cb44263b636d2ff4fb7f5585c8a851ec2c49d4952d738002b973 |
| run-sandboxed-plan-worker.py | 7329a9e520091addfb31a06fd35e2696d5d6db24b5848c412354f759698d76b3 |

The same worker bytes are also pinned for the generated layout at
`managed/run-sandboxed-plan-worker.py` (source: eb6158b4^, the last
template bytes before the B4 retirement; the root and template copies
were byte-identical mirrors, sha256 7329a9e5… as above).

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
