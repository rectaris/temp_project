# Bind independent repair through contract-successor lifecycle

status: checked
primary_invariant: A versioned successor may defer for its exact canonically classified repair across only an otherwise identical owner-adopted maintenance pin and reactivate after accepted checked repair, preserving source requirements, validation and stopped bytes; documentary provenance grants no execution or continuation authority.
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
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual original574 authoring plans-only1 rejects versioned573 in_progress-to-deferred; output d061f8aa506510c32f6d2bf1ed2fb7bf574fab220c7a038ff08ce08c02df01d1. Two independent source assessments corroborate incompatible C repair deferral and reconstruction lifecycle/protected-field rules; no confirmation rerun.","kind":"reproduced_defect"}
  - {"evidence":"Real frozen C schema8 reader/shared locks and distinct-checkout historical promoted custody pass for original repair_required36ef with formal4/corrections5 intact; source/index/candidate unchanged, no lease reset/ROOT rebind. Evidence8d1dba0abb51e47d0d2f1d1d5a82d8839a7656751de5bc91c36f658f3200a6e1. Schema8 evidence digest differs from file SHA.","kind":"existing_mechanism"}
  - {"evidence":"Private in-memory projection of genuine canonical source plus repair574 draft accepts exact deferred prerequisite and refuses16 wrong chain/scope/validation/body/summary cases, preserving nonzero consumption. Evidence87aca153eb5db0d16d5c29acb91834814f65ee85b3db2ef7899db75340579f9b; not a durable producer/CLI or product proof.","kind":"bounded_prototype"}
  - {"evidence":"Owned real-manager plan/direct two-role transport uses exact private marker64fb, both real own environments, normal delivery and already-published cleanup; all34 channels verify, both tasks/branches absent. Evidence69557485fd749ede153b5345a27d9c434ff884c1f278563b243aade137cde17b. Mechanics only, not controller acceptance.","kind":"bounded_prototype"}
  - {"evidence":"Owner-authorized mirrored first-implementation/publication-only procedure c790c66a8f388b6c7bc7ea9eb4329afba029274a passed independent assessment and original lint/smoke0/0, then normal dev publication/retirement. Existing schema3 rebind baseline/transaction and strict Copier inventory already carry both reconstructor layouts.","kind":"existing_mechanism"}
  - {"evidence":"Fresh owner3ab55 binds the disclosed pin-inheritance extension. Mirrored policy87c9f0e1f7b8b5e969880501bc4b3261009ef2e8 exact69f passed independent assessment and original lint/smoke0/0, normal dev publication and own retirement; no helper implementation or source adoption.","kind":"existing_mechanism"}
  - {"evidence":"Independent source assessments9d8e35c1 confirm existing C dispatch can use only the existing helper extension: genuine classification, exact immutable child declarations, absent correction and two-sided committed-policy proof. Stable adopted pin through repair/fresh resume; no C source change.","kind":"existing_mechanism"}
  - {"evidence":"Existing R journal binds baseline preimage/target and transaction identity; typed recovery can inspect only its appended tail. Actual Root baseline1073492 bytes exceeds a one-MiB journal assumption. Source assessment164439c2 identifies inert startup, snapshot binding and prospective/history consumers without a new journal schema.","kind":"existing_mechanism"}
completion_conditions:
  - Root/template reconstruction support remains aligned by the existing checker without a new module, controller, approval ledger, command matcher or validation allowlist.
  - Typed documentary deferral/checked-activation passes every spec, baseline, projection, history, leaf and recovery consumer; old schema and journal shapes and protected source body, summary and requirements remain unchanged.
  - A genuine versioned schema8 source binds only its classified repair across an otherwise identical published descendant pin and resumes after accepted checked repair; wrong/stale/forged/unsafe/control/custody/scope/validation/checked-only or omitted-correction inputs refuse; stopped/current/unknown history remains.
  - Actual Root, fresh and every supported disposable updated installed caller proves bounded repair metadata behavior, preserving project-owned code, policy, configuration, plan history and original validation without inherited Root approval.
completion_witness_map:
  - {"condition_sha256":"sha256:cc90492bac67e0244257f78841603f86551bd57fdf16d0fcd5c8b53f2d057d09","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:ebe99e83f7e74394fd47ac991d14c9edecf57d15eef3254c7e2ef6d25052ea16","witness":"python3 tests/test-plan-restructure.py"}
  - {"condition_sha256":"sha256:7b09106cc3c4b71c8adc21b7a2a3e8de2208c87eb8ff9524c64fdf77b656ef3c","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:43d0ae843742e7f47b4bc69f1f5d3c01e30fdee9b7fa809e958e2d4d19ff1fe3","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/restructure-plan.py
  - template/.project-agent-workflow/scripts/restructure-plan.py
  - scripts/project_workflow/repair_validation.py
  - template/.project-agent-workflow/scripts/repair_validation.py
  - tests/test-plan-restructure.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
  - docs/plan/active/574-confine-immutable-guard-startup-to-adopted-file-edits.md
  - scripts/plan-execution-state.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/manage-plan-worktrees.py
  - scripts/project_workflow/process_runtime.py
  - scripts/complete-plan.sh
  - scripts/finalize-active-plan.sh
  - tests/validation_tools/worktrees.py
  - tests/validation_tools/publication_preflight.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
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
  - python3 tests/test-plan-restructure.py
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root/template correspondence stays enforced, with no C/guard/manager source change, new module, second authority ledger or weakened validation definition; only the authorized existing repair-validation helper's pin-only compatibility is extended.
  - Typed metadata and trusted startup/recovery protect exact source identity, predecessor transition, requirements/body/witnesses/summary and existing baseline/record/legacy semantics; documentary proof never grants execution or clears a finding.
  - Actual schema8 failure/diagnosis/classification, two-sided committed-policy pin continuity, effective repair and accepted checked lineage govern deferral/reactivation, with safe real-path frozen control before callbacks; no ROOT rebind, omitted correction, false checked acceptance, spent-zero assumption or changed stopped bytes.
  - Root/fresh/all actual update consumers retain normal/refusal and non-destructive preservation/validation behavior. Conditional procedure supplies no generated owner approval, controller adoption or source573/574/Issue acceptance.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:8e2c668e93645e566dc40a689927492f9f1ec7f0b977a30527b7b97e05633fe6","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:83b94aa0bf70811aca386746f28a09fc3ca85226b43d65e1f7059c1fd6f3b848","stage":"focused","witness":"python3 tests/test-plan-restructure.py"}
  - {"acceptance_sha256":"sha256:e519c7976dc65bba7b440599a082017bdf65a4e0ef3c66aa44c2d9412b9af829","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:31c58432ebc27410566792da2c2992e07eaea4f75705755ce21ff08f4528c464","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 後継計画の独立修復と再開を元の証拠に結び付ける

## Decisions

- Tier2/classA/high-risk/ordinary-ambiguity serial parent-owned first implementation under published c790/87c policy and actual bounded owner approvals926a/d5e/3ab55. No writable worker/new schema8 ledger, self-admission or synthetic formal receipt; parent actual evidence supplies local installation acceptance only.
- Keep this installation and index non-runnable/deferred with explicit bootstrap reason until its own unpublished completion/archive transaction. Checked backlog authoring and ordinary metadata handling must never create two in_progress rows, even provisionally; source573 remains canonically stopped and574 deferred.
- Exact eight product paths only; C/guard/manager source stays unchanged. Extend schema3 checked/apply rebind with bind_independent_repair and activate_checked_repair, using independent_repair_deferral and checked_repair_activation documentary records. Preserve historical schema1-4 shapes and every old operation/gate; no general status relaxation.
- Cover admission, exact replacement fields, baseline parser, digest/chain/validation projection, leaf lifecycle, prospective verification and recovery. Keep existing lifecycle locks, journal schema, dirty snapshot and atomic writes; rebind provenance is never a second approval ledger.
- Before new-operation callbacks, acquire regular no-follow/nonblocking static JSON: specifications retain the one-MiB bound, recovery inspection is bounded at64MiB, exceeding the actual two-baseline payload. Bind routing to exact bytes/identity and recheck under existing locks; malformed or changed operations refuse rather than select another guard.
- Read genuine schema8 source through existing private readers/shared locks, exact pointer/genesis, source HEAD/plan/index/full candidate and original/promoted custody. Select trusted code from actual outside-checkout custody/source_ref, never candidate HEAD or inferred primary task authority; verify real physical adopted closure before callbacks. Retained control selection is explicit installation-only, same-common/registered and source/policy-bound, never refusal fallback or ROOT rebind.
- Construct the published guard freshly through the existing module loader, including its canonical guard-cache name before old published R readers; do not reuse mutable cached code. Keep executable physical root and inspected data root distinct. Bind raw source SHA and canonical schema8 genesis/leaf evidence digest separately.
- Extend only verify_transition's genuinely absent-correction ordinary independent_repair case. Require a distinct schema8 child, exact three-key source-genesis/classification transition, classification(), raw check_authoritative(), immutable child plan digest and ordered classified scope/mandatory commands. A correction key, required record or orphan patch cannot be omitted/null/malformed and fall through.
- Prove both policies with historical_policy(child, freshly verified operational policy), then historical_policy(source, child.execution_policy): actual committed bytes/digest/value, policy publication before each admitted source, identical non-pin owner/safety/history and descendant pins. Keep the old genuine correction branch unchanged; no context/accepted-history/whole-R recursion inside the helper.
- Deferral changes only source status/truthful reason and original predecessor list plus exact classified repair; source body, tasks, summary, acceptance, safety, scope and witness maps stay unchanged. Proposed repair remains non-runnable until ordinary C admission; metadata is no edit permission.
- Checked activation first proves real accepted independent_repair lineage, clearing accepted history, exact reviewed product diff/commit, completion, unique checked archive and published archive/index, including effective correction evidence. Do not call full repair_resume before proposed activation is published; that unchanged full gate remains mandatory at fresh source admission.
- Historical documentary verification uses bounded immutable facts/digests and protected projections, not live canonical issuance or a retired private checkout/control root. Keep private locators out of committed records. A successful hash projection grants no authority; live issuance rechecks canonical originals.
- Keep all source573/572/561/478 state/journal/pointer/registry/candidate/findings and observed/unknown consumption unchanged. Current source formal4/corrections5 is real history, not a ceiling, zero or permission. Keep unpublished/published574 requirements and normal C gates intact.
- Register genuine versioned schema8 composition with nonzero consumption, no correction, actually changed R/helper and adopted descendant pin, normal repair admission, accepted checked repair, activation and fresh source admission. Continue through source completion/normal publication/retirement and retained current-work, including intervening accepted work at the same pin, across Root/fresh/every actual update actor.
- Cover inert positional/direct-call startup, input replacement, wrong source_ref/control/custody/cache and callbacks, both typed recovery operations across rollback/replay/verifying/terminal phases, missing original spec/live issuance evidence, partial baseline, typed-prefix/legacy-tail distinction, stale head/content/inode/hardlink/history and generated prospective verification. Keep ordinary valid selectors and their broken-guard refusal; no global hook/guard-loader change.
- Candidate control stays in declared offline fixtures until exact independent clearance and all unchanged focused/full validation pass. Parent then accepts/scope-commits only that product; independently review every source status/index/reason/classified574 prerequisite/provenance/baseline byte before its sole documentary issuance in this checkout for unpublished completion. Use frozen adopted C read-only, preserve held source/state/pointer, initialize no C run, execute no574/573 and adopt no pin. Activate/archive only this installation while other rows are non-runnable.
- Only the separately explicit one-use publication-only direct task may import that exact accepted closing commit without edits from the actual source ancestor, using unchanged installed managed publish. Retain both task identities/commit/proofs, prevent concurrent target mutation, retire delivery and original implementation through supported already-published cleanup. No direct-task implementation or bypass for573/574/others.
- Local acceptance and documentary completion are not operational adoption. Bind the separately authorized minimal pin to the exact accepted revision/scope before ordinary574; keep that pin stable through574 acceptance and573 fresh checked-repair admission. Preserve all original feature/review/full-validation/publication obligations. No push, PR/Issue/merge/release, model/profile/account/credential/payment/permission change or refused-effect retry.

## Tasks

- [x] Publish this normally checked exact-eight-scope installation non-runnable/deferred alongside deferred574, preserving stopped573 bytes/history and one runnable row; retire metadata authoring before the exact plan-bound implementation checkout.
- [x] Bind actual owner/source/control/candidate/failure and immutable state/registry/custody; implement only the two documentary operations, existing helper pin continuity and all startup/producer/consumer/history/recovery safeguards in eight paths. No replacement execution, candidate self-approval or C/guard/manager source change.
- [x] Prove the real changed adopted pin/repair/resume and adversarial producer/consumer paths in Root/fresh/all supported updates with every preservation assertion, all unchanged focused4, independent exact-final-target clearance without High/Medium, then both original authoritative commands in the own locked environment.
- [x] Record parent acceptance of actual product d8f0a30ffbeb177444863114f0a624292c85b209; independently clear exact source/index/reason/prerequisite and machine provenance, and issue only that documentary deferral through official R with frozen read-only source proof. Preserve original held state/pointer/High and Japanese summary; no pre-adoption C execution.
- [x] Bind the actual one-use publication-only authorization, exact accepted product/review/validation, original implementation identity and required checked-closing/transport/source/retirement proofs. Actual preparation/import/publication/retirement remain the mandatory immediate same-task gate below, not a completed effect asserted here.
- [x] Record actual accepted revision, independent provenance, all focused/full captures, annotation limits and source preservation; bind the separately authorized exact-version adoption target and unchanged scope. Actual adoption stays after checked publication/retirement; normal574/fresh573 and original Issue predicates remain outstanding.

## Same-task completion and publication gate

- This document describes accepted implementation and bound next lifecycle conditions, not an already observed publication, retirement or operational adoption. Its closing bytes remain provisional until this same task completes normal publication and both exact retirements. Parent reporting and the retained task todo stay open until those actual effects are verified.
- Preserve the complete original post-acceptance instructions below as mandatory immediate steps of this same575 task, not deferred work, a successor, a new allowance or a requirement deletion. Only actual implementation/binding facts are checked in Tasks; no future effect is marked performed.
- Record parent acceptance of the scoped product; independently clear all proposed source annotation/prerequisite/provenance bytes, perform only that documentary transition with frozen read-only source proof, then normally complete/archive this installation unpublished. Preserve Japanese summary and original held checkout/state/pointer; no pre-adoption C execution.
- Reserve only the actually authorized publication-only transport for that exact accepted closing commit; import with no edits through ordinary descendant history, normal managed-publish/retire delivery and already-published cleanup/retire original implementation. Verify intended exact source tip and both own checkout/branch absences; no manual refs or replan-journal substitute.
- Report actual accepted revision, independent provenance, all focused/full captures, annotation limits and source preservation. Separately bind exact-version adoption; hold one pin through normal574 and fresh573, keeping original Issue predicates and completion evidence outstanding until actually satisfied.
- Use only unchanged complete-plan/finalize and managed publication commands. No manual archive, private publisher, C575 admission, direct-task implementation or hook/ref bypass. Actual same-task post-archive results are bound outside this self-containing closing commit and govern the final success report.

## Validation Notes

- Parent audits366ff/3e9e5c84, independent design9d8e35c1 and startup/recovery/annotation164439c2 stay outside active plans; exact owner records926a/d5e/3ab55 retain full proposals/verbatim responses. This plan records accepted instructions, not debate or source authority.
- Source573 actual36ef hooks1/299/one failure has fresh genuine High diagnosis and unchanged-boundary repair_required classification. Root metadata plans-only1 is a distinct preflight failure, not a new source failure or formal receipt. Preserve original output and all prior evidence; do not rerun for confirmation.
- Actual c790 target46d and87c target69f each passed actual read-only independent assessment and unchanged lint/smoke0/0, normal dev publication and own retirement. Latest accepted policy87c9f0e1f7b8b5e969880501bc4b3261009ef2e8; generic assessment has no observed native-profile/provider identity or canonical source receipt.
- Actual Source reader8d1 verifies real physical frozen C from an exact published policy before canonical schema8/state/historical promoted custody; two earlier read-only API precondition refusals remain retained. No lease/ROOT/ledger change occurred. Canonical reader evidence digest must never be mislabeled raw file SHA.
- Private projection87aca accepts exact deferred+574 and rejects16 explicit chain/scope/validation/body/summary counterfactuals using genuine source; it is not durable CLI/record implementation or acceptance. Source formal4/corrections5 and unknown old history remain.
- Owned disposable transport695574 uses actual unchanged accepted manager d16b, real own environments, exact marker64fb and normal delivery/cleanup; all34 channels verify and both own tasks/branches are absent. No marker commit is actual reviewed/full-validated maintenance or live source publication.
- Existing schema6 stopped-standing proof remains historical-only. Genuine diagnostic-placement repair corrections retain their strict record/transition; they cannot be fabricated for573. The new helper proves only otherwise-identical published pin continuity plus genuine classified repair, not owner identity or maintenance acceptance; parent actual adoption evidence remains required.
- Read the whole v1.4.5 migration guardian before any applicable before/after step; use disposable copies/updates only. Approved retained2.0.15 enters validation-child PATH only if existing immutable fixtures require it; no native/global PATH/model/account/runtime change or host2.2.7 substitution.
- No new execution ledger or canonical review receipt is manufactured for the named first implementation. Parent actual evidence is required in place of candidate self-admission; every real hook/runtime/ownership/validation/publication refusal stays binding. Code that only implements a producer/enum or an unexercised consumer is incomplete.
- Six-path metadata input6cda failed existing tracked-only fixture positives: plan.md was tracked but new574/575 were not. Independent diagnosiscdfe confirmed input incompleteness; exact3 stagingdd792 changed no document/test bytes. Narrow existing two cases passed0 (output7017ea18). Full lint was cancelled and smoke unrun when the separately confirmed pin gap1fae made that input obsolete; preserve failure/interruptiond455 rather than relabel success.
- Original author normally resumed and fast-forwarded87c with all three draft bytes preserveddd769; its environment was checked, not resynced. Existing shared-written575 and original reservation/input remain historical; no new ID, ledger, attempt, budget reset or source reopening occurs in this material provisional update.
- Metadata1e3718025865501368ab007960aa4ed960cab9f3 passed exact-target independent admission review2d3b9ec0 and original full lint/smoke0/0 (parent evidence41534aa9), then normal dev publication/author retirementc3cff0ca. Normal plan-kind575 preparation632fa24d created only its own locked environment once; original573 remains stopped, with no new execution ledger or operational adoption.

- Exact eight-path product d8f0a30ffbeb177444863114f0a624292c85b209 was normally scope-committed after parent acceptance75d2f894 and actual committed bindingfc36b1c8. Reviewed patch eeaae4a8; R/Pin production scopes612be365/aab56a18 and real-guard fixture delta cbcfb2a3 are clearing. Requested named native/provider identity was not observed; these generic read-only assessments are not canonical C575/source receipts.
- Original focused4 all exit0: checker, full R255 tests, full C443 tests, real Root/fresh/all supported Copier update callers. Input28d4c97c and verified original channel/sequence proof5133cc6a remain exact-target evidence. All original consumer-preservation assertions remained enabled.
- Both original authoritative commands ran unchanged through this task's own uv run --locked environment, exit0/0; input838542d2 and verified channel/sequence proofb5b4eead. Normal same-task/owner resume1ab735c8 checked the existing environment without resync. No reduced validation command or candidate execution ledger supplied acceptance.
- Preserve all actual earlier input-wrapper, oversized fixture, once-only route, post-retirement directory and legacy fake-Guard failures plus their fresh independent diagnoses and bounded corrections. The final old promotion test uses the real guard, real reserved successor and persisted claim flag, keeping candidate/contract/verification/malformed-input predicates; narrow actual consumer0 and final fullR255 pass. Earlier failure captures are not relabeled.
- Independent R review found two recovery issues, both corrected and reassessed: unrelated ownership-record races cannot abort recovery, and initial journal admission reserves all future replacement identities within the original64MiB reader bound. Real normal/rollback/replay/terminal composition and bounded-growth refusal passed; no bound increase or ignored failure.
- Before actual effects, original Source573 snapshot/held plan/index/full candidate/custody, raw statec946df5f, canonical evidence dd5b6faa, pointer48c9cf4f and the four original stopped storage files matched their retained baseline912e7e04. Source formal4/corrections5/diagnosis1, nonzero prior cumulative history and explicit unknown consumption remain preserved, not a ceiling or permission.
- Exact source/index document meaning c2c469f3 and actual derived metadata ae7770d9 were independently cleared, with actual accepted-commit and fresh source/effect binding63f3f3f3. Sole official R deferral exit0 produced only the reviewed Source573/index/baseline bytes, actual receipt3b43e7d9; historical readonly R --verify0 is e68751db. Record7500cfde is documentary only: original573 High/repair_required, original held checkout and pointer remain unchanged;574 is still deferred and unaccepted.
- Closing task wording separates observed implementation/binding from its logically later archive/publication effects without removing any original instruction. Parent lifecycle audit8ac2ffdb remains outside active plans. Exact one-use transport preconditions3d7a57dd are unconsumed; no transport checkout or import has occurred. Source ref stays dev until normal publication, and success requires both exact own task/branch absences.
- Separate adoption target bindingb5b02709 names only accepted d8f0a30ffbeb177444863114f0a624292c85b209 and the existing project-owned controller pin; no pin or owner/model/provider/account/rights/payment field has changed. Actual checked publication and retirement precede that separate normal operation; keep one adopted pin through574 and573 admission. Source574/573/whole Issue55/40/57 completion is not supplied by this installation.
- Local template-feedback draft3a9b96f5 was prepared through the existing tool in agent_select_local mode after exact evidence review, with revision/attribution unknown. It remains ignored and unrecorded; no product-task record persistence or external submission occurred. No link, Issue, push, PR or operational adoption effect occurred in this implementation transaction.
