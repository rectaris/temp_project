# Restore bounded nonexecuting scope diagnostics on the current local source

status: replanned
task_types:
  - template_workflow
  - planning_docs
  - security
  - task_worktrees
  - external_services
review_class: B
human_design_required: no
human_approval_status: approved
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Public PR43 product d380032c6fc27111d373d90c852e8a62ee10176c already passed independent exact-source assessment, all five declared local checks and actual CI 40765806813 (six jobs). Its bounded isolated diagnostic functions, three constants and standalone helper introduce no new package or controller.","kind":"existing_mechanism"}
  - {"evidence":"Exact-source Root/generated private343 copies executed a declared yaml.py marker while exiting zero. Identical minimal-credential-free fixtures using public479 exited zero without the marker or byte changes. Original results and the private safety gap remain explicit; no repository product was edited.","kind":"bounded_prototype"}
  - {"evidence":"Ordinary check AST outside the diagnostic branch and top-level imports match private343/public479. Keep all private-only authoring bytes outside that function. Existing helper parity, source/generated delivery and update registrations are already present; no new module or catalog is needed.","kind":"mechanical_transformation"}
  - {"evidence":"Offline prototype04 transferred two accepted diagnostic functions, three literal constants and the helper into private343 copies. Both actual CLIs exited zero, kept source bytes and exact reverse-dependent/unknown behavior, and did not execute the shadow. Prototype03 omitted a constant and failed; retain it. Full current-source contracts and real installed consumers remain to prove.","kind":"bounded_prototype"}
completion_conditions:
  - Current Root and generated diagnostics use the accepted bounded isolated nonexecution and owned-child-lifetime boundary, retain declared syntax/static-graph observations and honest unknowns, and neither execute inspected source nor grant authority.
  - Current private structured and legacy authoring, ordinary checks, digest-only output, structural refusals and check-only shell behavior remain intact; diagnostic use does not mutate input or command-directory bytes.
  - Actual fresh and updated Copier consumers exercise the corrected installed diagnostic contract without weakening or losing project-owned artifacts, policy, configuration, plan history or validation.
completion_witness_map:
  - {"condition_sha256":"sha256:ea1696b741aee50463009943733c5335aac7485b63ec1adf5c090c9a124ce268","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest"}
  - {"condition_sha256":"sha256:1d19648c12b37445bf447f18aa2ecd0b22b1ea69960d9a29aed56f18ed0142ef","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest"}
  - {"condition_sha256":"sha256:0db02e5a5274709eee1c2993c4d4b7f2d2fda4b4d8d60c634097d583cbca6ae5","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - tests/validation_tools/plan_authoring.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/project_workflow/worktree_guard.py
  - docs/agent/git-retirement.yaml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py PlanAuthoringTest
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Actual current-source Root and generated check CLIs keep declared observations and unknowns while refusing runtime/data overlap or unavailable child observation before helper launch, bounding records/output/framing and cleaning the owned group on success or failure; declared source is not executed and no authority is granted.
  - Existing private structured/legacy authoring, write and check defaults, raw-input digest-only output, structural refusals and generated check-only shell behavior are preserved, with no declared-input mutation or command-directory bytecode from diagnostics.
  - The corrected semantics pass on real fresh Copier output and supported updated consumers with complete existing delivery and retained project-owned code, configuration, policy, plan history and unchanged validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9c092f7e81924dee0716f6893c9d6dc146846350436c664df4c1f5f031a893d9","stage":"focused","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest"}
  - {"acceptance_sha256":"sha256:78eb5c6569c3bdf1413ba0309d9b588d0cfaeb272f25a5ebc55fc47763860109","stage":"focused","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest"}
  - {"acceptance_sha256":"sha256:0f84be8731d7ab9ef6248d4e74b812b5ef140c125b90fa79ed0de484a579160a","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/507-restore-current-scope-diagnostic-nonexecution.md
replan_contract: docs/plan/replanned/contracts/507-scope-runtime-alias-and-probe-lifetime.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/508-close-scope-runtime-alias-and-probe-lifetime-gaps.md
inherited_acceptance_digests:
  - sha256:9c092f7e81924dee0716f6893c9d6dc146846350436c664df4c1f5f031a893d9
  - sha256:78eb5c6569c3bdf1413ba0309d9b588d0cfaeb272f25a5ebc55fc47763860109
  - sha256:0f84be8731d7ab9ef6248d4e74b812b5ef140c125b90fa79ed0de484a579160a
checked_summary_ja: 現行ローカル版の診断で対象コードを実行しないよう修正し、出力制限と子プロセスの終了管理を揃えた。

## Decisions

- Use current private local dev 343dbbbe4278adc7f755211e5d5ef4502e6d3195 as the product baseline. Normally publish checked authoring first, then prepare the exact plan-bound implementation checkout. Never mix this source fix into public Plan411 or replace the whole private authoring library with the older public one.
- Port only the complete accepted diagnostic closure: two support functions, three literal diagnostic constants, the existing optional check branch and standalone helper. Keep all other private authoring logic and the existing optional flag contract; preserve raw digest-only suppression and ordinary checks.
- Use the existing accepted fixed-argv isolated non-bytecode child, minimal environment, runtime/data overlap refusals, bounded records and framed output, actual non-reaping child-observation probe and owned-group cleanup. No filename exception, in-process fallback, parser growth, catalog, new package or new execution controller.
- Use Tier2 with three semantic acceptance items and existing focused commands. Preserve old private semantic cases; adapt the accepted safeguards and real fresh/update consumer exercises without wiring, copied-source, forwarding-only or wording tests.
- Existing helper parity, source/generated delivery and update inventory membership are already present and remain unchanged. Add no redundant registry or mirror convention; the changed helper and test semantics must still pass existing production alignment and actual consumers.
- Before admission use the installed ordinary structural check without the unsafe diagnostic flag, and an independently accepted public43 external analyzer with explicit --root for advisory scope correspondence. Candidate fix code never admits itself, and advisory output grants no scope or acceptance authority.
- The parent owns all writes, exact-target independent source assessment, current-source focused and unchanged authoritative validation, commits, normal local publication and lifecycle. Keep the explicit initial-implementation owner instruction and original adopted7501 parent control; fabricate no legacy/schema8 genesis or receipt, reset no historical count and never operate source478.
- Completion is local integration into the exact source refs/heads/dev after acceptance, not remote publication. No private-dev push, main merge, release, credentials change or operational controller adoption. Existing authorized public Issue communication is separately gated; public43 CI is not a witness for this distinct private target.
- Keep the private safety checkbox incomplete until actual local integration and current-source proof. Preserve Plan485/506 historical acceptance, prior findings, refusal and consumption evidence; whole Issues16/18/23 remain open.
- Fix this confirmed safety defect before separate responsibility extraction. Retain the concrete worker-alignment/authoring-family mixing observation for later work; do not move checker responsibilities or invent dependency prohibitions in this plan.

## Tasks

- [ ] Transfer the complete accepted diagnostic closure into the existing Root/template family without replacing private-only authoring logic; preserve ordinary and digest-only paths and the check-only shell boundary.
- [ ] Adapt semantic counterexamples and ordinary private contracts, and run the same corrected behavior through actual fresh and updated installed consumers with existing delivery registrations.
- [ ] Document only the actual isolation, bounds, unknowns and runtime/ownership preconditions in aligned existing specifications and changelog.
- [ ] Obtain an independent exact-target source assessment and execute the declared focused commands and unchanged mandatory lint/smoke in the implementation task own locked environment; retain all actual outcomes and diagnosis gates.
- [ ] Commit only the accepted exact scope, normally publish it into the original private local source branch, remove the task checkout/temporary branch through the managed path, then normally complete/archive this same Tier2 plan and accurately update Issue16.

## Validation Notes

- The confirmed private343 Root/generated marker execution and safe public479 same-fixture results are retained in the parent-owned exact-source comparison. They prove source divergence, not live exploitation or credential disclosure.
- Bounded prototype03 failed before helper launch because the timeout constant was omitted. Its original failure remains retained; the subsequent decision audit expanded the literal implementation closure, and prototype04 succeeded in both copied profiles without repository writes. These are feasibility observations, not full current-source acceptance or actual Copier proof.
- Current-source ordinary check AST excluding only the optional diagnostic branch is equal to public479; all other private authoring bytes stay private and unchanged. Full private structured/legacy/default/failure behavior still requires the declared semantic witness.
- The installed private diagnostic is known unsafe and is not used as this plan own admission authority. Use existing normal checked authoring and the separately accepted external public diagnostic only as bounded advisory data under the explicit first-implementation parent path.
- No unavailable original, stopped run, runtime refusal, unknown consumption or candidate policy is cleared. This is independent prospective code repair under the standing Issue-development instruction, not source478 replay, controller adoption or a historical acceptance rewrite.
- The product destination is local private dev only; public PR43 publication and CI remain separately recorded and cannot stand in for acceptance of this source-specific integration.
