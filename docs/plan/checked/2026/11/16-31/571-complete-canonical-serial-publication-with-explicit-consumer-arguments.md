# Complete canonical serial publication with explicit consumer arguments

status: checked
primary_invariant: An owned serial prospective plan may newly advance its source ref only while the published adopted controller, current accepted target and canonical task, review and validation evidence agree; refusal preserves source, producer and existing execution records.
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/561-require-canonical-completion-before-serial-plan-publication.md
replan_contract: docs/plan/replanned/contracts/561-canonical-serial-publication-explicit-consumer-arguments.json
integration_gates:
  - Verify every preserved source acceptance through this completed publication implementation and unchanged original mandatory validation.
successor_plans:
  - docs/plan/active/571-complete-canonical-serial-publication-with-explicit-consumer-arguments.md
inherited_acceptance_digests:
  - sha256:14f328fcc5a6a11a57423a886a0b7fb5195a92285a570e4184313b4685dce776
  - sha256:670b7b32c92c41ce768e21c0b37712871f5992ff3929287f285503ffc733d2f7
  - sha256:2f05923c98177ab692565208045bd61b650667f11b4bc0adf59347bd8e3517fa
  - sha256:53e73f752ac2141e41741799222890d4b792b9d217065f1cb7dc1702663667ab
  - sha256:303575a39de8877294a3926885f36b917c7365a948febc6a966c912c1bb2e028
integration_source_ids:
  - 561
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
  - {"evidence":"Actual offline governed fixture: canonical completion refuses unreviewed B after accepted A, but the normal publisher advances source to B and retires its producer. Primary observation sha256:a9e1ff222b3fd9cc2cbe430bd20009211d623aff81823cea651913964ab1704e; no production state or provider changed.","kind":"reproduced_defect"}
  - {"evidence":"Unchanged canonical completion passes an accepted archived fixture under actual pointer/state shared locks and task exclusive lock, then refuses a changed protected summary without event/state mutation. Primary observation sha256:b41c85df498ece5b993b723b8ad19819ec67a5a2c3cfd7170c78cd60a864d755.","kind":"existing_mechanism"}
  - {"evidence":"Real source restoration: exact admitted protected summary restored by normal Tier0 commit86d465d2, full lint0 and smoke0, ordinary local dev publication/retirement0 and final-source current-work0. Original product and accepted/stopped states remain unchanged; startup recovery observation sha256:6c82fd8d0898ae34cc82b924d41c0558a891735078d4364e956766083524d373.","kind":"existing_mechanism"}
  - {"evidence":"Actual source561 authoritative lint exit1, raw63b7030b; fresh native postfailure Medium independently explains new helper set/$1 unknown-binding cascade. Actual pure in-memory same-selector explicit-argv counterfactual passes unchanged checker; observation sha256:ab6017c7b6fc0e474c01fb8d54d31f1d88033747d1732b26843e32f37ae63d44. No runtime rewrite or product acceptance inferred.","kind":"reproduced_defect"}
completion_conditions:
  - The accepted-A/unreviewed-B counterexample and absent or changed current authority refuse before new source advance or publication-journal creation; source ref, producer checkout/branch and canonical state/event bytes remain unchanged.
  - Actual accepted-target normal publication succeeds and retires its exact task, while a deterministic real source-merge hook proves current pointer/state shared locks and normal task custody remain held at the effect.
  - Existing checked/replanned lifecycle transitions and accepted producer retirement continue to restore canonical history from their original verified source bindings; no new source acceptance or controller authority is inferred.
  - Existing direct-task publication and interrupted already-advanced cleanup remain governed by their original custody, journal and reachability checks, without new product acceptance claims or authority changes.
  - The real root, fresh generated and every supported disposable update consumer runs the new publisher checks with project-owned product, policy, configuration, plan history and original validation behavior preserved.
completion_witness_map:
  - {"condition_sha256":"sha256:c3e8a9bebcf3980806a4c476487c2443ae129fc2d9688eaca18d3bf0613b840b","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:a58cf40bf643f1086d43fda1ef166b56c30e94c425ba78465ad5c59867e11036","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:7a063c041a803b2d7236cb3825d964392727cd4f1e023137199d32907bfb2b8e","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:1f66ab5277cb0c7458e886be65ea5755c483f6e8f8b2f19ebf0a9a2842b06e42","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:225cd385e85b8967f0e7b1cb64ee5bc31c5d3615e82ce9a4d42127dd1327ef5d","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - tests/test-plan-execution-state.py
  - tests/validation_tools/worktrees.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - scripts/project_workflow/native_review_inputs.py
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - docs/agent/SPEC_GIT_RETIREMENT.md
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
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A stale accepted target or missing, wrong-bound or changed canonical authority refuses new serial plan source advance before publication writes, preserving source, producer and existing execution bytes.
  - An exact currently accepted serial candidate publishes and retires normally, with canonical pointer and state shared locks plus existing task custody held through the actual new source-ref advance.
  - Existing retained checked/replanned transitions and accepted producer retirement remain restorable under the original task, archive, source and canonical bindings without new acceptance authority.
  - Existing direct authoring/Tier0 and already-advanced retirement recovery preserve their custody, journal and reachability protocol without fake product acceptance, new approval ledgers or blanket read/status gates.
  - Actual root, fresh generated and all supported updated manager consumers enforce the bounded new-source check while preserving project-owned product, policy, configuration, history and unchanged validation authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:14f328fcc5a6a11a57423a886a0b7fb5195a92285a570e4184313b4685dce776","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:670b7b32c92c41ce768e21c0b37712871f5992ff3929287f285503ffc733d2f7","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:2f05923c98177ab692565208045bd61b650667f11b4bc0adf59347bd8e3517fa","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:53e73f752ac2141e41741799222890d4b792b9d217065f1cb7dc1702663667ab","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:303575a39de8877294a3926885f36b917c7365a948febc6a966c912c1bb2e028","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 通常公開前の正式な受入れと候補内容の照合

## Decisions

- Tier2, classA, high implementation risk and low ambiguity. Parent-direct serial implementation owns acceptance; native Sol review remains independent. No writable delegate, policy change, replacement controller, new approval ledger, remote push, profile/account, permission or payment change.
- Use the source-published adopted controller, not candidate-selected bytes or timestamp caches. Load its exact Git source with the real physical C path, then let the unchanged canonical root/physical control and mode checks run before any local continuation imports or new source effect.
- Derive the actual current execution from the canonical repository pointer, not caller labels or an advisory. Retain existing pointer/state shared locks and task custody through source advance, and reuse canonical check completion for exact plan, target, review, focused/authoritative validation, accepted commit and preserved manifest.
- Recheck clean producer tip and actual source/journal phase. A resume that still needs source advance must pass the fresh check again. Already-advanced cleanup keeps its original verified journal/custody/reachability semantics, grants no new acceptance and must not depend on an unrelated newer execution.
- Preserve legitimate direct authoring/Tier0, retained transitions, legacy/unadopted projects and existing group-permit protocols without implying the new prospective guarantee for them. Do not make every read/status call a gate or treat a renamed plan task as a direct-task bypass.
- Change only the six declared manager, consumer-test, installed-test and changelog paths. Existing retirement/workflow/security policy and all frozen control paths remain byte-unchanged; required code/template alignment stays enforced by the existing checker.
- Regressions exercise actual source refs, task custody, refusal preservation and real merge-time lock contention, not source text, mock echoes or wiring. Installed checks must use the actual flat installed manager/guard/controller layout, not a root-only copied substitute.
- After focused proof, exact native clearing review, original full validation and canonical parent acceptance, invoke the reviewed updated normal publisher from the surviving source cwd and prove local dev publication, exact checkout/branch retirement and maintained restoration. This is an unfrozen scoped caller update, not controller self-adoption.
- Keep this neutral protected summary unchanged during closure. Issue56/40 are not wholly complete: identity/semantic truth, other effect entrypoints, destinations, permissions, payment and all other original conditions remain required and must not be unchecked, removed or silently waived.
- Preserve the exact six promoted dirty paths and all five source acceptance/completion conditions. Source561 remains terminal replan_required/replanned with failed lint, Medium finding, both predispatch input errors, formal counts and unknown consumption retained; never reset or correct the stopped run.
- Change the new Copier consumer helper only to explicit Root/installed branch argv for the same three tests. Do not use set positional resets or opaque forwarded arguments, weaken or extend the validator, remove a lane, modify frozen control, or treat a static input counterfactual as runtime proof.
- Run the existing static template gate first, then the full Root execution-state and validation-tools scripts plus the unchanged installed-consumer command on final target, a fresh genuine exact-target native clearing review, and both original authoritative commands unchanged in own locked environment. Source prior passes are feasibility/history only, never final-target credits.
- The existing reconstruction command parser admits the complete Root test scripts, not class selectors. Run python3 tests/test-plan-execution-state.py and python3 tests/test-validation-tools.py as strict supersets of the source focused classes, without changing the allowlist or dropping any source test; keep tests/copier-update.sh --require-copier and both original authoritative commands unchanged.

## Tasks

- [x] Preserve the promoted six-file candidate and canonical source/refusal invariants; rewrite only the new Copier fixture helper to explicit branch arguments for the same three tests and all Root/fresh/seven-updated consumers without changing the validator or control.
- [x] Run the existing static template gate before the full Root execution-state and validation-tools scripts plus the unchanged installed-consumer command; require actual normal/refusal/lock/retained/direct/cleanup and installed-consumer proofs on the final exact candidate.
- [x] Document only the bounded behavior and limitations, obtain a fresh genuine native exact-target clearing review, then execute both original authoritative commands unchanged in this own locked environment; record any actual failure before further work.
- [x] Scoped-commit and canonically accept only the exact reviewed final product, complete/archive without protected-summary edits, exercise the reviewed normal publisher from surviving source cwd, retire the exact task checkout/temporary branch and verify maintained source restoration.
- [x] Reflect only proven original56/40 subfacts through fresh configured exact-effect gates and server readback; do not check or close broad unmet conditions, push code, erase old stops/unknowns, or confuse this supporting reconstruction with Issue completion.

## Validation Notes

- Parent decision audit is outside active plans: original observation1a4a082f and final scope addendum linked by digest in the private task evidence. Offline fixture receipts establish feasibility only, never production genuine review, product acceptance or model/account authority.
- Source561 was admitted from published commit4a9bf502e5bad761b863e17f561bfe6361392196. The earlier86d summary-restoration commit and570 bc39 execution baseline remain historical evidence, not the successor source tip. The reconstruction publication determines the new execution source; accepted5bc and all old stopped/unknown records remain unchanged.
- The original lint and smoke authority is unchanged. Use only this task own uv run --locked environment. The already approved2.0.15 executable may be selected only in validation-child PATH where existing immutable fixtures require it; never execute or approve host2.2.7, alter global/native PATH or change a model/account/profile.
- Before any v1.4.5 before/after update test step, read the whole migration guardian rule directly. Use disposable clones only; never update a live downstream project, weaken an installed check, delete an original condition or retry a known blocked service route.
- Before Issue writes re-read exact current original bodies, apply the configured exact-effect gate and verify server readback. No closure or whole-condition check may be inferred from this single publication-path repair. Product links and code push remain unchanged.
- Before any active-plan write, split the retained canonical lifecycle witness from the direct-task/recovery witness so each acceptance and condition names the earliest actual relevant consumer command. Scope, original requirements, safety and all mandatory validation stay unchanged; no execution or review budget exists for these drafts.
- Successor admission must use actual shared reservation571 and schema4 contract with exact owner continuation quotation, all five source acceptance mappings, complete dirty promotion and original stopped-source records. No product edit until transition published and fresh supported execution admitted.
- Actual source561 targetca9: focused105/37/Root+fresh+all7update0 and initial genuine review none were followed by original lint1. Fresh postfailure genuine review Medium confirms static unknown-binding cause; smoke did not run. Source ledger is terminal replan_required after independently reviewed confirmed diagnosis. All history remains; no stale proof or consumption reset.
- Two native diagnosis preparations failed before model invocation due parent report caps/binding; both request/error histories remain. Full existing pure preparation subsequently succeeded before the genuine diagnosis. Neither failed metadata attempt is a formal native review or service refusal.
- New static gate is earliest structural correspondence only. Keep every original condition, acceptance, focused consumer guarantee and full authority; all final consumer/runtime/independent/full/publication evidence remains required.
- Read-only reconstruction of the first draft refused the original class-selector command before any transaction. Preserve that refusal. Whole-script forms are already allowlisted; only validation method/coverage expands, with the exact five source acceptance and condition texts retained. No new test runner dependency, allowlist edit or controller change.
- Published reconstruction source is dcf1751af77cd7a840ffda0f999ee1106f9d828a; actual new execution genesis is sha256:6d8137e486f3f378951751109f8b152cef76fee38682543686d3d359a57885d1. All six promoted product bytes/modes and the stopped source state/journal were preserved through the genuine metadata transition and admission. Original native route and effect-facing execution gate passed before the bounded correction.
- Only the new Copier helper argument construction changed in this successor. Root and installed branches pass the same three explicit selectors; all Root/fresh/seven-update registrations and the unchanged validator/control remain. Canonically recorded correction target is sha256:8ba8e27a203d7c15661607fa436164ada17e3f6da11f0766fa4a82a64240270e.
- Actual focused commands passed in declared order: static template check, full Root execution-state script (441 tests, no skips), full validation-tools script (779 tests, no skips), and unchanged require-copier command. Verified combined output digests respectively: sha256:cda00fe8e60651d79f439b56526fcb8b5c783f002912346267f1d1212389d5b3; sha256:5859b845220ac4b74c3c6c10d1db03a4403d3123f65d1fc3fad6eb848b05fb74; sha256:35fa3a2f60385fd39d9023b796b3c9536b2977ce050afc72d848983dc994632b; sha256:8fdcada994996128a2a18db4b484e2ca304abfcf9a5450ee37e04d20159418a6. Actual serial checks passed in Root, fresh, earliest-supported, oldest-supported, latest-stable, v100-repair, oldest-disabled, oldest-explicit-disabled and mature-customized-project consumers; original preservation checks remained.
- Canonical focused and seven-case preflight admissions passed. A fresh original pinned native read-only review independently matched the exact target and all plan/policy/specification identities, returned REVIEW-VERDICT: none, and was admitted once to the existing canonical reviewer registry. Main-session review of its actual final text accepted only this bounded current-target finding result; review observation sha256:056f6014ebd2e3909b030880678355c3cc40838b6f7045ead093f79fea801ea1. No product writes, tests, build, network/account/session discovery or helper delegation occurred in that reviewer.
- Both original authoritative commands ran unchanged in this task's own locked environment and passed. Actual combined output digests: lint sha256:3bd4d94b6fa0293f75fba8a24f74804325a61a3f6741c3ef8fa576162fec63cd; smoke sha256:70b271a87058743881686a1c2fb7eab93973716eaa1d8921f04ce5e5208a1846. Only the retained already-approved executable was selected in validation-child PATH; no global/native/account/profile/provider/permission/payment change.
- Main accepted the exact six-path product at scoped commit eaa62374b947f3e8b5e1892865143350eb3be02f; canonical implementation acceptance and completion gate passed with accepted candidate digest sha256:8ba8e27a203d7c15661607fa436164ada17e3f6da11f0766fa4a82a64240270e. Source561's failed lint, Medium, metadata preparation errors, stopped ledger and known/unknown history remain original history, not erased or reused as this target's success.
- Fresh unchanged original56/40 bodies and original configured GitHub identity were checked before the exact public-effect gate. The bounded product-acceptance comment https://github.com/rectaris/temp_project/issues/56#issuecomment-6900964838 was posted and verified by independent server GET; it explicitly withholds source-publication/retirement and broad Issue-completion claims. Original56 body, three unchecked rows and open state were verified unchanged; no code push. Effect observation sha256:dac170c2530147dfa824da2290a71ca786c102bd4158e6057a8a0ce8b70a3f23.
- These lifecycle bytes are provisional preparation for the existing normal publication transaction, not a report that publication or retirement already happened. Parent closure-order audit sha256:d16e53835ac723cd8e0475965c156e2913146f1b4f38ff6f0bacb27fd6707e48 requires actual normal publisher zero exit, exact producer checkout/temporary-branch absence and maintained source restoration before the global task is marked complete. Preserve the admitted protected summary and all five conditions; no widened retention option, hook, controller, new authority or history reset.
