# Report retained PR input version correspondence without changing decisions or authority

status: in_progress
primary_invariant: Optional retained PR version correspondence derives only from the existing validated same-identity state and stays advisory, preserving default output, retained records, writer/schema behavior, privacy, bounds and all authority.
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
  - {"evidence":"Existing normalize/reconcile/validate_state retain repository/PR/kind/source IDs, source/target revisions and decisions; report already serializes under the same private reader, lock and output cap. No new ledger or acquisition is needed.","kind":"existing_mechanism"}
  - {"evidence":"Actual root/generated CLI22 calls retained six versions through time, location, body, target and nonconsecutive identity changes while report showed only latest/count; old decisions stayed historical and absence intervals were not stored. Observation dee0b8f070820d303eeaaddec92fe3e416e1356fbed4d756bd5e2ef0cb1158bd.","kind":"bounded_prototype"}
completion_conditions:
  - Add report-only --history using existing validated private PR state. Emit stored versions with one-based version_number, exact changes_from_previous and nearest previous_revision_target_match inside each existing identity; keep defaults, source/target fields, decisions, schema, locks, bounds, pending hints and authority unchanged.
  - Distinguish source time/location/body and target/head changes; never merge different kinds or IDs, reuse historical decisions, infer defect recurrence/cause, missing acquisition counts or absence intervals. Refuse corrupt, unsafe and oversized data before stdout with original state preserved; keep current classifications and CI semantics.
  - Keep root/template implementation and PR policy aligned; exercise actual root/generated/fresh/updated consumers and supported Copier preservation. Pass exact-target independent review and every original focused/mandatory suite, retaining old stops and unknowns without claiming complete Issue29 or measured effects.
completion_witness_map:
  - {"condition_sha256":"sha256:740955f119be8e4c0b121e9e119ca2ae13e72870298dec60111ce3384bf38ada","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:d08ee5e1631f9103fc8e84e14859fa25b307507e15b842a6761eb72ff80b47cb","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e48eef29b2a8b5be38f9d8dac9d417f42ff71772f4e54f20ffcc76905543cb61","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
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
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Add advisory report --history with saved per-ID versions, exact prior-field differences and nearest revision/target matches; preserve source/decision history, defaults, schemas, private state, bounds, CI and authority. Verify root/generated/fresh/updated behavior, exact-target independent review and original validation; infer no cause, safe reuse or whole-Issue effects.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:28b67df13d6966760b9acc934730f5699e7e5784f8c47bb46b6606716751957f","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 保存済みのPR指摘について、元の識別子に沿って版本の変化と過去の一致を任意で表示する。

## Decisions

- Tier1 with one indivisible acceptance and six exact product paths. Optional advisory report output only; no new storage schema, cause taxonomy, collector, scheduler, controller or validation/external-effect authority.
- Add --history only to report; preserve byte-for-byte default reports and every existing writer. Keep state schema1/schema2 and present/classification/CI/request semantics. Use the existing private state reader, lock and complete bounded canonical renderer; do not replace state for reporting.
- In each existing repository/PR/source-kind/numeric-ID identity, add version_history in saved order. Retain source, revision, target_digest, head_sha and decisions; add one-based version_number, exact source-field/target/head changes_from_previous (null for first), and nearest prior same revision/target version_number or null. Use a linear index, never text similarity, timestamp heuristics or cross-ID grouping.
- History equality is only a saved revision/target pair, not all version fields, currentness, authenticated provider origin, defect recurrence, shared cause, repair completion, or decision/review/validation/permission reuse. Missing acquisition counts and disappearance intervals stay unknown; historical decisions remain historical.
- Concrete referents and output meanings were sealed before naming in the source-repository advisory contract; the audit draft d530299f50ecb328993bf33a9d58ea23daf16698d4acc72f845e3b952f76aba8 remains outside numbered plans. No independent semantic clearance is inferred from advisory closure.
- Reuse existing PrReviewIntakeTest and actual installed refresh consumers for behavioral regressions; verify same-ID transitions, separate kinds/IDs, nonconsecutive matches, default bytes, current decisions, CI coexistence, private-state immutability and refusal. No source-text/wiring/forwarding tests; update paired PR policy and changelog only after actual smoke.
- Previous546 publication addf959ac1e98fd9a44cee3428a95a647fbd20d6 is accepted and retired. Retain adopted necessity-1 serial parent_direct, controller2b212a2ff731b0bae3eea870af819e6683b7043c, original reviewer registry, cumulative171 formal/187 requests/99 corrections/13 diagnoses/8 reconstructions and unknown history. Use a genuinely new0700 private external parent before genesis, never normalize or reopen542/425/521/478.
- Main owns checked authoring, implementation, native receipt admission, validation acceptance, lifecycle, commits and managed local publication. Orca manages tasks only; no writable helper, parallel execution group, new agent tab, code push, release, controller adoption, provider/account/permission/payment change or old refused-run retry.
- Author in a bound direct task and managed-publish its plan before sole plan-bound implementation. Prepare truthful prepublication Issue29 evidence payload and next-goal assessment, then perform actual archive/publication/retirement and exact authorized Issue reflection/readback as parent follow-through before task success.

## Tasks

- [ ] Publish checked exact authoring and retire the direct task; prepare the sole plan-bound checkout and original policy/registry with a new0700 state parent, then admit genuine native route and the execution gate before product writes.
- [ ] Extend existing report with explicit --history, same-ID saved versions, prior-field differences and nearest revision/target matches while preserving default bytes, all existing state/writer/CI/privacy/resource/authority behavior.
- [ ] Exercise actual root/generated CLI and real fresh/updated installed consumers with normal and counterexamples; add only consumer-visible deterministic history/refusal regressions in the existing test file.
- [ ] After smoke update paired PR policy and changelog, obtain exact-target independent clearance, run every original focused/mandatory suite in this checkout own locked environment, commit accepted product and append truthful final validation evidence.
- [ ] Prepare publication-gated Issue29 partial reflection and remaining-requirement assessment before lifecycle archive; track actual post-publication external effects and autonomous next-goal work separately rather than treating them as completed product milestones.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner requires Orca-managed autonomous next goals and evidence-bound Issue feature/completion checkboxes, closing only wholly satisfied Issues; source code push and controller adoption are not authorized.
- After accepted546 local publication, Issue30 received exact limited feature and synthetic-observation updates. Latest exact readback body f778da2415c1c4cedeeda741c0e8f1f720422f5c9352c8df70e707fa5181f8ab remains OPEN with all seven original unchecked conditions. Fresh all17 records0276ab9228e8d049d3506ced55682e75bb9698f985c95bd9877cca50ec09ac70 leave all16 other Issues unchanged and none eligible to close.
- Issue29 primary comes from source-repository .agent-artifacts/issue30-extraction-observation/issue30-extraction-inputs-20261108/open-issues-after-reflection.json. This plan addresses only the confirmed PR retained-version consumer gap; cross-record native correspondence, semantic causes/counterexamples, chosen correction and recurrence/effect observations remain requirements, not owner-blocked by assumption.
- Bounded pre-plan observation dee0b8f070820d303eeaaddec92fe3e416e1356fbed4d756bd5e2ef0cb1158bd used only owned synthetic offline snapshots and actual local CLI22 calls. No original execution/reviewer record, model, GitHub read or tracked product change was involved; missing transcript/hooks remain explicit.
- Full decision audit is in source-repository .agent-artifacts/issue29-finding-correspondence/decision-audit.md, advisory contract .agent-artifacts/referent-contracts/issue29-pr-history/contract.json. Unsupported exploratory CLI syntax and partial label parsing refusals were local invocation errors, retained without product or formal-validation credit.
