# Adopt a first-promotion standing quotation from a genuine pre-review scope-drift stop

status: in_progress
implementation_mode: parent_direct
primary_invariant: Canonical lineage may adopt the unchanged first-promotion owner quotation of a source genuinely stopped for scope drift before formal review, correction or validation, without changing its protected requirements, actual history or terminal execution ledger.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"After owner-requested promotion and a genuine scope-drift stop, schema-4 reconstruction of 406 refuses protected standing_continuation_authorization drift before writing. Independent read-only review confirmed no existing admissible route for the actually stopped history.","kind":"reproduced_defect"}
  - {"evidence":"restructure-plan.py already verifies committed first-promotion quotations, canonical chain leaves, active index history and repair-deferred adoption records. Keep that route unchanged and add one separate bounded record and operation.","kind":"existing_mechanism"}
completion_conditions:
  - A real first-promotion quoted source stopped for scope drift before formal review, correction or validation can append one verified adoption record without changing its plan, original contract, acceptance, validation projection or terminal ledger; malformed evidence, history drift, replay and spent budgets refuse before any write.
  - Historical record schemas and repair-deferred quotation adoption remain unchanged, and their admitted and refused cases continue to pass.
  - Root and generated policy and restructuring tooling stay mechanically aligned, and existing root/template checks enforce the new narrowly bounded adoption route.
  - The exact stopped source 406 retains its owner quotation, immutable source ledger and protected requirement projection, while root contract verification accepts the derived append-only adoption evidence.
completion_witness_map:
  - {"condition_sha256":"sha256:0324ed129d7a81e8e4b86d54e71896cfbea8ab075021e80a19fa5f76aa2eb2f4","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:f01dead28dddd6a288815b2718afa5364d85065ae6e9b7ae9f9a68c741669032","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:cd2c3b254310906000d783ada4689e3d9e78bfe9640a4075475839b362247e73","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:aafbce02cc97e854d6bfcf781bfddb713d5c8580075a4d6c5860a6f8ce48da44","witness":"python3 scripts/restructure-plan.py --verify"}
write_scope:
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/check-root-agent-policy.py
  - scripts/check-copier-template.py
  - tests/test-plan-restructure.py
  - docs/plan/replanned/baselines/live-successor-rebinds-v1.json
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - docs/plan/active/406-discover-read-only-capabilities-through-registry.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-restructure.py
  - python3 scripts/check-copier-template.py
  - python3 scripts/restructure-plan.py --verify
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Canonical quotation adoption admits only a verified first-promotion, pre-review scope-drift stop; it preserves actual Git history, exact owner quotation, source acceptance and validation, terminal execution evidence and review budgets, and refuses malformed, missing, replayed, exhausted or drifted evidence without repository changes.
  - Existing contract schemas, ordinary rebind/activation protections and repair-deferred quotation adoption retain their established behavior and evidence requirements.
  - The new policy, generated policy and identical root/generated restructuring implementation stay aligned under unchanged template and root-policy validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:714760c2cef7d84029b4385250658f119183899ac692f58c3d105f0815fc2e83","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:393554bc1bc7a1a31b1a143c3d06fd5a7e5a70c042df6fcaa815abfba44ed5db","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:2ec49d68b0d95f111a30fe2fafff3505f1e5456ba7a3d84d48caf683c71b915e","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
checked_summary_ja: レビュー前に範囲逸脱で停止した計画の初回承認文を、履歴を保った証拠として採用する。

## Decisions

- Implement parent-direct as Tier 2; keep this canonical-admission prerequisite independent of product capability discovery and Copier preservation.
- Add separate adopt_stopped_standing_authorization and stopped_standing_authorization_adoption, retaining historical schemas, repair-deferred adoption and ordinary rebind protection unchanged.
- Require the real first backlog-to-in_progress quotation, exact chain leaf, actual committed scope-drift stop and securely verified untouched source ledger with zero formal reviews, corrections and validation events. Refuse all other stopped reasons, absent evidence and exhausted history.
- Verify immutable Git blobs, historical canonical index, bounded ancestry and exact validation projection. Preserve append-only notes and ordinary stop metadata; recognize the non-authoritative historical replan_required_reason annotation only during a stopped source interval and require a canonical current stopped manifest. Reject every other protected-field change.
- Record only bounded verified source identity/counter facts and digests, never raw logs or secrets. Bind first publication to the current stopped cutoff and one immutable append. Historical verification must not depend on host-private file availability; never mutate source ledgers or registries.
- Own the one canonical source-406 lineage append so actual root verification passes before authoritative validation. Do not change source requirements or add product edits.
- Keep every declared validation command unchanged, require fresh independent Sol review and exact-target adversarial preflight before focused and authoritative validation.

## Tasks

- [ ] Prepare the parent-direct execution ledger, reviewer/continuation registries and proven read-only review route before product edits; never reopen the terminal source-406 ledger.
- [ ] Implement the bounded operation and record in both script copies with exact shape, history, source evidence and publication checks.
- [ ] Update mirrored policy and existing checkers without weakening legacy validation.
- [ ] Add real Git-backed regression cases for eligible history and refused quote/protected-field drift, missing/mismatched source evidence, spent budgets, replay and alternate lifecycle/index history. Keep existing behavioral tests unchanged.
- [ ] Exercise the actual new command against the preserved real ledger and source-406 history, append only admitted lineage evidence and observe root contract verification; prove source ledger and registries unchanged.
- [ ] Obtain exact-patch independent review after adversarial preflight, resolve findings within existing budgets, run focused witnesses and unchanged authoritative suites exactly once for an acceptable patch.
- [ ] Commit the reviewed patch, complete/archive through governed gates and publish without pushing. Only then reconstruct the authorized product successor.

## Validation Notes

- Authorized on 2026-10-01 by the owner selection 「前提修正を承認し、その後に406の実装を続行する」. This permits the separate prerequisite, not quotation deletion, invented repair history, reopened execution or weakened acceptance.
- Source 406 retains 「4回目のレビューまでの続行を承認する」 and a terminal scope_drift ledger with zero formal reviews and validation events. Its rejected product candidate remains private.
- A private decision audit and sealed advisory referent contract distinguish the proof record from its parent append operation. No new continuation epoch or execution authority is introduced.
