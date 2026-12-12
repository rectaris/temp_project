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
