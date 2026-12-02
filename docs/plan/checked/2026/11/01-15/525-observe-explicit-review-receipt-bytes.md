# Observe declared review receipt byte correspondence

status: checked
primary_invariant: Only explicitly selected bounded source bytes and a selected schema8 retained review receipt_digest contribute advisory exact-byte correspondence; missing and different metadata remain distinct, with no receipt parsing or authority, implicit acquisition, body disclosure or default behavior change.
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
  - {"evidence":"Existing shared snapshot projection, manifest matching_bytes, bounded anchored OMP acquisition, SHA-256 helpers, report renderer and current actual Copier fixture own the needed path. Root wrapper already delegates; reuse only these owners, no module, registry or validator.","kind":"existing_mechanism"}
  - {"evidence":"Actual existing CLI25e2ed... reads accepted524 snapshot0 but omits its receipt declaration. Explicit original bytes equal that declaredb2e84175 digest; existing generic --evidence refuses1/empty stdout1794bfd... because it binds only run_manifest evidence. Both originals unchanged; observationdbcd381... retained.","kind":"bounded_prototype"}
  - {"evidence":"Existing ResourceSummaryTest covers schema8 metadata, no private paths/bodies, malformed and missing data, limits and real root/generated/versioned copy/update consumers. The current inventory already carries the changed CLI/logging files; neither current governing catalog pins logging policy.","kind":"existing_mechanism"}
completion_conditions:
  - An optional explicit review-receipt role hashes only selected bounded file bytes and relates their exact SHA-256/input identifiers to retained schema8 review receipt_digest declarations, showing matching_bytes, no_matching_bytes or not_observed with source references in JSON and text.
  - Missing declarations never become matches; malformed additional metadata refuses only opt-in. Read no inferred source, receipt schema or private body/path, infer no receipt/review/permission validity, and enforce anchored source acquisition, shared input, byte and output bounds without writes or network.
  - Without the role, prior JSON/text/refusals and generic --evidence semantics remain unchanged. Actual root, shared generated CLI, fresh copies and real updated installed consumers execute the optional path while retaining existing observations and project-owned skill behavior.
completion_witness_map:
  - {"condition_sha256":"sha256:41ac50bbbae390db22f7db55fd8e6269c849ac9ac87564369c0ce6eed01468a9","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:ec09fa19fa796cb10eeeb3bc8b01a6146264ca8e62c11377104741002f868e2f","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:3b5e3edb1ce67da7b856dd4f8255ffd586138c0e8daca70803875ade4357a4f2","witness":"python3 tests/test-hooks.py"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - tests/hooks/resource_summary.py
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/summarize-agent-run.py
  - template/.project-agent-workflow/scripts/omp_session_observations.py
  - tests/test-hooks.py
  - tests/hooks/support.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
  - docs/plan/checked/2026/11/01-15/524-observe-explicit-reconstruction-source-links.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-hooks.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The existing summary optionally binds explicitly selected raw review-receipt bytes to retained schema8 receipt_digest declarations with exact SHA-256 matching, distinguishes missing/nonmatching metadata without parsing receipts or inferring authority, and preserves default output, source bounds and real root/generated/copy/update behavior.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:75d0b89197ad9025e63c585524dee6687971952ed2e6ef8b70deea3dce5198a8","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 明示原本のバイトと保持中レビュー参照を対応付ける

## Decisions

- One indivisible Tier1 ordinary/low parent-direct byte-correspondence invariant and exactly one acceptance. This is a standalone selected-record advisory summary, never another ledger, receipt validator, operational controller adoption or proof of reviewer/session/target/permission validity.
- Concrete referents were sealed before naming: operator-selected file bytes=input, producer-declared review receipt_digest=value, SHA-256 equality=condition, source references=advisory output. A closed local advisory design contract and audit0e086c... retain separate unknown authenticity/history/effect properties; neither is independent acceptance.
- Add repeatable optional --review-receipt PATH as an explicit raw-byte role only with at least one explicitly selected schema8 snapshot. Do not parse or normalize receipt bytes; no schema support, signature, registry, model call, mandatory collection or implicit reference/contract path acquisition. Generic --evidence keeps its current run-manifest-only contract.
- Decode/project the additional retained review receipt_digest only in opt-in mode. Missing declaration is not_observed, present valid digest with no equal selected hash is no_matching_bytes, equal raw bytes is matching_bytes with selected input numbers. Malformed additional digest refuses before stdout only in that mode; two missing values never match.
- Use the existing anchored component-wise no-follow acquisition and stable source-identity checks for explicit raw files, streaming SHA-256 with the existing8-MiB file bound. Count every receipt path in shared32 inputs before acquisition and retain256-KiB total output. Emit source digest/byte count/input number and retained review pointer/digest only, no body, raw event ID or private declared path. Separate selected-file stability is not an atomic multi-file or complete-history guarantee.
- Keep every unspecified default output byte and refusal unchanged, including old/irrelevant receipt metadata. Reuse existing shared snapshot/report owners and root wrapper, not a new module, loader, state, taxonomy or controller. Mirror only logging contract additions; current inventories already deliver these owners and current governing catalogs do not pin logging policy.
- Use existing ResourceSummaryTest for meaningful exact/changed/missing/malformed values, opaque private non-JSON bytes, source safety/shared limits/nonmutation/default compatibility and real fresh/update consumer behavior. The allowed focused witness is the complete python3 tests/test-hooks.py, not a class suffix; preserve both original authoritative commands unchanged.
- Main owns serial exact-task implementation, direct normative reads, real root/shared CLI smoke, genuine native route before declared validation, truthful preflight and fresh exact-target independent clearance, own-locked focused/lint/smoke, exact product acceptance/commits and normal archive/local publication/retirement. No writable helper or advisory-output acceptance authority.
- Use the existing Orca Run/next-goal task for management. This mapped existing projection/evidence/report slice is coupled and remains serial; do not open or outsource a cleanup slice or reuse a finished role tab. Close any genuinely completed newly opened role tabs. After actual task publication/retirement, reflect only proven Issue31/17 child scope and reassess the fresh remaining requirements.
- Preserve adopted7501/B2, the unchanged current execution policy, canonical reviewer registry, accepted524 and stopped source522/old candidates/findings/unknowns, cumulative85 corrections/10 diagnoses/140 formal reviews/6 reconstructions/152 requests and8 retained obligations. Source478 stays retained_non_runnable with actual cyber_policy refusal and unknown provider/request/time/stage/target; never resend, rephrase, split, reroute or substitute its operation/payload.
- No new account/provider/backend, billing, configuration, external-effect authority, code push/PR/merge/release or whole-Issue efficiency/completeness claim. Matching byte metadata never waives an adopted current-work decision, normative read, review, validation, stop or permission.

## Tasks

- [x] Publish this validated checked-authoring plan from its exact direct-task checkout, then prepare/admit a separate exact implementation task before product writes.
- [x] Implement only the optional selected raw-receipt byte correspondence through the existing shared CLI/projection/report and mirrored documentation, preserving old semantics and all privacy/source/authority bounds; prove actual CLI and meaningful edge behavior.
- [x] Establish genuine native route before declared validation, obtain exact-target independent clearance and pass full hooks plus original own-locked lint/smoke; accept only the exact matching product commit.
- [x] Prepare append-only closing proof and metadata for normal completion/archive; keep actual manager publication/retirement, exact authorized Issue readback and next-goal selection as required post-archive operations, claiming each only from its actual receipt.

## Validation Notes

- Fresh17-open inventoryef6c1d... after accepted/retired524 and exact Issue31/17 readbacks930118.../7be062... retains broader connection/effect requirements. This plan implements one confirmed explicit-byte connection, not investigation, measurement, candidate preservation or a requirement deletion.
- Existing actual state524 CLI0(25e2ed...) displays review sequence8 and manifest metadata but not receipt digest/input correspondence. Its declaredb2e84175 value equals the explicitly selected native original raw SHA-256. Existing generic --evidence1/empty stdout1794bfd... is correct for its current run-manifest-only role; do not weaken or relabel that validator. Both selected originals unchanged; bounded observationdbcd381... remains outside numbered plans.
- Direct-task authoring checkout prepareda62ff7... from exact locally published3e8953448826c271bb9d49a2f84eec86878b85ce; its own environment synced once by the manager. No product implementation, new execution genesis or assumed plan identifier preceded published checked admission.
- Advisory referents were registered21baaa..., unknown properties recorded/reviewed, projection sealed0ea0c23f... before input-role naming, target audit0e086c... recorded/checked and advisory-closed606580.... This is not independent review. Parent argparse literal-label and missing exact concrete-text representation refusals250d12.../92bda4... are retained; the contract was not reinitialized and no authority changed.
- LSP references remain unavailable from prior observed -32601; no repeated unsupported request. Bounded literal caller mapping shows the shared owner main/projection/report path; unrelated same-named build_report functions and dynamic callers prove no complete coverage. Existing alignment and actual installed consumer checks remain required.
- Source524 producta46cf408b470461950606130f9e6854785c8c603 and closing3e8953448826c271bb9d49a2f84eec86878b85ce were actually accepted/published locally with checkout/temporary branch absent and canonical retired-source restoration0(6f2cdf...). Keep its known correction and every old stop/unknown, not an inferred reset. No code was pushed.
- The exact task's original own-locked authoring lint passed exit0 (capturea0c0707a94a4547384d7c22e122011b16a7509e198552b9a79a089a9e88ce03a), including the unchanged259-hook consumer suite; original own-locked authoring smoke passed exit0 (capture8fd841d4c6aaa608e4d82f9ea0eb8852660a3473b0f6bed633453c7299c84b11). Expected negative-test stderr, fixture environment/re-init warnings and backend=fallback are retained, not suppressed or promoted to warning-free/native product proof. Product implementation, its focused witness, independent review and authoritative validation remain future gates.
- The actual scope-candidate check038054... is advisory only: the root wrapper already delegates to the shared CLI, the declared logging pair uses existing alignment checks, and current source inventories alone prove no executed delivery. Real fresh/update consumers must still execute the new optional role after implementation. A parent-only missing local B2 alias prevented a help subprocess from starting; the preserved NameError changes no controller, plan, registry or authority.
- Exact authoring commitb106dd530edf06498f260e208032ee1a0588c9e4 was actually published to local refs/heads/dev by1075b75... with authoring checkout/temporary branch removed. Separate implementation prepare9fd54fc... synced its own environment once; schema8 admission143f8fd... bound genesisb6e9496976ef7e4baacd1b04f0e08ece2cd53477877673cd83e99ef751149636, canonical reviewer registry and accepted524 prior4eb5a648.../ed633c7d... with all cumulative consumption/unknowns retained and transition:null. No stopped ledger was reopened.
- Genuine native route525-01 actually completed20.18s parent time, then collectiond00b614... and canonical admission4ede270... passed. Its source excerpt shows one successful read of this published plan, zero inherited turns and exact ROUTE-READY; this proves no product review, diagnosis, provider-resolved model, named-profile execution or efficiency gain. No product validation or independent product clearance is claimed yet.
- Actual root/shared JSON/text new-role smokes3d1daa.../8f621d.../e662cf.../da5f20... matched explicitly selected rawb2e84175... at input1 while receipt verification/execution authority stayed not_observed and no original path was output. All four default outputs were byte-identical to untouched same-input baselinesa47a68.../9e5dd3.../a29d23.../25f82e.... Existing generic --evidence refusal remained expected exit1/empty stdout(e6150b...), and both selected originals retained their bytes.
- Three meaningful consumer regressions and the actual pinned-old Copier fresh/update fixture exercised opaque binary/empty files, byte changes/copies, missing/null/malformed declarations, absent reviews, legacy-role separation, shared32/exact8-MiB/+1 bounds and unsafe leaf/parent/FIFO/nonregular sources. Initial complete own focused262/0(13c682...) and preflight7251a0... at targetd02ec8... remain historical, not clearance for a later target.
- Before any product review, actual synthetic partial OMP input87d84d... correctly returned1 with6731 stdout bytes. This exposed a newly drafted global documentation overstatement, not a failed declared validation. Same-invariant audit8d7ed3..., assessment6d0369... and correction-startd19d19.../event7d0367... bounded one correction to the two already declared logging sentences: malformed manifest/state refusal must not change the existing OMP/journal partial-report contract.
- After that correction, the same actual partial output/exit stayed byte-identical(0be2f3...); change proof58cd06... and canonical completionf78a79... retained the original target/history and exactly one started/completed correction. No product code, accepted requirement, safety/permission boundary, original validation or source478/522 hold changed, and no stopped run or count budget was reset.
- Corrected target2938bd754e4bb5ab4a4c994be27312b30e91e8ee3d00dbbcc5a881a5219c5202 passed complete own focused262/0(d23b4c...) and existing normalized template alignment0(0f3deb...). Latest actual root0(0d7eb2...) retained the earlier positive feature output byte-for-byte. Fresh exact-target preflight/review and both original authoritative commands remain required; no product acceptance/publication or whole-Issue completion is claimed.
- First genuine native product review525-01 completed237.15s parent/232.576903s child with39 read-only source commands covering all5 complete scoped diffs and all9 complete ordered specifications. Final REVIEW-VERDICT: Low identified duplicate receipt_digest keys collapsed by ordinary JSON decoding; collectionf19aef... and canonical admission3f62bb... retained eventa53bc6... and receipt80c9868e8fb32b6d592c6912a1f7cd7a95b88af405e5573c36fe84b38b620e2f. The requested profile was gpt-5.6-sol/high/read-only; named-profile execution/provider-resolved model remain not_observed. No repo code/test/network/helper/write command was observed.
- Before that actual request, formatter57f8f5... correctly refused an unretained raw CLI baseline; the same formal reservation5886b5... then prepared9768bf... with already journal-bound historical/current full-validation originals13c682.../d23b4c.... No source binding was fabricated, no new reservation/destination/model fallback was used, and preparation was never a product verdict.
- Actual synthetic duplicate-declaration813ea5... reproduced the Low as exit0/matching_bytes despite conflicting metadata, with canonical originals unchanged. Accepted bounded decision auditde39bd..., necessity19017e... and startb4e725.../event604348... used the existing unique-object hook only for opted-in schema8 snapshot metadata from the same already-read text, releasing the first tree before re-decoding. Raw receipt bytes, default/legacy/manifest roles, accepted requirements/authority and original validation stay unchanged. After-refusals plus unchanged positives/defaults proved change76f250...; completion6e93eb... retained the old Low/history, and full263/0(75c81d...) remains historical at577b98....
- A separate actual mixed-record probe9156f9.../4324eb... exposed that scalar schema8 alone is not existing kind precedence: a run manifest with an unrelated root tag still belongs to resource_observations. Same-invariant audit/assessmentd594f6... and starta0fe70.../eventf10f2d... bounded the third correction to reusing classify()==execution_state and strengthening that same mixed consumer fixture. Actual root/shared JSON/text mixed inputs then passed59aa87.../aa6f0d.../897cf1.../d1b5b7..., default stayed byte-identical0fb3d4..., duplicate snapshots still refused895916..., and proof8d689d.../completionfc0fbc... retained all prior passes/gaps and three actual started/completed corrections without resetting a run or count.
- Final candidate target9bda3b744b37d476d77922d8f792aeae83ddfad96ddd18f6c4f8de4d7d8f7101 passed complete own focused263/0(9b0a7a...), including leaf/ancestor duplicates, legacy/manifests with that extra tag, opaque bytes, shared/source bounds and actual fresh/update consumers. The old Low is not marked resolved by edits or tests: new canonical focused/preflight, fresh exact-target independent clearance and both original authoritative commands are still required before acceptance.
- Final complete focused263/0 was canonically admittedb60e67... at9bda3b..., existing template alignment7e12c7... passed, and final truthful preflight957568... bound identity524e94... plus all9 effective specifications. Narrow Python lint398fa8... was only a static preflight, never a substitute for the declared full suites.
- The necessary fresh second native review was reserved2c89a9... after assessment1dcd5a... and prepared146af6... using already journal-bound original counterexample813ea5... and current complete263 capture9b0a7a.... Actual review525-02 completed195.62s parent/188.896528s child; its full source-read commands covered the5-path diff and all9 specifications, with no repo code/test/network/helper/write command. Final REVIEW-VERDICT: none was collected3692d7... and canonically admitted44d96d..., eventbdf8bc.../receipt98b985c28d394db4e7fa150403a4f7cc9e19795ae87fe9da989a3267a79a9a7a. Original Low80c986... remains in history; named-profile execution/provider-resolved model remain not_observed.
- Both unchanged original authoritative commands ran through this task's existing own environment via uv run --locked and passed: lints57e452f8362c5ef27199ccd5064ab792ca17b5a27c8b6eb2f1f692cea0b17a3e and smokec176ff30f99e38b3fc45e456b92921a6305b79db4d3cdf1cd8b3192e96ddfa52. The exact two-command report was admitted040959.... Expected negative-test stderr, fixture environment/re-init warnings and backend=fallback are retained, not suppressed or promoted to native/efficiency proof.
- Once-only Japanese advisory294611... returned0:12 historical reading-load findings and2 document-wide connector/contrast findings, none in the3 new sentences. Protected history/terms remained unchanged. A parent line0 interpretation guard stopped before Git, was corrected without a source edit, and caused no repeated lint or validation.
- Exact product commit7da986df37dbd12ead5b16621bdf4406642f1700 contains only the5 reviewed/validated product paths. Canonical implementation acceptance17d289... bound event01ccffadd194b21180a60bdb0268a266f8f42e63c0d5096acd6b8ec9fff1c07f to the exact reviewed target9bda3b.... Own current work records2 formal reviews,3 actual started/completed corrections,0 diagnoses and0 reconstructions; prior consumption/unknowns, source478/522 and all retained obligations are preserved.
- Parent closing proof0de61052be89cbb507c4a32d12a637884ffa00b15cdbbab26c72bd0479ca7035 is prepared outside the repository. Normal completion/archive, scoped lifecycle commit, exact local source publication, worktree/temporary-branch retirement, adopted restoration and exact Issue31/17 reflection are required next and not yet claimed. No push, external authority change, whole-Issue completion or comparative-effect claim.
- Normal completion gateb45e18.../complete1dc453... and archive gatec5992e.../finalizer8b9be6... all returned0; the existing finalizer moved this exact plan to docs/plan/checked/2026/11/01-15/525-observe-explicit-review-receipt-bytes.md and updated the normal indexes. Metadata policy931695... passed. These are actual local lifecycle results, not yet a source-publication or retirement receipt.
- Reviewed feedback input02 kept the earlier distinct native route probe explicit, unknown originating template revision and unknown attribution. Existing agent_select_local check47a510... and draft28bc8d... returned0 for the ignored local native-review-original-binding-20261101 draft only. The worked refusal is parent misuse, not a proven generic defect; existing preflight guidance should be applied earlier. No tracked feedback record, raw log copy, upstream submission, new authority or product scope was added.
