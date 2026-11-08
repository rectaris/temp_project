# Add opt-in retained native review source references without changing authority

status: in_progress
predecessor_plans:
  - docs/plan/checked/2026/11/01-15/550-restore-native-review-test-cache-state.md
primary_invariant: Optional retained-review source references are a bounded advisory projection of the existing verified manifest and normalized final assistant record, preserving defaults, packet, private readers, unknowns and all authority.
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
  - {"evidence":"Existing current_inputs verifies the maintained review manifest; necessity_resolve_manifest, bound-resource reading, final-assistant verdict selection, canonical_digest and reference comparison already provide safe source resolution, byte/value identity and comparison without a new collector or ledger.","kind":"existing_mechanism"}
  - {"evidence":"Actual unchanged root/generated text+JSON CLI4 in owned offline fixtures showed event/target/receipt/severities but no dedicated final-record/content reference, while existing normalized evidence retained that record. Observation32e7cc4dac2a40d3b36efb2ae0a31de74945e72a19f1bdcf698a6dcacb790de3; snapshots unchanged, no canonical/model/provider calls.","kind":"bounded_prototype"}
  - {"evidence":"Direct source fidelity derived the same last-record line2 and proposed UTF-8-line SHA excluding terminator d93b1d1e39d76ca509ecf49c87deff61565b7a01a1e0777104abbcaa80616af5 and canonical content-value SHA1f0f55786ac971d3330de6cdd632ac4130587b15d25f4ccd3f5cc3cc081a9bf6 from exact owned retained bytes. These values are metadata, not provider provenance or semantic recurrence.","kind":"bounded_prototype"}
completion_conditions:
  - Add JSON-preparation-only --review-locations and stable retained:review:transcript/message/content keys from existing verified retained review sources. Use bound transcript digest, selected final-assistant line UTF-8 SHA excluding terminator, existing canonical content-value digest and one-based record_line; keep source/session/target context and emit no body.
  - Emit advisory schema3 with review_locations/diff_locations, composed diff extraction and strict schema1/2/3 prior comparison. Preserve default text/schema1/schema2, packet, private readers, bounds and authority. Null absent reviews; refuse unsafe, corrupt or inconsistent sources/relations before stdout. Treat origin, cause, recurrence and safe reuse as unknown.
  - Keep root/template tooling and native preparation policy aligned. Exercise actual root/generated/fresh/updated consumers, normal/counterexamples and full Copier preservation; pass exact-target independent review and all original focused/mandatory validation with old stops/unknowns retained and no whole-Issue or measured-effect claim.
completion_witness_map:
  - {"condition_sha256":"sha256:bf68deab6944a60e537b29ea961b3b160d9e63b575c152600de6ca88d2236d5a","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f2f3adaa60f8118e670681c7c7e1fea944efe370838011e5ac03a79bf858e170","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e56797e2f298b86e9c33078018cee26826b43d94d4209477395a58589d25892e","witness":"tests/copier-update.sh --require-copier"}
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
  - Add opt-in JSON retained-review transcript/message/content references and strict prior comparison from existing verified sources; preserve defaults, packet, privacy, bounds and authority. Verify root/generated/fresh/updated consumers, exact-target independent review and all declared validation; infer no cause, reuse, origin or effect.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:97426807061536246eeecd6197dbd59432709a861743772442629b94a3d8ecd5","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 保存レビューの正規化transcript、最終assistantレコードとcontent値の参照を、権限不変で任意のJSON準備へ追加する。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance and eight exact existing product paths. This is implementation-start authorization for one bounded optional projection, not a numbered investigation, effect study, collector, cause taxonomy, ledger or controller replacement.
- Add --review-locations only to existing JSON preparation. Absence preserves text/schema1/schema2 bytes and refusals, dispatch/collection and the canonical eight-field ReviewPacket. The new explicit mode emits schema_version3, review_locations:true and the existing diff_locations choice; allow composing --diff-locations. Default modes do not silently accept schema3 prior input.
- Reuse existing current_inputs, maintained manifest resolution, resource identity/digest checks and bound transcript readers; use the same last record_type message/role assistant selection as verdict handling. Reuse current-work source restoration rather than invent another locator. Do not edit the authoritative controller, importer, registry, storage/writer schemas or native profile.
- retained:review:transcript identifies the already bound normalized transcript; its locator keeps retained event, manifest digest/reference, session, source-relative transcript path, target and currentness. retained:review:message hashes selected JSONL-line UTF-8 text excluding terminator and binds transcript digest plus one-based record_line. retained:review:content uses existing canonical_digest of parsed content JSON value and binds selected record/transcript/line and the content member; never reconstruct redacted/truncated provider text or emit body/raw identifiers.
- When no retained review exists, include all three stable new keys with null identity/locator, never a fabricated empty success. Present unsafe/corrupt/mismatched evidence refuses before stdout, not a null fallback. Strict schema3 prior checks enforce exact fields/types, safe manifest/transcript paths, source/target/session context, positive record_line and transcript/message/content parent relations; selected schema1/2 history invents no prior source observations and its origin stays not_observed.
- Equal raw line or canonical content-value identities mean only the declared retained representation; keep differing container/session/target locators separate. Infer no provider identity/authenticity, complete unredacted text, causal recurrence, common cause, safe decision/review/validation reuse or measured cost improvement. Preserve every existing source, output, prior-input and local-process bound.
- Use owned offline fixture CLI smoke for all existing formats, explicit new mode and diff composition, absent/normal/same/content/metadata/target transitions, truncation representation, nonmutation and refusal. Extend only meaningful consumer-boundary regressions and existing actual fresh/update consumers in the existing test file. Run all original focused and authoritative suites unchanged in the task checkout own locked environment; update paired policy/changelog after smoke.
- Author and locally managed-publish this plan from the bound direct task after staging only its own new plan/index for a complete tracked consumer input and running unchanged full authoring validation. Retire authoring before sole plan-bound implementation. Preserve original necessity-1/controller2b212a2ff731b0bae3eea870af819e6683b7043c and canonical reviewer registry, new0700 external state parent, genuine native route and execution gate before product writes; create authoritative captures directly under that external private parent from their first execution, never repackage refused originals.
- Local completion grants no code push, release, controller adoption, account/permission/payment change or old-source retry. Prepare exact publication-gated Issue29 partial reflection and remaining-requirement assessment before lifecycle archive; actual managed publication/retirement and fresh authorized Issue effects/readback plus all-Issue reassessment remain separate parent follow-through.

## Tasks

- [ ] Publish checked exact authoring and retire its direct task; prepare the sole plan-bound checkout and original policy/registry with a new0700 external private parent, then admit genuine native route and execution gate before product writes.
- [ ] Implement explicit JSON-only retained-review transcript/message/content references and strict composed schema3 prior comparison in existing paired tools, preserving all defaults, packet, privacy, source checks, nulls, bounds, unknowns and authority.
- [ ] Exercise actual root/generated CLI and real fresh/updated installed consumers with normal and counterexamples; add only uncertain consumer-visible source/representation/relation/refusal regressions in the existing test file.
- [ ] After smoke update paired native input policy and changelog, obtain exact-target independent clearance, run every original focused/mandatory suite in this checkout own locked environment, commit accepted product and append truthful evidence.
- [ ] Prepare publication-gated Issue29 limited reflection and remaining-requirement assessment before lifecycle archive; track actual post-publication external effects and autonomous next-goal work separately rather than marking them completed product milestones.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- Accepted547 product2e9650ed765c721e1def7e71e99af3492a941658 was managed-published locally at cede6f268f49cbc77cb1d001e793ced938ef69c0; exact task checkout/branch removed and post-retirement completion gate0. Verified current-work0 retains accepted547 closureca4318c6d71926a3c50ccf0f969e0b864da4e21eedc4e7894f898523f628d2e3, observed172 formal/188 requests/99 corrections/13 diagnoses/8 reconstructions plus unknown history and all original425/542/521/478 stops. No previous run is reopened.
- Issue29 limited two-child reflection readback4fa56584544f579e822fdf7603e8064daf2bde71c6e91996c1aa939ecc3bc021 exactly matches body8845ac17ee9c7f0d74ac67e71c7aaf41016de87e2d50f498daf15e6db08ccb6f with17 original unchecked conditions preserved. Fresh all17 snapshotfb5f11cc0cc15a8cb3753b1b3017bd2c826f2a80362bd634760175f89d4f4029 leaves other16 exact primary records unchanged and none eligible to close; source artifacts are .agent-artifacts/issue547-reflection-after-publication.
- Unnumbered owned offline observation32e7cc4dac2a40d3b36efb2ae0a31de74945e72a19f1bdcf698a6dcacb790de3 used actual unchanged root/generated preparation CLI4, no existing test suites, canonical original records, model/provider or tracked product changes. Current JSON lacks dedicated transcript/final-record/content rows although state retains the verified source; existing current-work already restores original paths. Manifest checker0 keeps missing main external transcript/hooks explicit and synthetic receipts never prove genuine runtime.
- Full Japanese decision audit is source-repository .agent-artifacts/issue29-native-originals/decision-audit.md, draft8b6c63df4c8accacc6885b7c5ff5313fb4af81f5ab2a2501019eb929eb03330b; related advisory contract .agent-artifacts/referent-contracts/issue29-native-review-source/contract.json sealedf5e3391530614f428b6b10ed048a09575e00595f19e90bbcd54096d9a103518d and intentionally closed without independent semantic acceptance. Four narrow unknowns remain explicit; one-pass Japanese advisories are not validation. Initial local draft registration1 required exact concrete text; only target prose was corrected, then record/check/semantic-diff0. Unsupported local Orca guide spelling1 was corrected by actual skill/help discovery without provider fallback.
- This plan covers only optional retained native evidence references and their existing comparator. Cross-record semantic finding identity, reproduction/invariant/design premises, common/separate causes, confirmed correction-choice counterexamples and recurrence/effects remain Issue29/17 requirements, not assumed owner blockers.
- Fresh authoring input was created owned0600 in this exact bound direct task, without reading or repackaging refused547 originals. Initial structural check1 reported completion condition2 exceeding400 bytes before any plan write; only its wording was shortened with source requirements/safety unchanged. Corrected exact inputdde99feb0d3de84f1458ec755f66b8b28f9da2691afe6e7824ff96cb436fb51a passed0 with scope diagnostics outputdd281324d8ec65fa83c90f8d5ecaeb2364496139276bb2817d0d44509a87cca9, then the canonical locked writer allocated548.
- Parent reviewed all22 scope-candidate rows: four root/template counterpart directions are already scoped; three template update inventory memberships are covered, while effective Python registration, actual updated consumers and dynamic caller completeness stay unknown. No candidate expanded scope or required an inventory edit; original full focused and authoritative validation remain mandatory.
- Only this task's new548 plan and active index were staged before tracked consumer validation. Unchanged authoring print-only early, actual early, full lint and smoke all passed0, outputsed4c0ebf4042fbfe76bcb8071378b7ce29e568a9008e0e4ee8d667335a616672, bcabc49d5905dad7cd47fa0ece243c9ac807b2766f8fcb57ecf3853d6c7a80af, 50293d48b269754fac33d5cc54997add33330bd47e16aeaad19a1f3020ac5479 and827d1207de429bbd9a6ac0506c053432a9b35c8890d35977fc3cd6cb0e7f7ff9. Authoring capture4c41049ae1f6542c3ad20d7635b8769581db42e4ae918978e03e52cec1df367d proves this preimplementation context only, not548 product validation or review.
- Authoring run manifest20d501d9c587b2be074054ee77cd17eee1b309544e59c05ea847bfa06387562d checked0 with main external transcript/hooks explicitly missing. Isolated local prepublication returned not_required0 without provider/Git target calls. No product548 execution state, model/provider request or product file edit has started; plan publication/retirement and new plan-bound route/gates remain prerequisites.
- Published lifecycle annotation only: the original548 checkout remains stopped in diagnosis_required after full focused validation observed769 tests,2 errors and exit1 (failure event88917d9b198111bfcbd1c38b364949d3e33704249a64dfe2c3d0f4557c056af4). Independent diagnosis remains inconclusive; the next response lacked a verdict and a later explicit original was refused at its unchanged mode0664. No product548 acceptance, diagnosis confirmation, repair classification, authoritative validation, publication or source retry is claimed.
- After the disclosed four-file metadata-only proposal, the owner replied verbatim 自律的に作業を進めよ. The parent selected its smallest local-dev status/index/stop-reason route, not an explicit UI option selection (owner contexte35da56a1b103b3c0404d52d1b5a3df99c8f8d916bd6bde80307fb9a6ee53d67; delegated-choice recordbafb23bd0274454b8edb55fdc47847865152d5e6fb82733241080df9d48bcad2). This deferred published copy preserves all requirements, acceptance and unchecked tasks; the original held checkout, its plan/index/candidate/modes, external state/journal/pointer/custody and canonical reviewer registry remain unchanged. This annotation grants no new execution, repair, adoption, push or release; only the separate already authorized diagnosis-delivery first implementation may proceed after its own policy acceptance and normal gates.

- Subsequent normal diagnosis, not the preceding policy-only annotation: after accepted carrier549 productfbc0bbeca8bbd70552c2dab79efabb9c936a9fbc and managed publication635e1481f01e81facb46ba64921dfe8c31d371dd, the same existing source task obtained normal live custody and matching input-hold revalidation without retrying the refused0664 original. The actual native diagnosis and full collection returned0; genuine independently admitted receipt67e23f8e9681ed013bc1640a0ff93ccb88c77fe8f50b03a4a8ded40c1e5b0dd0 reports one Medium shared-test-process cache-state isolation defect. The parent combined that source trace with original root/generated controlled before/after probes and recorded confirmed diagnosis35 f2b995f5186b287e25e89a315d9094e5ea2981aa63c638e2b5fe20c3034ee355, then independent-repair classification36 e38829c23e8a22dedc80a57c712dbfd9ea4ee6dd92faf77e865d76e738758fd3. Source548 remains stopped in repair_required; formal5/requests7/diagnoses2 and prior/unknown consumption remain retained. The reviewer did not execute the suite or independently observe runtime ordering/traceback, and named/provider-resolved execution remains unobserved.
- This normal published-source prerequisite adds only the exact separate Plan550 path and truthful deferred reason, preserving every original requirement, scope, acceptance, witness, validation, safety condition and external authority. The original held source checkout plan/index/candidate and its0664 original remain unchanged; its stopped ledger is retained at classification36, not reopened. Plan550 must independently accept, commit, uniquely archive and managed-publish its exact test-owner/changelog repair before the existing checked-repair binding, published source activation and a fresh source run may be considered. No source548 correction, validation rerun, product acceptance, controller adoption, push or release is authorized by this annotation.
- Checked-repair prerequisite now actually satisfied: separate550 producte028892c0c24d1b18a182299f4f4c24c36433dd6 passed genuine fresh source review925551430ea17b031d0d5f3aa18501282cb073be1c4e45ad5fc9ff70fd9617e2 with no findings, real owned root/generated normal/exception inherited-state smoke8, full Python766/Copier focused validation and unchanged lint/smoke, all0 against exact target1ae827ab0281784da4379277c7b40d4d9afbf1ce226f13b15927d56b74503b71.
- Normal550 implementation acceptance8/e7b26c9c227433035d66491fc1848ba714fb1a867ab5d32cbfd78234517f62f9 and checked archive14c206f2fe6c46e223cd55a41ab02bb8ea5cd088 are managed-published to local refs/heads/dev; exact550 task checkout and temporary branch are independently absent, and publication proofcccfdb28cc476a2cdbb4e0a9cebb5a47b4447fc1bdba6b0378065462fdb5bfb5 retains the normal outputs.
- This Tier0 source-activation authoring changes only status, removal of the satisfied deferred reason, binding the same550 prerequisite to its exact checked archive, truthful appended notes and the matching active-index status; every original548 requirement, condition, acceptance, witness, eight-path scope, validation sequence, safety and external authority remains unchanged.
- Activation bytes remain provisional until their own normal commit/publication/retirement; no548 product write, source adoption, new execution or acceptance is inferred here, and original stopped5343fef2 state/journal remain repair_required36 without reopening or budget reset.
- Owned offline three-way feasibility retained exact old candidatec80df330a51533d854fcb7e52bec8dc6bd111a1231bd5a1b15444e3d392c8dc6; check exit0 explicitly reported five conflict paths, not clean integration, while original548 checkout was untouched and no candidate code or provider was executed.
- After publication, normal preparation must preserve the complete existing scoped candidate, fast-forward only to the accepted published source, and obtain a fresh shipped-controller checked_repair_resume binding original5343fef2, accepted repair397c105d and exact producte028892c plus this checked archive; preserve cumulative known consumption, explicit unknowns and the original canonical reviewer registry.
- Only after the fresh normal route and execution gate may the saved eight-path implementation be applied and integrated with accepted549 parent observations and550 test cleanup; require new exact-target runtime/counterexample proof, independent review and every original declared validation, never retry or permission-normalize the refused0664 diagnostic input, and make no whole-Issue or comparative-effect claim.
