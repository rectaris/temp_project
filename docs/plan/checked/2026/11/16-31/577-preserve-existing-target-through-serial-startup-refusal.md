# Preserve existing target and runtime evidence during serial startup refusal

status: checked
primary_invariant: A refused adopted serial file-edit startup must not execute changed guard callbacks or mutate the preexisting target bytes/mode and retained runtime evidence; existing command and custody protocols, original source requirements and validation authority remain unchanged.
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
  - {"evidence":"Original574 target8904 C suite1/444 tests/six subfailures at14718 wrongly expected preexisting allowed.txt absent; actual native Medium and confirmed diagnosis066ebd/classification110121 bind one invariant and exactly Hook pair/C test/CHANGELOG. No failure confirmation rerun.","kind":"reproduced_defect"}
  - {"evidence":"Normal original same-task/same-owner custody renewal638ba9 changes only expired lease; original admitted controller/held checkout repair_plan gate0c89a8e authenticates actual classified target. Original state/journal/plan/index and eighteen files unchanged; no stopped run restart.","kind":"existing_mechanism"}
  - {"evidence":"Controller0956237 is independently reviewed, original focused4/full2 passed, checked/published8f057bd and retired; separate exact project-only adoption61434 passed own lint/smoke and retired, proof4d6b74. New repair uses current adopted policy; no old-controller new admission.","kind":"existing_mechanism"}
  - {"evidence":"Read-only transfer evidence04bd12 identifies the exact new startup regression and preserves existing accepted576 C tests: selectively apply classified Hook deltas and corrected regression, never overwrite the whole older C test. Existing runtime/marker assertions stay required.","kind":"mechanical_transformation"}
completion_conditions:
  - Existing checker enforces the bounded Root/template hook correspondence with no new module, controller, ledger, matcher or install interface.
  - Original command/direct/legacy/unadopted/grouped/session/lifecycle tests retain their protocol, without skipped tests, weaker refusal assertions or error-string special cases.
  - The actual serial-startup guard-drift regression preserves the setup-created target bytes and mode, callback marker absence and protected runtime artifacts; valid non-primary custody remains supported and accepted576 tests remain intact.
  - Existing Root/fresh/all-seven update consumers and every original preservation check pass unchanged; new startup-case caller and inventory integration remains a required original574 obligation outside this four-path repair.
completion_witness_map:
  - {"condition_sha256":"sha256:112ef4ce38cea30cdeac79f099a67c02bf3ac0c33b3c0a4e8504fd60801b5bde","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:646c6031134f6be699ced75f60a925041297d9221ce4bc985a636826da2fba1c","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:850bd278c313b53182f9df498b8483007d83a370ca3cba35175a4bc9a7e4dbae","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:7eb17afe00f0557be589ad391e6382a0a4c0a036b527833241977f80e9be7068","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - .project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - tests/test-plan-execution-state.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/574-confine-immutable-guard-startup-to-adopted-file-edits.md
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
  - docs/plan/checked/2026/11/16-31/576-recognize-checked-resumed-independent-repairs.md
  - scripts/plan-execution-state.py
  - scripts/restructure-plan.py
  - scripts/project_workflow/repair_validation.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/parallel-plan-state.py
  - scripts/manage-plan-worktrees.py
  - scripts/run-sandboxed-plan-worker.py
  - tests/test-hooks.py
  - tests/hooks/gates.py
  - tests/hooks/support.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - template/.project-agent-workflow/scripts/security_rules.py
  - template/.project-agent-workflow/scripts/tool_command_context.py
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
  - python3 tests/test-hooks.py
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root/template hook parity and unchanged packaging stay enforced by the existing checker; only the exact classified four product paths may change.
  - The original shared command loader and all existing nonserial and normal/refusal hook behaviors stay unchanged; no test deletion, assertion weakening or diagnostic suppression is used.
  - Actual adopted serial startup rejects fake-kind/fake-Git/deleted guard before candidate callbacks and preserves original target bytes/mode, state/journal/registry/owner evidence; normal and non-primary custody still work and accepted576 regression coverage is retained.
  - Existing Root/fresh/seven real-update preservation consumers pass with original inventory/copy/stage rules. This prerequisite does not satisfy original574 new-case caller/inventory integration, original573 scope/revision/effects or any Issue condition.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:cf5fdcc3025e3a703beb8d5da9750de67139b81696d74f5ecdcbd3b6baaba6a0","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:26385b5801c0b85459be9e72291cc512cf4dbe811b345c666ac9ce269d68ded8","stage":"focused","witness":"python3 tests/test-hooks.py"}
  - {"acceptance_sha256":"sha256:d2a0a573823ecce20f2ad078d9256b376f68654710515aaefe9bf86c79394314","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:845ff412c554fc1176f122225acd985e8ca27097d1e7101cef4c0f04052dda3e","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Before original574 acceptance, its existing tests/copier-update.sh and tests/fixtures/orchestration/copier-update-source-inventory.txt scope must explicitly deliver both changed Hook counterparts and execute the new startup-refusal case in Root, fresh generation and every supported real update, retaining every strict inventory/copy/stage and original preservation assertion. This remains required original574 work, not success of this four-path component.
  - This local repair proves its existing-target refusal case and Root/template correspondence and reruns every unchanged existing consumer-preservation check. Existing overlay success does not prove its uncommitted changed Hook was copied into update fixtures. Do not use this repair as original574/573 or Issue acceptance; current source requirements and all final exact-target review/full-validation/publication witnesses remain binding.
checked_summary_ja: 起動拒否時に既存ファイルと実行証拠を保つ

## Decisions

- Tier2/classA/high-risk/low-ambiguity serial parent_direct genuine independent repair for canonical original574 classification110121; exact four product paths and original authoritative2 unchanged. No new scope, controller/guard/helper, generic ledger design/schema, adoption, matcher, owner/profile/account/provider/payment right or push. Its ordinary genuine child execution still requires the existing schema8 ledger and canonical registry.
- Author and normally publish source574 exact repair prerequisite metadata plus this checked plan in a distinct direct metadata task, keeping original held source plan/index/candidate/state/journal/pointer/registry untouched. Only then prepare this separate plan task and use current adopted0956237/published61434 for genuine independent_repair admission against original574.
- Original SourceRoot repair_plan refusal7a0e remains recorded; parent corrected the checkout/controller context, normally renewed only same-owner source custody638ba9, then exact original held-source target gate passed0c89a8e. This source eligibility is not permission for old-controller new admission, source resumption or bypass of any future actual gate.
- Apply only the original574 necessary Root/template startup hook delta and transplant its added regression into the current C test class; retain accepted576 nested-repair and historical private-runtime isolation changes. Never copy the whole old C test, rebind ROOT/__file__, install code into frozen sources or execute mutable target callbacks before adopted authority is known.
- Capture setup-created allowed.txt bytes and mode and assert unchanged after every refusal. Preserve fake-kind/fake-Git/deleted-guard, mixed-command block, marker absence, protected state/journal/registry/owner, normal and non-primary-source assertions. No deleting the baseline, skipped test, bare not-throw or weaker assertion.
- Use the existing shared command loader unchanged; only adopted serial file edits receive immutable startup. All command/direct/legacy/unadopted/group/session/lifecycle routes retain their existing protocol. No generic owner allowlist, error-string input special case or candidate control self-authorization.
- Keep tests/copier-update.sh and its strict inventory read-only here. Run their unchanged existing consumers and every preservation assertion, but explicitly new startup-case Root/fresh/all-seven caller/inventory integration remains original574 work. This independently accepted prerequisite neither completes original574/573 nor any Issue.
- Before product writes require genuine canonical current-control admission/registry/native route and existing execution gate. Keep the original pinned native subscription executable/account/profile route; no fallback for actual service refusal, fake native receipt, new budget/count ceiling, historical reset or stopped-run reopening.
- Run static-first original focused4 and exact-target genuine independent clearing review, then both original authoritative commands unchanged in the own task uv run --locked environment. Preserve/diagnose every actual failure through adopted policy and retain unknown consumption. Read the whole migration guardian before any v1.4.5 update step.
- Accept and scope-commit only the actual reviewed/validated product and record canonical implementation_accepted before normal completion/archive/publication. Checklist completion records actual local work and explicit pending handoffs only; actual managed source-ref publication and exact worktree/branch retirement remain required receipts before task success. Preserve the Japanese summary.
- After this repair is actually checked/published/retired, typed ordinary checked-repair source activation/fresh574 still owes original consumer/inventory integration, all original acceptance/review/validation and normal publication. Original573 then resumes through supported exact checked proof in its held572 checkout and still owes original two-file formal revision, prerevision refusal, effects and Issue witnesses. No intermediate success clears those conditions.

## Tasks

- [x] Publish the checked exact repair plan and original574 deferred prerequisite metadata in its own author task; validate metadata unchanged and normally publish/retire that author before any product implementation.
- [x] Prepare the separate exact plan task and canonical current-adopted independent_repair execution against original574, retaining its original evidence and canonical reviewer registry; obtain the genuine existing native route and execution gate before writes.
- [x] Implement only classified Hook pair, existing-target bytes/mode regression and CHANGELOG, preserving current accepted576 tests and every original refusal/normal/runtime assertion.
- [x] Run all declared focused commands, genuine exact-target independent clearing review and both unchanged mandatory validations in the own locked environment; retain actual failures, provenance and unknowns.
- [x] Scope-commit only the exact accepted product and record its canonical implementation_accepted; report actual local proof and explicitly hand off still-required normal archival/publication/retirement, fresh574 integration, original573 and unmet Issue conditions without checking those future effects as already done.

## Validation Notes

- Original574 raw run stays repair_required; its actual source six-path candidate8904, native Medium, confirmed diagnosis066ebd and four-path classification110121 remain original evidence. Canonical repair_validation is authoritative lint/smoke only; every original source requirement/scope/acceptance/safety and focused/full obligation stays required.
- Newly accepted576 and separate61434 project-only adoption are completed prerequisites, not this repair. The normal source custody lease renewal is distinct from execution restart; its old exact record remains retained. Gate0c89a8e measures only the same original classified source in its proper admitted context; new execution must use0956237/current policy.
- The root setup creates/commits allowed.txt original content before the new startup case. Its former absence assertion was wrong; preserving actual baseline bytes/mode is required. Source574 test must be selectively transplanted so the accepted576 case and existing closure isolation cannot be reverted.
- Whole parent decision audit and raw/full captures remain in private existing execution artifacts, not this active plan. Use direct normative policy and complete applicable sources; never expose raw native/account/runtime evidence or claim provider/profile properties not established.
- This four-path component leaves original574 explicit new startup consumer registration and strict source inventory integration untouched. Existing Copier consumers passing is not proof that the newly added startup case ran in every installed lane; that original source witness remains required. No Issue/link/remote push, generated owner approval, credential/account/provider/model/home/payment or permission effect is authorized.
- Product commit `b56ce3b3043115166508eb401788ac1d497fbc5a` contains only the four declared product paths at reviewed target `sha256:22469e569444d6cc2b189d0e6b706df90c4e563193d356ba6c026137e0546bd9`.
- Genuine original-native review4 reported no source findings and its real collector-returned receipt was canonically admitted; all earlier Medium findings, actual failed attempts and known/unknown consumption remain retained rather than reset.
- All four declared focused commands and both unchanged authoritative commands passed in this task worktree through `uv run --locked`; both complete original stage reports were canonically admitted without old-target or sliced-test substitution.
- Actual consumer proofs preserve existing target bytes/mode and protected runtime evidence, reject changed serial callbacks and lazy Git fetch effects, preserve valid non-primary custody and grouped/foreign-session behavior, and refuse malformed published target-ref/scope/partner bindings before callback after the same published snapshot reaches the disposable member.
- Existing Root/template correspondence and Root/fresh/all-seven preservation consumers passed; new startup-method registration and both-Hook delivery through the strict update inventory remain required original574 work, not an inferred installed-lane success here.
- Canonical `implementation_accepted` and the normal completion gate passed for the actual product commit; ordinary archive, exact-source publication and task worktree/branch retirement require their own normal receipts and are not established by local acceptance.
- Original574 still requires its fresh checked-repair execution, selective remaining caller/inventory integration and full original acceptance; original573 then resumes in its held572 checkout with its unchanged scope-revision/refusal/effect conditions, and Issue55/57 remain unmet.
