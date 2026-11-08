# Report retained PR input version correspondence without changing decisions or authority

status: checked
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

- [x] Publish checked exact authoring and retire the direct task; prepare the sole plan-bound checkout and original policy/registry with a new0700 state parent, then admit genuine native route and the execution gate before product writes.
- [x] Extend existing report with explicit --history, same-ID saved versions, prior-field differences and nearest revision/target matches while preserving default bytes, all existing state/writer/CI/privacy/resource/authority behavior.
- [x] Exercise actual root/generated CLI and real fresh/updated installed consumers with normal and counterexamples; add only consumer-visible deterministic history/refusal regressions in the existing test file.
- [x] After smoke update paired PR policy and changelog, obtain exact-target independent clearance, run every original focused/mandatory suite in this checkout own locked environment, commit accepted product and append truthful final validation evidence.
- [x] Prepare publication-gated Issue29 partial reflection and remaining-requirement assessment before lifecycle archive; track actual post-publication external effects and autonomous next-goal work separately rather than treating them as completed product milestones.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner requires Orca-managed autonomous next goals and evidence-bound Issue feature/completion checkboxes, closing only wholly satisfied Issues; source code push and controller adoption are not authorized.
- After accepted546 local publication, Issue30 received exact limited feature and synthetic-observation updates. Latest exact readback body f778da2415c1c4cedeeda741c0e8f1f720422f5c9352c8df70e707fa5181f8ab remains OPEN with all seven original unchecked conditions. Fresh all17 records0276ab9228e8d049d3506ced55682e75bb9698f985c95bd9877cca50ec09ac70 leave all16 other Issues unchanged and none eligible to close.
- Issue29 primary comes from source-repository .agent-artifacts/issue30-extraction-observation/issue30-extraction-inputs-20261108/open-issues-after-reflection.json. This plan addresses only the confirmed PR retained-version consumer gap; cross-record native correspondence, semantic causes/counterexamples, chosen correction and recurrence/effect observations remain requirements, not owner-blocked by assumption.
- Bounded pre-plan observation dee0b8f070820d303eeaaddec92fe3e416e1356fbed4d756bd5e2ef0cb1158bd used only owned synthetic offline snapshots and actual local CLI22 calls. No original execution/reviewer record, model, GitHub read or tracked product change was involved; missing transcript/hooks remain explicit.
- Full decision audit is in source-repository .agent-artifacts/issue29-finding-correspondence/decision-audit.md, advisory contract .agent-artifacts/referent-contracts/issue29-pr-history/contract.json. Unsupported exploratory CLI syntax and partial label parsing refusals were local invocation errors, retained without product or formal-validation credit.
- Checked authoring cdc4c8e6814ca56dbb626647bde6b858b8063994 was managed-published to local dev and its exact direct-task checkout/branch removed. Original authoring lint1 and snapshot diagnosis02443e5eb55087801599a3a3a970c7fa920b6be388c205106ba1110ee096572e remain under retired direct-task artifacts; staging only the same new plan/index completed its tracked consumer snapshot. Unchanged full authoring lint/smoke then passed0, outputs831fc1ee1585931f7dc77239ec33cf112c046829c59197fe179cbb8dd8c0e612 and2a3ec934f8d30369e2aa4a10945abc51a010074154441f92b43256bc6d6ef4d3; no product diagnosis receipt or product-validation credit was inferred.
- Original new0700 private genesisde55899cff777bfdffb3f8f911e55d2ced76c4033b5a47492ebf3c2494f3b5ff retains adopted necessity-1, controller2b212a2ff731b0bae3eea870af819e6683b7043c, canonical reviewer registry and cumulative171 formal/187 requests/99 corrections/13 diagnoses/8 reconstructions plus unknown history. Genuine native route, parent route admission and execution gate exited0 before product writes. An earlier raw-hex digest argument was refused before runtime/source/claim/evidence creation; its exact failure is retained, and correcting only the required sha256: spelling changed no executable, account, permissions, state or old refusal.
- Actual root/generated CLI smoke34 calls passed all expected statuses, observation982d99319f6aadb54a34443b907c75bbec6865f22965f90fddace626798bf19a. It verified field-specific changes, nearest same-ID revision/target metadata, separate kinds, historical decisions, schema1/schema2 and CI coexistence, unsupported writer-flag refusal, no raw synthetic body, and unchanged state bytes/mode/inode/mtime. Default stdout matched the independently retained accepted-HEAD implementation in an owned isolated comparison. Both runtime modules were9fcd6e727585a8e708dfa520af8ba4d540ff789c13abcf97d3b0f97421b3795f; no causal recurrence, provider execution or benefit was inferred. Manifest checker0 retains missing external transcript/hooks.
- Existing consumer regressions passed3; selected full early diagnostics passed0 with actual Copier fresh/update consumers, paired-template alignment, syntax/lint and diff checks, output37440f17c6e7a57fb55c92d038217d42dfa7d81ebb8a329145224deed5179899. These remain early diagnostics only, never formal-validation credit.
- Optional retired authoring input0664 was refused before native route/claim/process; its original permissions and bytes remain untouched and that optional read stays stopped. The supported canonical preparation retained all six paths, eleven specifications and eight packet fields with original authoring correspondence explicitly not_observed; no unsafe declaration was copied or repackaged.
- Genuine first independent review returned REVIEW-VERDICT: none on exact target266263f22567be3d95cd55b90ced3f33edd29e0abca8376ab07cccf7f23ad9a2, session6cc891f6f3c90dac6b40da4c7ad83984f8241c4cefc5bd30c5f98df33bcb43ea. Parent admitted event plan547-native-review1-evidence through the original canonical registry; no review performed tests or product writes.
- Original focused executions passed763 tests and the unchanged complete Copier suite, outputs5d6323b17aefb1cb04639c7a7859a55031cb63084ec4106162aac6dd00de96d7 andf0eba2373b0b67844ee8f7a11ec90d49dd9ffc2dff0413188f87844cda91634e. Main incorrectly placed their capture inside the checkout; original admission failed1 before event construction because actual prospective evidence must be outside the repository. The original report remains unadmitted and unmodified, not copied, moved or relabelled; unchanged commands must execute afresh directly into the original external private parent before formal credit.
- Fresh focused evidence was generated directly under the original external private parent, not imported from the refused report: both original commands passed0, outputs66ea5f61fd1c6e952485f4a4697057a12ba8cc3ce8cb02d4e2d42783b7adb24a and6e694fba599d8f4e074e1c48bd32df3f99ef9ba27b465d492246218ad426ff64, capture66b32d2460ad25bc6d66cf65a398fa11042825fb16acb09639257de75edefd02. Parent admitted plan547-focused-validation-external-1 with unchanged target and original commands.
- Full original authoritative lint and smoke passed0 in this checkout own locked environment, outputsb6561293d9539f1f5f0027e563edae8e83d7c6b178d48557d4c620e59c659ffc andccdf8dd7a54eacda664540916ca9d2e7c10fa05b0dc46c4c9d9d6e00c95599cb. Lint actually ran763 validation-tool tests and85 additional tests; capture1ea6c31ae5028c3d1e5702ba268c98e449608ed483ad9f02bae02033201dd34f was generated outside every checkout and admitted as plan547-authoritative-validation-1.
- Product commit2e9650ed765c721e1def7e71e99af3492a941658 contains only the six reviewed paths. The original controller admitted implementation_accepted on exact target266263f22567be3d95cd55b90ced3f33edd29e0abca8376ab07cccf7f23ad9a2, closing/event chainca4318c6d71926a3c50ccf0f969e0b864da4e21eedc4e7894f898523f628d2e3; formal1/request1 and no authority hold. No second review, product correction, scope reduction or authority change occurred.
- Exact Issue29 response8bc5b9708d7f40983bd47d793cd63a5350a668843a5a7ab8ac2bc11d3123f802 remains OPEN. Prepared local candidate8845ac17ee9c7f0d74ac67e71c7aaf41016de87e2d50f498daf15e6db08ccb6f adds only two limited checked children, preserves all17 original unchecked conditions and recovers the complete original by removing only additions. Proof and five remaining-requirement groups are in .agent-artifacts/issue547-reflection-preparation; no Issue write or close occurred. Actual managed publication/retirement, fresh exact authorization/base/readback and post-effect all-Issue reassessment remain parent follow-through, not completed external effects.
- Local feedback draft .agent-artifacts/template-feedback/prospective-validation-evidence-location-preflight.json was checkedbf2ef8844fccc5a4497c8123629d2922b60dec9b792e86c65f0c050e57112624 after reviewing exact bounded evidence. It records the operating omission and earlier application of existing external-evidence requirements; template revision and attribution stay unknown. No tracked feedback record, duplicate rule, repair or new gate was created.
