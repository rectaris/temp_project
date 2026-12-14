# Retired Plans

This registry records the administrative retirement of the nine deferred
plans that remained in `docs/plan/active/` when the numbered-plan system
was retired at the root (stage D-5, Issue #136).

How to read old plan records: a plan file is a historical document. Its
bytes are never edited after retirement; read it together with this
registry, which states what replaced its execution authorization. A
retired plan was **not** executed to completion and claims no
verification credit. Its work continues, if at all, as the successor
Issue named in its entry, under the work-log system
(`docs/agent/SPEC_WORK_LOG.md`).

Reading the records themselves: a plan file's manifest fields keep the
meanings they had when the plan was written. Checked archives created
with the previous manifest may contain `task_type`, `target_files`, and
`expected_output`; those are legacy archive history only, not fields of
any current system. A `replanned` record is historical replacement
evidence, not completion evidence, and a plan marked `replan_required`
stopped execution while its requirement baseline was preserved.

The machine-readable twin is `docs/plan/retired-plans.json`; the two
must agree entry for entry. The ongoing integrity obligation for this
archive is the archive-consistency check (exactly these entries, each
path present, each digest matching, the two registries in agreement) —
not a re-verification of the plans' contents.

Baseline: the final live verification of the pre-retirement state ran at
commit `43c772832be3ee79d8aade7aae050a6c47f0da4d`. Outcomes:
`restructure-plan.py --verify` passed; the root policy checker passed;
the full lint passed (the latter two inside the validate-static job of
CI run 48934661609 on the baseline commit).

| Plan | Path | SHA-256 | Successor Issue | Hand-off PR | Retired in |
|---|---|---|---|---|---|
| 425 | `docs/plan/active/425-discover-opencode-go-models-into-a-local-catalog.md` | `b7f76296f569a9fb98f808793cc1a346d9742e2d2141e6965c351e9d408c55af` | #107 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 438 | `docs/plan/active/438-integrate-fixed-authority-native-evidence-gate.md` | `434767a0562641f855aeb0bc3d25a56039874c0c94885e4b5569fc7a0bf85dfd` | #108 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 442 | `docs/plan/active/442-add-one-owner-approved-cloud-route-creation.md` | `caf5ea8f67649ca0e28382b76c19824517c12bc9240300549ec927be93b7e1f0` | #109 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 443 | `docs/plan/active/443-recover-stopped-cloud-execution-with-history.md` | `7ca8e2b09f088d38bddf4aaf7f4b1228828e1c3d9f5e8c9fdb0dac75af518d64` | #109 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 445 | `docs/plan/active/445-implement-issue18-owner-delegation-and-shared-review-budget.md` | `04625e8766ed1aa8af9c5d11cbb622c11e8303e98e68a2b446985ab378a99d85` | #110 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 446 | `docs/plan/active/446-admit-one-owner-approved445-recovery.md` | `e97e512dc70a69e3d8a69e83d4281bcf1d4f0d27cc028dae19fa2b2a8de22550` | #110 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 448 | `docs/plan/active/448-implement-issue18-shared-execution-control.md` | `5e8f724fab4efd4c73982da9c3ba568b39bd1dc17dd0dee66adb7480967a7c35` | #110 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 449 | `docs/plan/active/449-connect-bounded-read-only-execution-evidence.md` | `6329c213330ae421caa25ee2051ba2eae021efa6f628d0ec30de8dfda134aa8d` | #108 | — | stage D-5 (Issue #136), batch D5R-B3 |
| 573 | `docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md` | `920de1fd6978ecc8966afbec01af6e2af4a778ce76f48aa50eb52b7d273fa707` | #111 | — | stage D-5 (Issue #136), batch D5R-B3 |

Dispositions:

- **425** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #107, redone from scratch rather than resumed in
  place.
- **438** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #108.
- **442** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #109.
- **443** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #109.
- **445** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #110.
- **446** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #110.
- **448** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #110.
- **449** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #108.
- **573** — Execution authorization withdrawn. The plan is not executed
  to completion and claims no verification credit; its work continues,
  if at all, as Issue #111.
