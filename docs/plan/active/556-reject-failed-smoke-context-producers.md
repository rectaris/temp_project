# Reject failed context producers in existing smoke lifecycle checks

status: in_progress
primary_invariant: Existing smoke must require successful context production and all original field assertions; POSIX behavior, full validation authority, generated product and external-effect boundaries remain unchanged.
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
  - {"evidence":"Accepted dev74c4375 smoke385-387 pipes the9-line context selector into quiet grep. Owned4-case actual runs show producer37 with valid fields but all3 exact consumers0; normal/missing/no-output controls distinguish behavior. Source identities unchanged; proof sha256:1cb22c11a62f657c10eb2f50fedacc8c4b2133a0c2acc71e9b839236126ea0dd. Original BrokenPipe cause remains unknown.","kind":"existing_mechanism"}
  - {"evidence":"Use one small existing-style shell assertion in tests/smoke.sh: acquire complete context once, explicitly propagate nonzero producer status, then use the same three regexes with full-input grep. Call it from normal lifecycle smoke and one failure-after-valid-output regression in the same existing script; no module, installed code, new test file or registration is needed.","kind":"mechanical_transformation"}
  - {"evidence":"The existing tests/smoke.sh exercises actual generated context and lifecycle consumers; it already contains named assertion/fail-closed fixture functions. Keep that entrypoint as focused and both original scripts/lint-project-workflow.sh and tests/smoke.sh as mandatory, with normal exact-target native review and publication. Original BrokenPipe cause and general efficiency remain unknown.","kind":"existing_mechanism"}
completion_conditions:
  - The existing smoke context assertion acquires context once and propagates nonzero producer status even after valid expected output; the permanent failure-after-output regression calls that actual assertion and refuses a false success.
  - All three existing field regexes and normal generated lifecycle checks remain effective under POSIX shell, while buffered output is fully consumed without quiet-grep early closure; the complete original smoke entrypoint passes.
completion_witness_map:
  - {"condition_sha256":"sha256:c14acce47f03228cd73717d523b1bd9034cb0c157d11c8a71bf6c7cbb085a1cd","witness":"tests/smoke.sh"}
  - {"condition_sha256":"sha256:a1be7ce46bad6978520d8d044f064730a08d612a3fe70a2316968c5ff801d8d9","witness":"tests/smoke.sh"}
write_scope:
  - tests/smoke.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/555-separate-parsed-execution-report-assembly.md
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
  - Require the existing POSIX smoke context check to read once, preserve every field assertion and reject producer failure even after valid output. Verify a real failure-after-output regression, normal/missing/large-output behavior, unchanged lint/smoke and exact-target independent review; accept/publish/retire locally without claiming the original BrokenPipe cause or general savings.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:e66557ea344a041541a852cb2dfc59d3d1a7029e5e5a1415d82c2648ed563d68","stage":"focused","witness":"tests/smoke.sh"}
checked_summary_ja: smokeのcontext出力を一度だけ取得し、正しい出力があっても出力元の失敗を見逃さない。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance item and exactly tests/smoke.sh plus CHANGELOG.md. Correct an existing required producer-success guarantee without changing validation authority, declared full commands, security, external effects or accepted source requirements; no restructuring or parallel group.
- Keep one small existing-style assertion in the root smoke script. Acquire the actual context selector output once, return its nonzero status explicitly even when the assertion is used in a conditional, then preserve each of the three current regex checks. Consume the buffered context with non-quiet grep and no stderr suppression, pipefail, new shell dependency or unrelated pipeline changes.
- Use the same assertion for actual generated lifecycle context and one permanent owned valid-output/exit37 producer-failure regression in this existing script. Test failure propagation, not copied source text, wiring, mock echoes or a new test-only production option. Complement with owned normal, missing-field, no-output and large-output behavior/invocation observations.
- Root tests/smoke.sh has no installed product counterpart. Keep template/runtime modules, inventories, Copier update implementation, policy and every other test unchanged. Add only a bounded changelog entry after actual changed-path smoke; do not invent forbidden imports, a framework or general efficiency claims.
- The original555 smoke exited0/fallback and emitted a BrokenPipe traceback. Preserve that raw observation and unknown exact cause; the new owned counterexample establishes status masking only. Do not replay that original full smoke or any stopped native operation, relabel exit0 as a failed ledger event, or repair555 retrospectively.
- Maintained current-work restores accepted555 and select_next_authorized_requirement. Use fresh serial parent-direct admission under unchanged adopted necessity-1 and the same canonical reviewer registry. Preserve all original425/542/521/478 holds, candidates, source bytes, findings, counters and unknowns; this lifecycle-context test fix neither resends nor substitutes their refused operations.
- Main owns authoring, edits, evidence, normal receipt admission, validation acceptance, product/lifecycle commits, archive and local managed publication. Use only the original configured subscription context for fresh native route/review; no writable helper, account/provider/configuration/credential/payment/permission change or controller adoption.
- Prepare authoring and implementation as separate exact managed task identities with owner-id omp-issue-development-20261107. Stage only the unchanged rendered plan/index input pair before authoring full validation so fixture Git inputs are complete; reserve the plan under the existing shared lock and implement only its published active bytes.
- After exact reviewed/validated product acceptance, complete/archive normally, commit lifecycle metadata and managed-publish to bound local dev with own checkout/branch retirement. Report success after publication/retirement and fresh-gated supported Issue reflection. No push, PR, release, deployment, full-Issue closure without evidence or new GUI tabs.

## Tasks

- [ ] Implement only the existing smoke context consumer assertion with one acquisition, explicit producer failure propagation and the same field regexes; reuse it in normal lifecycle smoke and one meaningful same-script failure-after-valid-output regression.
- [ ] Exercise actual owned normal, failed-after-output, missing/no-output and large-output cases with original source preservation and observed invocation counts; after actual smoke update only the scoped changelog.
- [ ] Run parent preflight, fresh exact-target native independent clearing review and every unchanged declared focused/authoritative command with real captures; preserve any actual failure under its existing diagnosis gates.
- [ ] Commit only the exact reviewed and validated product and record normal parent acceptance plus genuine evidence for the subsequent parent-owned completion, archival, publication and Issue reflection.

## Validation Notes
