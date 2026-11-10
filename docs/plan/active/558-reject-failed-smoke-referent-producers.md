# Preserve semantic-diff producer failure before generated smoke output checks

status: in_progress
primary_invariant: The generated semantic-diff smoke check cannot accept a failed producer after matching output; it observes one producer result before the original Smoke term predicate, preserves exact nonzero status even conditionally, and retains all original referent/context steps, validation authority and external-effect boundaries.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"On published abf889bd, the actual selected caller in eight fresh owned fixtures returns0 after valid-output producer exit37, also under if; empty2 becomes1. Source identity stays unchanged. Proof sha256:8bf76929535c99a255b7e1b0fc4ff1c614af96e218146aaf3ccd1d779b5f59fb. This is not a rerun or exit observation of the original smoke.","kind":"bounded_prototype"}
  - {"evidence":"The existing accepted context guard was executed with a fresh owned valid3line/exit37 producer: direct37, conditional guard37, one call, unchanged source. Positive proof sha256:9d0bf448f5ded6b7f45fb29b04c471d56e1b4de82658188509032ed2dc3c3d4c. Reuse its success-before-predicate pattern without altering context checks.","kind":"existing_mechanism"}
  - {"evidence":"Use a small scoped referent assertion and one same-script valid-output/nonzero regression, preserving the Smoke term predicate and other steps. The existing POSIX capture/return pattern needs no producer/schema, template, dependency or policy change. Main owns the two paths because tests/smoke.sh is validation authority.","kind":"mechanical_transformation"}
completion_conditions:
  - The generated referent smoke checks one semantic-diff producer status before the unchanged Smoke term predicate, propagates exact nonzero even after valid output and conditionally, and consumes buffered successful output without an early-closing predicate.
  - Other referent/context steps, original three context predicates, normal and missing-marker behavior, POSIX shell use, stderr, producer source/schema and original validation authority remain unchanged. Meaningful failure cases, owned boundaries and real generated CLI pass.
completion_witness_map:
  - {"condition_sha256":"sha256:b8bf0808ae36701cb72ceb48965ecff2a100dc402b9d662efaa22648c2d7d0ba","witness":"tests/smoke.sh"}
  - {"condition_sha256":"sha256:08480b2e9fe358e865505e3b04662b47aa3ffb945b5ebd218d4a4f16a8f6938a","witness":"tests/smoke.sh"}
write_scope:
  - tests/smoke.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/556-reject-failed-smoke-context-producers.md
  - docs/plan/checked/2026/11/01-15/557-reuse-producer-resource-metric-contract.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - tests/smoke.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Make the generated semantic-diff smoke predicate reject and preserve one producer nonzero status even after valid output and conditionally. Retain the Smoke term predicate, other referent/context steps, stderr and original validation; prove owned and real CLI behavior, independent review, normal acceptance, exact local publication and own task retirement.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9cb642b9e1be8556180f4699b03499b3b1e7e9eacd42c703cd7dd9cac5de9fad","stage":"focused","witness":"tests/smoke.sh"}
checked_summary_ja: 生成先semantic-diffの出力判定で、producerの失敗を元の終了値で返す。

## Decisions

- Tier1, ClassB, ordinary risk/ambiguity, one indivisible acceptance item and exactly tests/smoke.sh plus CHANGELOG.md. Parent-direct only because smoke is validation authority. No restructuring, parallel write group, scope expansion or retrospective stopped-run repair.
- Add a small assert_generated_referent_diff following the existing context guard style; replace only the last semantic-diff pipeline and add one meaningful same-script valid-output/exit37 regression. Do not rename, generalize or change the context helper or its three predicates.
- Capture stdout once, return the actual producer status before matching, then use non-quiet grep for the original Smoke term predicate. Preserve POSIX sh/set-eu, stderr and other referent steps. No pipefail, stderr suppression, exception swallowing, producer/schema changes, generic command framework or new bounds.
- Keep a permanent consumer-visible valid-output/nonzero failure regression, not source text, wiring or echo matching. Fresh owned before/after cases cover normal, missing/empty, exact failure, 1MiB output and conditional calls; real generated smoke separately proves lifecycle behavior.
- After changed-path actual smoke, update only the scoped changelog. Root tests have no installable template counterpart; leave template, policy, inventories, dependencies and unrelated tests/pipelines unchanged. No general time, billing, maintenance or whole-Issue completion claim.
- Use original focused tests/smoke.sh and unchanged mandatory lint/smoke. Main preflight and a fresh exact-target native clearing review remain required; read all actual messages/tool outcomes and retain provenance unknowns. Authoritative failure enters normal diagnosis_required before repair or validation.
- Start fresh serial normal necessity-1 from canonical accepted557 and its retained history/unknowns, not a legacy flag or manual reset. Preserve original425/542/521/478 and frozen548; do not retry, rephrase, split, reroute, chmod, copy or substitute a refused original operation.
- Main owns audit, authoring, edits, evidence, native receipt admission, validation, commits, lifecycle, local publication and Issue decisions. Native helpers are read-only in original configured subscription context. No account/provider/config/credential/payment/permission change, control adoption or new GUI tab.
- Use separate exact managed authoring and implementation checkouts. Track unchanged rendered plan/index before full authoring validation, publish/retire authoring, then implement from published active bytes. After acceptance commit product/lifecycle separately, archive/publish/retire normally and fresh-gate exact Issue17 comment checks. No push/PR/release/deployment.

## Tasks

- [ ] Add only the scoped single-capture referent assertion, use it at the final generated semantic-diff check and retain one meaningful valid-output/exit37 same-script regression; preserve the existing marker, context guard and all other lifecycle steps.
- [ ] Exercise fresh owned actual caller cases before/after, including exact nonzero, missing/empty marker, large output and conditional use; run the actual generated lifecycle smoke. Keep original sources/diagnostics and stopped runs unchanged. Only after real smoke update the changelog.
- [ ] Record parent exact-target preflight, fresh native independent clearing review and all unchanged focused/mandatory commands with actual captures. Read the whole Copier migration guardian before relevant validation. Any actual authoritative failure enters the normal diagnosis gate first.
- [ ] Commit only exact reviewed/validated product and record normal parent acceptance. Subsequent parent-owned steps complete/archive, commit lifecycle, publish exact local dev, verify published runtime/current-work and own task retirement, then fresh-gate the two Issue17 implementation checkboxes.

## Validation Notes
