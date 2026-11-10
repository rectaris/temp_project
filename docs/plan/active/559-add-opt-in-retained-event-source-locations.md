# Add opt-in retained event source locations to native preparation

status: in_progress
primary_invariant: Optional native event locations identify only retained events in the already verified current journal, preserving defaults, packet, privacy, unknowns and every source, review, validation and authority gate.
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
  - {"evidence":"Locked current_inputs verifies canonical state and source. necessity_read_state enforces one LF header and canonical event records; necessity_fold enforces contiguous sequence and event hash. Existing event identity and sequence therefore determine journal path, one-based sequence+1 and genesis without another read or identity.","kind":"existing_mechanism"}
  - {"evidence":"Actual unchanged root/generated CLI4 returned0 in owned offline diagnosis fixtures. Failure/authoritative matched source line7 and review line6, but locators omitted addresses. Existing related-input added/unobserved worked. Proof8b2d323cc8ccd1e5ace778045d9a8b142ad9eba98a5879325f49dd3a1f1f8270; original parent assertion1 is separately retained, not a product defect.","kind":"bounded_prototype"}
completion_conditions:
  - Add JSON-preparation-only --event-locations and schema4. Enrich observed failure/diagnosis/classification/review/focused/authoritative locators with verified absolute journal path, one-based record_line=sequence+1 and execution genesis. Keep existing event identity; acquire no extra source and emit no body.
  - Strictly compare selected schema1/2/3/4 priors, checking mode, locator shape/types, path/line/genesis and source relationships. Preserve old modes, eight-field packet, bounds, gates, nulls and unknown prior origin. Refuse unsafe/inconsistent inputs before stdout; infer no semantic sufficiency, read skipping or success authority.
  - Align paired code and guidance; prove actual root/generated/fresh/updated consumers, original LF-record correspondence, absent/historical events, old/new/nested comparisons, nonmutation and refusal. Pass exact-target independent review and unchanged full focused/mandatory suites. Infer no measured efficiency or whole-Issue completion.
completion_witness_map:
  - {"condition_sha256":"sha256:5312d58df41ec75a8201b95ea3f68f120272e317018f13bb4b7b978f4ed3dc42","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0556ed313786c20db1c7f93b45bc70226a859e61a6cf5b80c650c3eccbbc78db","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f055646d8648f7bd8cee5e59079adaa12e899dd9ab45d228748e35dd6d158456","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/native_review_inputs.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - tests/validation_tools/native_review_inputs.py
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/548-add-opt-in-retained-native-review-source-references.md
  - docs/plan/checked/2026/11/01-15/558-reject-failed-smoke-referent-producers.md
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
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Expose optional JSON retained-event journal addresses and strict prior comparison from verified state, preserving defaults, packet, privacy, unknowns and authority. Prove actual root/generated/fresh/updated sources, LF-line fidelity and refusal, independent exact-target clearance and every declared validation; infer no safe reuse or efficiency.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d05bccf40451659ff278cbbd3f7c8b736aa5e2a3e765a55f697024464c61db2e","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 保存イベントの原本journalと行位置を、権限不変の任意JSON出力へ追加する。

## Decisions

- Tier1, ClassB, ordinary risk/ambiguity, one indivisible acceptance and eight exact existing paths. Parent-direct metadata feature only: no restructuring, parallel writer group, new collector/cache/ledger, current-work replacement, controller/importer/registry/storage change or generic selection framework.
- Add --event-locations only to JSON preparation. Select schema4 with event_locations:true and boolean review_locations/diff_locations, composing either existing mode. Without it preserve text/schema1/schema2/schema3, refusals, dispatch/collection and the canonical eight-field packet; old modes reject schema4 prior.
- Enrich only the six existing core event locators with exact state journal path, record_line=sequence+1 and execution_genesis_digest after maintained locked verification. Keep event identity and existing target/receipt/severity/command metadata. Null slots stay null. Derive metadata without rescanning or reading bodies.
- New mode accepts explicitly selected schema1/2/3/4 prior reports with strict fields/types, absolute journal path, line/sequence/genesis, shared journal and same-line identity relationships. Preserve historical removed diff/review keys in nested comparisons even when current optional modes are off; prior origin remains not_observed.
- An equal event identity with enriched locator does not establish raw-journal identity, complete source coverage, same cause or safe extraction/review/validation reuse. Keep existing unknowns, direct plan/spec/full-diff reads, no body/raw-provider disclosure, all private/process/text/prior/output bounds and all actual authority gates.
- Use fresh owned actual root/generated/fresh/updated CLI smoke and original LF-record reads for source fidelity, absent/historical events, composed modes, older/nested priors, nonmutation and malformed relationships. Extend only uncertain consumer boundaries in the existing test file; no source-text, wording, wiring or mock-echo tests.
- After changed-path actual smoke, update paired Root references/orchestration.md and generated SPEC_ORCHESTRATION.md plus changelog. Run full Python/Copier focused and unchanged mandatory lint/smoke. Read whole Copier guardian before migrations. Genuine exact-target native clearance is mandatory; formal failure enters diagnosis_required first.
- Start fresh normal serial necessity-1 from accepted558 history with original policy287f5d0e/3d03062c, control2b212a2f and canonical registry. Preserve188 formal/206 requests/102 corrections/15 diagnoses/8 reconstructions plus unknown history and all original stops. No legacy predecessor flag, budget reset, refusal retry, chmod or repackaging.
- Main owns authoring, edits, evidence, native admission, validation, commits, lifecycle and reporting. Use exact separate managed authoring/implementation tasks; stage own complete plan/index before original authoring suites, publish/retire authoring before implementation. Native helpers are read-only in original configured account; no new GUI tab.
- Completion is exact accepted product/lifecycle local dev publication and own checkout/branch/record retirement, then real published CLI/current-work and fresh-gated Issue30 reflection. No push/PR/release/deployment/control adoption/account/provider/config/credential/permission/payment change, whole-Issue completion or unobserved effect claim.

## Tasks

- [ ] Publish checked exact authoring with complete tracked plan/index and retire its direct task. Prepare sole plan-bound checkout, fresh0700 external state parent and original policy/registry; admit genuine native route and execution gate before any product write.
- [ ] Implement explicit JSON-only event locations and strict composed schema4 prior comparison in existing paired modules/entrypoints. Preserve defaults, keys, packet, unknowns, bounds and authority; derive exact source locations from verified state without extra source acquisition.
- [ ] Exercise actual root/generated and real fresh/updated installed consumers, LF-record correspondence, absent/historical slots, old/new/nested prior modes and refusals. Add only meaningful uncertain consumer-boundary regressions in the existing test file and retain exact owned observations.
- [ ] After actual changed-path smoke update paired guidance/changelog. Obtain exact-target independent native clearance; read all actual messages and outcomes, preserve runtime unknowns, and run every original focused/mandatory command with genuine captures in this checkout own locked environment.
- [ ] Commit only reviewed/validated exact product and record normal parent acceptance. Prepare publication-gated Issue30 reflection and remaining-requirement assessment. Actual lifecycle, publication/retirement, published runtime/restoration and fresh GitHub effects remain separately tracked main follow-through.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。 Orca run run_aa28c3cb8e9f/task_07c91a240b47 follows completed task_fd5a658739f0; main retains interpretation, evidence, acceptance, lifecycle and GitHub decisions.
- Accepted558 product675eb8f5efa7f7b30c1f7259e4f32bfe2aff59cc was locally managed-published at bf70e9d48df189819d3f0b86639e6d289eab457d with exact own checkout/branch/record/registration absent. Published owned caller8, full smoke and default current-work returned0, restoring accepted558/04c618b45ad73fe9ca1160b9525b7bad0bee616a5bfaf1a6b98f308ac4b149b3 with empty remaining tasks and188 formal/206 requests/102 corrections/15 diagnoses/8 reconstructions plus unknown history.
- Fresh Issue17 goal6761921087 readback checked only its two accepted implementation boxes and preserved the original Issue body/open state. All17 original completion blocks still retain unmet conditions, so none was closed. Existing523/546/548 already provide prior, hunk and retained normalized-review references; semantic cross-input reuse, necessary surrounding context and comparative effects remain unmet.
- Unnumbered actual owned offline root/generated preparation CLI4 returned0 and matched failure/authoritative source line7 and review line6 without projecting those addresses. Combined proof8b2d323cc8ccd1e5ace778045d9a8b142ad9eba98a5879325f49dd3a1f1f8270 preserves the original parent probe exit1: it wrongly expected a null unobserved identity to become removed. Existing CLI behavior was correct; original root outputs were reconciled without replay, and only the unstarted generated layout continued. Synthetic receipts establish no native service or operational adoption.
- The final Japanese audit is local-only; its accepted choices are captured above. Maintained reader10360-10419 verifies one canonical LF header and event records, while fold10086-10109 verifies contiguous sequence/hash and builds current_work. Derive path/sequence+1/genesis from that same verified state; add no acquisition, raw-row identity, internal record-file search or authority. Ruff references returned -32601; literal paired callers were inspected without claiming complete dynamic coverage.
- Fresh exact owned0600 inputb72b163079939a62df44226ec36cfaba03257cf8785051e9e4bdf2e5a846877a has99 strings, max368 UTF-8 bytes, one AC and three conditions. Original input019c5d93c8ff46fdd440c537446833472329b763635dd495f25df2a47669d33b and initial structural refusal1 remain preserved; only implementation_tier integer1 was corrected to the admitted string representation before any plan write. Three corrected digest/structural/scope checks returned0 before the sole locked allocation559.
- Parent reviewed all22 advisory scope rows: four counterpart directions are explicit and three template update registrations are covered. Executable Python membership, dynamic callers and actual updated-consumer coverage remain unknown until runtime proof; no candidate expanded scope or required an inventory edit. Parent review record718632fddfa1aec33efcb05c2362e80f8528773dedb14ab4a7c5004d24ca90ea retains the exact report630511204325ef1ce023d7be5143f5a36fdff563ed00980123c36fb818e715d0.
- Original local publication checker invocation2 required its existing isolated startup before staging or validation began; the corrected python3 -I -S -B invocation returned not_required0 without Git/provider calls, output298017c88e6ee079c2fe979d61d70206b1a3a492186929a8189048dfb89b767d. A separate parent variable-type assertion stopped before preparation; actual maintained owner custody was then used. Neither preparation error changed product, policy, requirements or authority.
- Only this plan and docs/plan/plan.md were staged before full authoring consumer validation. Early selectiond4a855d034a08bd75f77e1383ece06d24893d3acbdff9554b817b69b5b94ddda and actual early9b802a950af0e541e1acd975f2648c0bed775975bc60f11d5b635de3b0f4137d returned0 while retaining two uncovered paths and both original full declarations as still_required.
- Unchanged full authoring lint2189.763586223s0, outputd030c7eaaff41efa9b2ec1471a4484ad7cd7a0a9cbf88d555190b94b5654ce4c, ran hooks299, validation-tools772 and verifier85 plus its complete existing checks. Unchanged actual smoke136.550188713s0/fallback, output540f649ae6308e1995453a20ec475c6f1c205f8cca3ba81618cb4f83c840ce0b, passed generated lifecycle; environment/re-init notices remain retained. Entire166/92-line outputs were read. These are preimplementation authoring results, not559 product validation, independent clearance or effectiveness.
- The whole Copier validation-witness migration guardian was read directly before these relevant checks. Original eight input full identities and stopped548 custody were retained; original425/542/521/478 and548 are not reopened or normalized. No product559 state, route, native review or product write has begun. Plan bytes remain provisional until their exact authoring commit/publication/retirement; then the sole plan-bound execution must pass its original gates.
