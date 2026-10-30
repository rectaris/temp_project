# Bind runtime-cache fixtures to the actual isolated child cache

status: in_progress
primary_invariant: Known-runtime cache fixture aliases are the actual file imported by the same isolated -I -B interpreter despite a parent cache prefix. Preserve every root/generated role, real read, refusal, pre-helper and byte-integrity check. Change only root fixture construction and changelog, not production guards, controller, policy, inventory, authority or environment settings.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Prefixed early Copier stopped in the unchanged shared-runtime fixture: parent py_compile used its prefix but the -I -B child imported another cache. Failure sha256:0ebcdc4d356fdd1e2daf738bf5edd25c7a43d9448844afccd8031a88857fcd2a; actual cache/guard contrast sha256:4d71fe94579539128654d82dd69e90f270dd789725f8e33fb5744fe4f29e2a5e. This does not establish a production guard defect.","kind":"reproduced_defect"}
  - {"evidence":"The second existing known-interpreter/cache test was launched once with a real fresh parent PYTHONPYCACHEPREFIX and unchanged source; root and generated loaded-cache cases failed the actual cache-read marker assertion. Retained sha256:46c5a99125e89d96b6708df227347e84ed1bbf63f59c95cadb4ff1b62e7c395d. Its intended guard refusal was not established by that failed run.","kind":"reproduced_defect"}
  - {"evidence":"Same -I -B compiler probe, parent prefix off/on, selected module.__cached__, linked the actual runtime cache and observed existing guard refusal in both contexts: sha256:8b27518aa52a9927106764631b2b8702c72a1cdfaa7b571be778361784b24912. Owned temporary fixtures were removed. Existing consumers retain all5 roles, real read, no helper dispatch and bytes.","kind":"existing_mechanism"}
  - {"evidence":"The existing unittest runner imports PlanAuthoringTest and uses unittest.main, supporting the declared two method selectors. The existing real Copier harness imports the root installed fixture and already exercises fresh/all7 supported update lanes. No new test/module/inventory or generated counterpart is needed.","kind":"existing_mechanism"}
completion_conditions:
  - The shared-renderer root/generated fixture selects the cache actually imported by the same -I -B child despite a real parent prefix, checks actual cache equality before its guard call and retains all5 roles, genuine refusal and exact original-byte assertions.
  - The known-interpreter/cache root/generated fixture selects that actual isolated-child cache despite a real parent prefix, proves the real cache was read, refuses before helper dispatch and preserves the original bytes and interpreter case.
  - Real disposable fresh and every supported Copier update consumer succeeds with the same prefixed parent; ordinary smoke and the unchanged original suites retain genuine alias checks and project-owned data. No production guard, control permission or installed test counterpart is changed.
completion_witness_map:
  - {"condition_sha256":"sha256:ec1d8c2fee96852b71d835d19e384da434a59d3268f1db60f2a55e4df6a0e804","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest.test_scope_shared_renderer_refuses_known_runtime_data_aliases"}
  - {"condition_sha256":"sha256:c3e9379f628458b9a02d00c3999cec15f11663d3c09cce7eb692bb5d5fc3946c","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest.test_scope_known_interpreter_and_loaded_cache_refuse_data_aliases"}
  - {"condition_sha256":"sha256:79e3b35e52ffe8aab4ab8fd07c2abaf0022ee0b8c561233dce2e50e09e096915","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - tests/validation_tools/plan_authoring.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - tests/test-validation-tools.py
  - tests/copier-update.sh
  - scripts/project_workflow/plan_scope_candidates.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/plan/checked/2026/10/16-31/517-reject-duplicate-comparison-input-files.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py PlanAuthoringTest.test_scope_shared_renderer_refuses_known_runtime_data_aliases
  - python3 tests/test-validation-tools.py PlanAuthoringTest.test_scope_known_interpreter_and_loaded_cache_refuse_data_aliases
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Both existing root/generated cache fixtures use the actual cache of the same -I -B child despite a parent prefix, retaining real reads, refusal, no helper dispatch and byte integrity. Prefixed focused tests and real fresh/all supported update consumers, ordinary smoke, exact-target independent review and original lint/smoke pass. Production guards and authority stay unchanged.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:b6070594606524e5891645e205eb4be0580bbb9b7afb5beeffcb71f5122e26d0","stage":"focused","witness":"python3 tests/test-validation-tools.py PlanAuthoringTest.test_scope_shared_renderer_refuses_known_runtime_data_aliases"}
checked_summary_ja: 検証fixtureのcacheを隔離Pythonの実入力へ合わせる

## Decisions

- One Tier1 indivisible actual-child-cache invariant with exactly one acceptance and two existing root product paths. Accepted517 is checked, locally published and retired; retain necessity-1 Git7501/B2, the canonical reviewer registry, all known/unknown consumption, eight deferred obligations and non-runnable source478. No worker or controller adoption.
- Keep both production guards and entrypoints unchanged. The defect is parent fixture construction, not a reason to reject unused files or widen the runtime/data boundary. Retain the intentionally reassigned typed-metadata fixture unchanged.
- Add one small private same-file fixture compiler used by the two actual-loaded-cache consumers. Invoke the same selected child Python with -I -B, compile only the owned module through stdlib py_compile, return its path as JSON and preserve existing setup/child time bounds. Do not infer the child cache from parent settings or add a runner/module/cache schema.
- The shared source role needs no unused parent bytecode compilation. For the cache role, verify module.__cached__ equals the selected cache before linking/guard invocation. Keep every5-role shared case, root/generated case, known-bootstrap real read marker, no helper dispatch and exact original-byte assertion. Do not replace them with wording or mere failure assertions.
- Reuse the existing permanent tests; add no wording, source-shape, mock or forwarding test. Run all3 declared focused commands with one fresh parent-owned temporary PYTHONPYCACHEPREFIX, retaining the actual context and numeric statuses. Exercise ordinary-context consumers separately. Neither context replaces the other or erases old failures.
- The third focused command runs the unchanged full real Copier harness with that parent prefix: fresh/all supported update lanes, preservation and migration checks. Read the whole migration guardian before its steps. No skips/live downstream update. These root-only fixtures are not installed and need no generated counterpart or new registration.
- Run the existing early selector print-only then actual selected diagnostics after maintained-state/operation gates permit. Keep detected stage, any unresolved mapping and extra burden; diagnostics never replace declared focused or the unchanged original lint/smoke through the task-owned locked environment. Formal authoritative failure starts diagnosis_required before repair.
- Main owns serial implementation, genuine exact-target independent native review, captures, validation, granular product and closing commits and managed publication/retirement. Both consumers share one helper/file, so do not split simultaneous writes or add a parallel execution group. Finished Orca role tabs stay closed; no new visible role is required for a mechanical single-invariant slice.
- Author in one exact direct-task checkout, publish the checked active plan before code edits, then prepare its exact plan checkout. Private inputs/evidence0600. Preserve old Validation Notes bytes, append proof, archive normally, then separately publish/retire and update Issue15/17. No push, PR/merge/release, account/provider/payment change or controller self-adoption.

## Tasks

- [ ] Publish the checked bounded plan and prepare its exact plan checkout from accepted517 without reopening a held source.
- [ ] Repair only the two existing actual-loaded-cache fixture constructions and shared precondition; exercise ordinary/prefixed real consumers and update the existing changelog after smoke proof.
- [ ] Obtain genuine final-target independent clearance, pass all3 declared prefixed focused commands and the unchanged original lint/smoke in the own locked environment, then accept the matching product commit.
- [ ] Append exact proof without rewriting old Validation Notes, complete/archive normally and commit the closing transaction. Later managed source publication/retirement and Issue reconciliation remain separate actual actions.

## Validation Notes

- The user requests autonomous Issue-driven development under Orca supervision, with scoped completed feature/condition checks, retained unknowns and finished role tabs closed. Main chose this concrete fixture defect from actual517 development evidence, not a new evaluation feature or stopped-operation retry.
- Decision audit issue17-isolated-cache-fixtures-decision-audit.txt and original bounded failing/feasibility captures stay in private parent evidence outside numbered plans. Current source is accepted517 publication1ac143e2599d5adf283857fbfe05365b49a51938; no product change or new numbered plan existed when feasibility was established.
- Actual post-retirement current-work restored accepted517 and relocated native evidence with eight retained obligations, cumulative known corrections81/diagnoses8/formal reviews130/reconstructions5/requests142 and unknown history. Keep source478 retained non-runnable and its unresolved findings/refusal unchanged.
- The two consumers share the actual isolated-child cache identity invariant. The distinct typed metadata fixture explicitly sets module metadata to its chosen file and is intentionally outside this repair. No production guard, installed code, policy, suite registration or validation authority changes.
- The first authoring check refused overlong feasibility text before plan write. Keep that exact input/output; the corrected input fits existing400-byte text bounds. A parent precheck also caught the combined202-byte witness exceeding200, so split the same2 existing tests into separate commands, not a weaker witness or requirement.
- Before publication, correct the provisional task wording from both focused commands to all3, matching the already declared unchanged witnesses. Preserve earlier private authoring input/write evidence; no requirement, acceptance, scope, witness or authority changes.
