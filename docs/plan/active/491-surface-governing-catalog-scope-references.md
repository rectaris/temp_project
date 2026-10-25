# Surface canonical governing catalog references in existing optional scope candidates

status: in_progress
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/492-complete-scope-fixture-canonical-catalog-inputs.md
primary_invariant: Optional scope diagnostics expose only source-bound canonical catalog declarations for explicitly declared governed paths; unsafe or ambiguous data stays unknown, referenced source files are not opened and no scope, digest update, profile selection or execution authority is granted.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Original source484 authoring output used --scope-candidates but omitted both governing catalogs; retained failed profile evidence and independent diagnosis bind stale digests outside its seven-path scope. Checked488 separately accepted their correction. No failed operation is rerun.","kind":"reproduced_defect"}
  - {"evidence":"Actual current render_candidates on the explicit root/template evaluation-policy pair exits0 and emits no catalog candidates. Source already offers bounded stable no-follow single-link data snapshots and existing registration rows; canonical catalogs declare governing_sources path/content_digest data.","kind":"existing_mechanism"}
  - {"evidence":"Existing _installed_scope_observation_case invokes delivered optional diagnostics through fresh and supported Copier update lanes. Extend this existing helper and root/generated CLI regressions in place; source/spec/test counterparts are already registered.","kind":"existing_mechanism"}
completion_conditions:
  - Existing --scope-candidates suggests each canonical root/template or installed catalog whose unambiguous normalized governing_sources path/digest declaration refers to an explicitly declared path, retaining catalog digest evidence and existing wildcard scope correspondence without changing the input or write scope.
  - Missing, unsafe, malformed, duplicate-key, conflicting or unsupported catalog data remains unknown without payload execution or following governed/optional asset paths. Ordinary authoring without diagnostics and every profile selection, validation, digest and authority boundary remain unchanged.
  - Root, generated-layout and actual fresh/supported updated installed CLIs expose the same declared-reference candidate and omission/coverage behavior, preserve unknown and no-authority boundaries and leave product, policy, history, source inputs, state and reservations unchanged by diagnostic extraction.
completion_witness_map:
  - {"condition_sha256":"sha256:a2d1e80cb591943fbcf86f01b3f1dab48bbf149206fef302d0d4d70bb20d942f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:8aa91289fc47e3b4b98aa7c587fb0b34dee8cdbf6b9bee70d6f94cc58cbfd6dd","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:5b7e29d58009f92bccf5ba0f680dc4fb162039812187d45f86da1b2337f75b47","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - tests/validation_tools/plan_authoring.py
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - tests/test-validation-tools.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/488-integrate-paired-elapsed-governing-catalogs.md
required_specs:
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and actual fresh/updated installed optional scope diagnostics expose canonical governing catalog declarations for explicitly declared sources, retain unsafe/ambiguous correspondence as unknown and never read referenced assets, execute catalog input, modify scope/catalogs/selections or grant product, profile or execution acceptance; whole-Issue coverage and efficiency remain unproved.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:07b002c0672bd467478315ec4f28996905d117c4f1ab4ff36bc109ba1cec2656","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring after490 local publication and before any diagnostic product edit. Reuse accepted execution ancestry and canonical reviewer registry without reopening any stopped source.
  - Existing profile validation, product acceptance, local publication, Issue evidence synchronization and remote code publication remain separate; no static candidate result waives any gate.
checked_summary_ja: 仕様書を参照する既存登録簿を変更範囲候補に示す

## Decisions

- Tier1 with one acceptance item and unchanged advisory, security, validation and external-effect authority. Start only after accepted490 is managed-published; use serial parent-direct necessity-1 and the inherited canonical reviewer registry.
- Read only fixed existing canonical catalogs through the same Source boundary: docs/agent/harness-instructions.json and its template counterpart in root, or the installed .project-agent-workflow/docs/agent/harness-instructions.json. Parse only bounded data; never import or execute catalog input, enumerate directories or read a referenced governing/supplemental asset.
- Use existing registration diagnostic rows to describe declared catalog-to-source correspondence with catalog source/digest evidence. Suggest only references matching explicit write paths; existing wildcard coverage needs no redundant literal entry. A declaration is not proof of current digest agreement, runtime use, semantic necessity or required edit.
- Keep unavailable, unsafe, malformed, duplicate-key, unsupported or conflicting declarations explicitly unknown rather than successful empty coverage. Do not implement a second profile acceptance validator or bypass the existing full checker; this projection is advisory source extraction only.
- Do not change catalog bytes, profile selections, comparison rules, scope admission, reservations, ownership, controller adoption or runtime state. Existing diagnostics and ordinary no-diagnostic authoring retain their contracts.
- Extend existing actual CLI regressions and delivered fresh/update helper, with normal/reference and adversarial no-follow/ambiguity examples. After actual smoke proof, mirror the specification and changelog; main owns exact-target independent review, every unchanged focused/full check, commits, archive and managed publication.
- This prospective independent improvement does not resume source484, source478 or any stopped execution; preserve original candidates, failures, findings, service refusal and unknown effects. Original Issue17/35 requirements and unmeasured comparative efficiency remain unchanged.
- Owner request authorizes evidence-backed Issue updates and autonomous next-goal selection only within existing boundaries; no code push, PR, merge, release, deployment, account/payment/runtime configuration or execution-controller adoption is part of this plan.

## Tasks

- [ ] Implement mirrored source-only canonical governing catalog reference extraction in existing optional scope diagnostics.
- [ ] Add actual root/generated CLI and existing installed fresh/update scenarios for declared/omitted/wildcard references, malformed/unsafe/ambiguous data and nonmutation without following referenced assets.
- [ ] Exercise actual normal and counterexample CLI paths, then mirror existing diagnostic specification and changelog.
- [ ] Obtain genuine exact-target independent clearing review and every unchanged focused/full witness before committing and accepting the reviewed product.
- [ ] Complete/archive, normally managed-publish and retire the exact task, then update only supported Issue checks and select/start the next reachable requirement.

## Validation Notes

- Parent verified original source484 omission, actual failed digest bindings, independent diagnosis and checked488 correction, then reproduced the absent catalog candidates using the current published optional renderer. This is bounded missing correspondence, not proof that earlier bounded extraction violated its contract.
- Full decision audit and parent causal mapping remain under the external unnumbered issue17-catalog-scope and improvement-analysis records. Main completed the exact Issue17 requirement mapping after a read-only Orca helper settled with that portion incomplete; generic helper findings remain advisory.
- Resource-control prototypes confirmed local transient memory settings but add a separate host-effect design. They remain outside this narrower evidence-backed correspondence fix and supply no resource-feature completion claim.
- No new controlled domain label is introduced: reuse the existing registration row, canonical governing_sources field and concrete referenced paths. Numbered plan bytes stay provisional until normal authoring publication.
- The declared focused command python3 tests/test-validation-tools.py exited1 after665 tests with one failure: PlanAuthoringTest.test_scope_candidates_preserve_direct_generated_hook_and_tentative_root_only, release-project case, line989 global no-template-path assertion. Original output sha256:d1af5aebfddf54214ab5a4e9fb9daf4a009ec4e219d5b943477e35c69e6d956f and target389433e69b9ee33d544ce96ccf34f62221ab808bc925de9f19ed064dbf0f286b were recorded as focused-validation-failed-01 before classification. No later focused or authoritative command ran.
- Parent performed only bounded read-only diagnosis with the unchanged program and explicit authoring input in a disposable fixture. The current scope_fixture copies neither canonical governing catalog. The new unavailable-catalog projection consequently adds one unknown template catalog row with no related path; the existing root_only row stays unknown and unchanged.
- Supplying only the two existing canonical catalog data files to that disposable fixture removes the unrelated catalog rows while leaving the root_only row and input SHA-256 unchanged. Observation sha256:7dfc0de827edb5782a4b7cc773f958ffc7fad74cb0d8d21c23fb4e9996380bd5 is diagnosis evidence, not a repair, test pass or product acceptance. Every existing assertion and dedicated missing/unsafe catalog counterexample remains intact.
- The ledger is diagnosis_required. An earlier clearing product review does not confirm this later failure; fresh independent post-failure diagnosis must establish the cause and affected invariant before any classification, correction, validation, acceptance or archive operation. No product file was changed after the failed capture.
- Fresh independent native diagnosis review4 identified the deterministic unavailable-template-catalog/root-only-fixture interaction, using the exact post-failure target and invariant. Its uncertainty about the original output bytes remains explicit; parent observed the original sole failing test and retained those bytes rather than rerunning the failed suite.
- Main recorded diagnosis-confirmed-01 and fixture-prerequisite-classification-01 under the same execution genesis. The run is now repair_required and stays stopped; no correction or validation inside it is authorized. The bounded separate prerequisite may change only tests/validation_tools/plan_authoring.py and CHANGELOG.md, retaining every assertion and dedicated unknown counterexample.
- The separate prerequisite completes ordinary root/generated fixture catalog data through the existing copy mechanism. It does not clear the source applicability finding, accept this feature or authorize resumption. Only its exact independently reviewed, validated, committed, checked and published repair may support a fresh linked source run; that run must preserve unknown evidence without implying an unrelated writable candidate and pass every original witness.
- Checked authoring input762b9f75eb2a748502791b7f4a347a0cd572fc540d2544299c549a57dc69697b admits the exact classified two-file prerequisite492. This predecessor and deferral are lifecycle-only publication records, not source product acceptance. Source retention receipt7d011cb3cf0ecd3e4589ca2f36503c1eb89065f3608e532780a32738c0d350b9 preserves the original six-path candidate/index/custody separately; the original stopped checkout is not rewritten by this authoring.
- The separate fixture prerequisite is uniquely checked at docs/plan/checked/2026/10/16-31/492-complete-scope-fixture-canonical-catalog-inputs.md. Main independently accepted its exact reviewed two-file product commit e6e71431ec3e61165678bb4ecf92529a83aab3c4 after actual root/generated fixture smoke,36 focused tests, fresh clearing review and both unchanged authoritative commands; this proves only the classified fixture prerequisite.
- Actual managed publication6641327dd6e9d2150c82954d719f36ccb3d4665f reached local refs/heads/dev, removed the repair worktree and temporary branch, and relocated its ignored evidence. No remote push or source feature acceptance is inferred.
- This separate Tier0 lifecycle transaction only rebinds that same prerequisite archive and prepares source activation for later checked_repair_resume. Requirements, primary invariant, scope, acceptance, safety, original validation commands and cumulative review history are unchanged; audit2d19649c7b86a23d8618f8b1c6917e0785eac57fc7f339890cb7927b360cd950 remains outside numbered plans.
- Activation is provisional until this lifecycle task passes its own unchanged root validation and managed publication. The original source execution remains repair_required with unchanged ledger/candidate/custody; its applicability finding is unresolved. A fresh linked source execution must verify the exact checked-repair proof before any retained candidate reapplication, correction, review or source validation.
- This separate activation authoring passed both unchanged root commands in its own locked environment with unchanged provisional source-plan/index bytes: scripts/lint-project-workflow.sh outputc6e357225ffeaf7273ef21e06bd76affba998a7de587e28f68a9e67fc62dce36 and tests/smoke.sh outputda84ebc278fde769d71b9eb1b433d6748a813929b49f84511709b668559b8b76. Main verified actual bytes and admitted lifecycle-only proof34e217724aaf8f14507e5cd2ace07c6db9ea93a067d9b56b465e2328f8594af1. Managed publication/retirement remain subsequent obligations; these results are not source491 focused/full witnesses or feature acceptance.
