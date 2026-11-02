# Reach the real shutdown guard callback in the owned copied runtime

status: checked
primary_invariant: Preserve the existing shutdown guard assertion by reaching a real cold dependency in the owned copied runtime; unguarded execution succeeds, guarded late import is denied and declared input bytes remain unchanged.
task_types:
  - planning_docs
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: low
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained full3.14 failure177bd59b and origin probeb7a4ed68 show the copied site-packages is not searched and an inherited stdlib customizer wins. Ownerc7ca0ec3 ordered this separate fixture repair after Source521; Plan530 is now accepted/published/retired7d97a818.","kind":"reproduced_defect"}
  - {"evidence":"Unnumbered proof0bedd6e8 passed actual3.14.4 and own3.12.10 for root/generated: owned stdlib customizer/dependency, detach only copied symlink, same-dependency unguarded execution, real guarded callback, no guarded execution, preserved declared bytes and original customizer metadata.","kind":"bounded_prototype"}
completion_conditions:
  - On actual Python3.14 the root/generated shutdown fixtures reach the real callback: the same cold dependency executes unguarded, guarded helper and callback start but dependency execution is refused, and declared input bytes are unchanged.
  - The same existing authoring regression class passes in the task own3.12 environment, retaining bootstrap cold-import and shutdown guard behavior without changing production guards or weakening assertions.
completion_witness_map:
  - {"condition_sha256":"sha256:651af53a5b581cd054354510b9c9cbb93029c9b475d4c9a893d68b77271258fe","witness":"env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py PlanAuthoringTest"}
  - {"condition_sha256":"sha256:5467b9cd5924db7d98c2f3a1d2f09d730fa9a19124b665e8abc493935b44e6a8","witness":"uv run --locked python3 tests/test-validation-tools.py PlanAuthoringTest"}
write_scope:
  - tests/validation_tools/plan_authoring.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - .github/workflows/ci.yml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
focused_validation:
  - env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py PlanAuthoringTest
  - uv run --locked python3 tests/test-validation-tools.py PlanAuthoringTest
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The existing shutdown guard test reaches a real exit callback and cold import for both root and generated CLI profiles on Python3.14; the same dependency runs without the guard but does not run with it, and declared bytes remain unchanged. Production guard, policy and validation authority stay unchanged.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c5abac2a35aa157b4b1e4d7b54b721f90513844869c68ec3f40915bd4bbe3ee4","stage":"focused","witness":"env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py PlanAuthoringTest"}
checked_summary_ja: 終了時の保護試験で使うPython環境の配置を修正する

## Decisions

- Use the already prototyped copied-stdlib placement for both fixture modules. Detach only fixture-owned symlinks before writing; never follow a copied link into the installed runtime.
- Add a real isolated non-bytecode unguarded execution control for the same dependency and remove only its own two control markers before the original guarded CLI run. Preserve every original guarded assertion and declared hardlink/byte check.
- Change only the existing Root-owned regression fixture and CHANGELOG. It already exercises both Root and generated CLI profiles; do not invent a generated test counterpart or alter production guards, dependencies, policy or validation authority.
- Use own locked3.12 for both original authoritative commands and own locked3.14 for actual3.14 focused coverage. Keep the original failures as history; no whole-runtime compatibility or measured productivity claim.
- Parent owns writes, exact-target review/validation acceptance, normal Git, completion/archive and managed local publication/retirement, then evidence-scoped Issue reflection and next-goal selection. No push, account/provider change, payment or stopped-source replay.

## Tasks

- [x] After publishing and retiring authoring, prepare the distinct plan-bound checkout and own environments. Repair only the declared existing fixture and CHANGELOG, preserving all original assertions and adding the real same-dependency unguarded control.
- [x] Run both exact focused commands and observe actual guarded/non-guarded behavior. Complete the parent preflight, necessary-review assessment, fresh exact-target independent review and both unchanged authoritative commands; retain every actual failure under its normal gate.
- [x] Accept only the exact independently cleared two-file product. Commit normally and record the actual committed implementation_accepted event.

## Validation Notes

- The selected method is already determined by ownerc7ca0ec3 and bounded prototype0bedd6e8; no design decision is reopened. Original full3.14 failure177bd59b, diagnosis5be248bd and actual origin probeb7a4ed68 remain historical, not current passing credit.
- Accepted Plan530 product06176167, checked/local publication7d97a818, exact retirement and fresh Issue17 reflection are retained predecessors, not current route/review/validation evidence.
- Maintained prior observations88corrections/11diagnoses/149formal/6reconstructions/161requests plus unknown consumption and eight retained obligations persist. Source478 refusal is never resent, rephrased, split or rerouted.

- Checked authoring passed both original commands in its own locked3.12 environment, published116c97abd14f6bf18ada59702b2d1870fb183d22 and retired its exact checkout/branch. Those authoring results supply no product-validation credit.
- The distinct managed implementation admitted fresh schema8 genesis84f812fd under the adopted necessity-1 policy. A genuine new native route and the supported initial execution gate passed before product writes; no initial correction event or historical reset was fabricated.
- The changed fixture itself drove real isolated non-bytecode control and scope CLI subprocesses for root/generated on own3.12.10 and separately owned actual3.14.4. All original guarded assertions and the added same-dependency control passed, installed customizer/dependency metadata stayed unchanged, and the throwaway observer was removed after proof.
- Both exact focused commands passed their complete existing60-test class. Targetbab9e2a3 passed current-spec preflight and fresh independent native review with REVIEW-VERDICT:none; original receipt session49f7e201 was admitted through the unchanged parent command and canonical reviewer registry.
- Both unchanged authoritative commands passed in the implementation task's own locked3.12 environment. The original complete target/genesis-bound report and captures remain private, including retained environment and fixture warnings; no warning-free or whole-runtime3.14 claim is made.
- Normal two-file product commite5890ef9be9997a967133ea59e2d20e37c268107 received the actual committed implementation_accepted event before this lifecycle preparation. Parent-owned normal completion/archive, local publication/retirement and evidence-scoped Issue readback remain the required followthrough before end-to-end reporting.
- Original failures, unknown historical consumption, eight retained obligations and the source478 refusal remain unchanged and non-rerouted. The local initial-assessment-order improvement is draft-only with unknown revision/attribution, not a tracked record or new rule. No remote push, broad Issue completion, provider/model execution or OS-confinement guarantee is inferred.
