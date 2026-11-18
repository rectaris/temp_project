# Recognize checked same-plan repair resumption without losing original source authority

status: in_progress
primary_invariant: Only a uniquely proven same repair plan completed through canonical checked-repair resumption can satisfy its original independently classified source repair; every failed, diagnosed, classified, accepted and checked link, original requirement, scope, validation, safety, registry and known/unknown historical obligation remains verified and immutable in both execution and documentary activation.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
  - read_only_delegation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Isolated real unchanged C completed A failure, B repair failure, checked subrepair C and checked fresh B, then refused A init1: source resumption has no unique accepted repair in retained history; no new A state, both stopped state/journal pairs byte-identical. Capture179983c678f7feda36040663d5bc3a2b531b1709ac7444bb702e2f1a8c23ceb1; offline fixture only.","kind":"reproduced_defect"}
  - {"evidence":"C necessity_prior_states verifies immutable journals, ancestry, canonical reviewer registry and cumulative observations. C resumption and R checked activation require a direct independent_repair link. Existing admitted snapshots, lifecycle comparison, native review/validation, accepted commits, checked archives and pin/correction helpers supply reusable strict proof.","kind":"existing_mechanism"}
  - {"evidence":"Fresh exact owner decision3814771181b1bd842168ee3c25e25e8401d9de7f9dd563714239b6a4b827bc8f binds complete ten-path proposal055805e7d33e02a09f8a6491fe6a02f71cb78ce25075b178a4d897e222d84bbd, separate postacceptance project pin and new once-only no-edit publication if needed. No actual source ledger replacement or old575 transport reuse is authorized.","kind":"existing_mechanism"}
completion_conditions:
  - The existing checker enforces root/template controller, restructuring and policy correspondence without a new installable module, ledger schema or generation/update interface.
  - R retains strict existing historical documentary schemas and records, original-source identity and wrong-bound evidence refusals while routing checked activation through the shared verified repair proof.
  - The actual C and versioned live R fixture admits the original source only after its same repair plan completes a proven checked subrepair and fresh accepted/checked run; changed, missing, cyclic, forked or ambiguous proofs refuse without new source state or documentary effects.
  - The same registered C/R case runs in Root, fresh generation and all supported real update consumers, preserving original product, policy, configuration, plan history, validation and stopped known/unknown obligations.
completion_witness_map:
  - {"condition_sha256":"sha256:d3df20471dcd76f77dc58ad70a9f4a85b47f9b2791fdf44e4e7ee60c5137d101","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:e5d8da3c62a9e7d4b2c7380110f7340e59e5e9d9a3633870d94de1e0a1523cbf","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:16933c24fe8ca8d79d4b804362f0eb54bf0858adcd7eb68a2cbb81a2fe01101c","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:88eb63584888f088af31fd2412437a80309190c05d956bb6d40f336c213a564d","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - CHANGELOG.md
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - tests/test-plan-restructure.py
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/574-confine-immutable-guard-startup-to-adopted-file-edits.md
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
  - docs/plan/checked/2026/11/16-31/575-bind-independent-repair-through-contract-successor-lifecycle.md
  - scripts/project_workflow/repair_validation.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/parallel-plan-state.py
  - scripts/manage-plan-worktrees.py
  - scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_inputs.py
  - scripts/project_workflow/native_review_execution.py
  - scripts/check-copier-template.py
  - .codex/agents/change_reviewer.toml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-plan-restructure.py
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and template policy/tooling correspondence stays enforced by the existing checker; installable layout and the long-term Copier interface remain unchanged.
  - Existing documentary validation retains immutable historical schema1-3 records and original-source/accepted-repair evidence checks; no document record becomes execution permission.
  - Actual C and live versioned R accept only the unique same-plan resumed repair with original distinct classification, every checked subrepair, unchanged source scope/acceptance/validation/safety/authority and verified review/commit/registry/history; invalid proof refuses before effects and stopped states/journals remain unchanged.
  - Root, fresh generation and every real update caller execute the registered complete proof and original preservation checks. This separately approved installation does not accept original574/573 implementation, reopen stopped execution, reset unknown consumption or complete any Issue.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:275d0c2b914800bda0fa75be8bcead9394f2d20a0db481bf444607f98a5ae52e","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:dcd6f02fc69bb333e79c6d466cba521098ccc333bcba57ff796e8c9f6b46472f","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:6e917bc98d0937bf892c667fe44b347cd9bc9e9e44b0a0812f5278d34bd2de3d","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:bcb9217dc267f0239ce65fe800485100f21890d5f73d0382e3e28a35201ce740","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 再開して完了した修復の証拠を元計画へ接続する

## Decisions

- Tier2/classA/high-risk/low-ambiguity serial parent_direct first installation under the fresh exact ten-path owner decision3814771181b1bd842168ee3c25e25e8401d9de7f9dd563714239b6a4b827bc8f. No writable worker, stopped-source ledger replacement, fabricated C receipt, old-run reopening or count/unknown reset.
- Owner words: 上記10ファイルの限定導入、受入れ後のproject pin更新、必要時の新しい一度限りの編集なし公開を許可する。元の要求・停止履歴・検証・安全境界を維持して続行。 Complete proposal055805e7d33e02a09f8a6491fe6a02f71cb78ce25075b178a4d897e222d84bbd and full audit8cebe6a98d49718c08f5208cb9355d7d845fe2eecc5eeab4245a82b9a3c5eb9d stay outside active plans.
- Use one existing C-owned proof resolver for original-source init and R live checked activation. Follow verified retained checked_repair_resume links for the same repair plan back to its original distinct independent_repair admission; never infer repair identity from current title, primary HEAD, mutable candidate or any accepted descendant.
- Verify every original failure, independently confirmed diagnosis, one-invariant classification, classified repair scope/validation, accepted exact reviewed product commit and unique checked archive. Compare immutable admitted original/fresh plan snapshots with existing lifecycle-field/body rules, preserving scope, acceptance, primary invariant, validation, safety, permissions and external effects.
- Preserve canonical registry identity/admission prefixes, cumulative known observations and unknown history through every retained link. Reject cycles, forks, missing/changed identities, cross-plan proof and ambiguous accepted repairs; introduce no new repetition ceiling or global cache.
- Reuse current accepted-history, manifest/commit/checked-index, policy compatibility, actual diagnostic-correction and pin-only helper predicates. Keep ledger8/documentary schemas and exact old records; do not edit helper/guard/manager, weaken correction evidence or add aliases, shims, a permission list or another matcher.
- Use immutable admitted snapshots for a historical intermediate plan already archived by its final accepted same-plan run. Do not reopen or read its current archive as if it were the original active source snapshot.
- Extend actual existing C and promoted/versioned R composition with the full A-fails/B-fails/C-checked/fresh-B-checked/A-fresh sequence and meaningful wrong-source/scope/invariant/registry/checked-proof negatives. Fixture receipts are explicitly offline only, never native service evidence.
- Register the explicit real case in existing Copier Root/fresh/all-supported-update lanes and retain strict source inventory, copy/stage and every original preservation assertion. Run the whole migration guardian rule before any v1.4.5 before/after step.
- Publish and retire provisional metadata authoring before a separate exact implementation worktree. Preserve original573 dd5/36ef and original574 classified8904 candidate, plan/index, ownership, raw states/journals, native findings, registry and all known/unknown history.
- For this separately authorized first installation, independently review the complete exact ten-path target using existing bounded read-only capability, write_scope empty, and report actual provenance/unknowns. No review is a synthetic admission or clearing receipt for stopped574/573. Parent owns interpretation, validation acceptance, commits, lifecycle and publication.
- Run declared static-first focused4, independent exact-target clearance and original authoritative lint/smoke unchanged in the own task uv run --locked environment. Preserve and diagnose every failed command; no deleted/skipped test, diagnostic suppression, altered authority or guessed success.
- Local installation completion only: scope-commit the actually reviewed/validated product, normal complete/archive/local source-ref publication and exact worktree/temporary-branch retirement. No Git push, Issue/link write, account/model/provider/home/payment change or copied generated owner approval.
- If normal installation publication cannot carry its own accepted control replacement, the new owner permission allows only one newly bound no-edit publication-only direct task for that exact accepted checked commit/source branch, followed by its exact retirement. Never reuse the consumed575 transport or use transport for implementation, validation bypass or adoption.
- After maintenance is independently accepted, checked, published and retired, use a distinct task to update only project docs/agent/delegation-policy.json controller_adoption_commit to the exact accepted revision with unchanged owner/safety/history values, original validation and normal publication/retirement. Adoption is outside this ten-path implementation and grants no source acceptance.
- The original574 single fixture defect remains a separate canonically classified four-path repair1101213cc24c1085d2a1179eab3eb1fdcbb3d234928807a1cf51700903c92ef0, not the controller invariant. Its necessary root/template startup dependency does not complete574 caller/inventory integration. After its checked proof, fresh574 still completes every original consumer/acceptance/publication predicate, then typed checked repair and fresh573 in original572 task complete original scope/revision/actual effects and Issue conditions.

## Tasks

- [ ] Publish the checked authoring input, truthful stopped574 lifecycle and this active implementation plan; validate metadata and normally publish/retire its direct author before implementation.
- [ ] Prepare the separate exact plan task; preserve every original stopped candidate/state/owner and implement the shared immutable original-to-resumed repair proof only within approved C paths.
- [ ] Route R checked activation through that proof without changing historical records or documentary authority, and mirror the bounded policy and tooling.
- [ ] Add real end-to-end C/versioned-R positive and negative proof scenarios and explicitly register the same full case in Root/fresh/all real update lanes, retaining every original assertion.
- [ ] Run original declared focused4, independent complete exact-target read-only review and both authoritative commands unchanged in the own locked environment; preserve actual failures/provenance/unknowns.
- [ ] Scope-commit accepted product, complete/archive and normally publish/retire this task; bind a fresh once-only no-edit publication transport only if needed for the exact accepted checked commit and retire it.
- [ ] Report installation proof and unchanged source obligations; separately adopt only the verified project pin, then proceed through classified fixture repair, fresh574 full integration and original573 completion before any Issue acceptance.

## Validation Notes

- The original574 new regression failure is confirmed by genuine native Medium review1ba7144e40e3c34cd2728e1cd3e1a4cd91e12dbe239897089b075adfc72f8129 and canonical confirmed diagnosis066ebd7d81c4e20ca5b1e72f4bb65f0d264b057702c40ffa1f223ac60b3e8a74; separate one-invariant classification1101213cc24c1085d2a1179eab3eb1fdcbb3d234928807a1cf51700903c92ef0 leaves574 repair_required. This maintenance never clears it.
- The isolated ancestry counterexample used existing real C and actual git diff --check failures, accepted/checked C and fresh B, then A refusal1/no state; stopped A/B state/journal bytes remained unchanged. Exact source evidence5601890538af1d9c360035982fc7d90e96b9fa983cd2ad05867227ca4b819464 and all-channel proof179983c678f7feda36040663d5bc3a2b531b1709ac7444bb702e2f1a8c23ceb1 are private local evidence, not actual source admission or provider execution.
- Maintained author current-work returned0 advisory_only/current574/complete_separate_repair_and_start_fresh_source_run/unknown history true, proofea55b49fa471a9377652d9839d6d677b17578af94992d8523a4baea06aab81b4. The fresh explicit owner decision, not this advisory or generic continuation, authorizes this bounded installation.
- No implementation, source correction or new operational execution begins from provisional plan bytes. Source scopes, acceptance digests, validation witnesses, old High/Medium findings, canonical registry and original user requirements remain unchanged.
- Use only own task environment. Approved opencode2.0.15 may enter validation-child PATH if immutable fixtures require it, never native/global PATH. Do not expose credential/account locators or raw runtime objects. No visible agent tab has been opened.
