# Prepare current native review inputs through existing verified state and preflight

status: checked
primary_invariant: Prepared review inputs preserve the current verified target and evidence provenance without converting declarations, missing history or formatting success into behavioural proof, execution authority or acceptance.
task_types:
  - template_workflow
  - security
  - skill_authoring
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual existing runner exits2 for prepare-native-review. Its current packet-printing control only produces a route probe; real product packets were manually assembled for accepted Issue31 reviews.","kind":"reproduced_defect"}
  - {"evidence":"An isolated offline schema8 fixture produced the existing eight-field packet from verified current context and current specification digests. Changing the scoped file after reservation changed the target and exposed the stale binding; no real-service review/adoption was inferred.","kind":"bounded_prototype"}
  - {"evidence":"Existing plan_authoring derives exact-once requirement/scope/condition/witness coverage; existing schema8 readers verify state, adopted control, registry, current diff, reservation and capture bindings. The runner is outside the unchanged adopted control closure.","kind":"existing_mechanism"}
completion_conditions:
  - The existing runner prepares a deterministic metadata-only native request from an adopted serial schema8 state, current target/preflight/reservation, specification digests and retained evidence references; it ends with the unchanged eight-field packet and grants no review or acceptance.
  - Missing, stale, foreign-target, contradictory, unbound and unadopted inputs remain refused or explicitly unavailable, never current success. Existing plan_authoring correspondence stays structural; private bodies are not copied and preparation mutates no state, registry, journal, pointer, counter or Git.
  - The new read-only dispatch leaves existing writable runner, refusal, correction, validation, lifecycle and publication behaviour intact; evidence preparation does not grant or consume any of those authorities.
  - Root/generated preparation composes with the existing formal review consumer, installed update distribution and existing preflight guidance; preparation burden and evidence gaps are observed without invented quality or time gains.
  - The shared module, test registration, full versioned update inventory and mirrored skill/orchestration references remain aligned through existing deterministic checks.
  - Existing preflight skill references route the mechanical command while keeping semantic sufficiency, genuine independent runtime review and final acceptance with their existing owners and all declared validation unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:fff87d454570d957bdc779b455247cb928bff77c3f66dd3a2300cea3357dc17b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:47383dcc1110efc400ed5653de628dcb0355855d3c8b0b2fd721a5621570df08","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:eccca11c4ebcf04025262d0d37d67b906a8875ae6a5d48075a49cc02e7349b4f","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:eca9d90fb8944acdd8901908644484590fe30659bf58eca40cec74ac5a7f435d","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f7ac4bc5508bc4e44d6ade660e195ec84652462431abb6e66b7327eba0eff4f0","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:6fdfabffecbc3fe314ed50c2c20b559993682cf591de63a2fb1be80bf01d46ac","witness":"python3 scripts/validate-changes.py --all"}
write_scope:
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_inputs.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - tests/validation_tools/native_review_inputs.py
  - tests/test-validation-tools.py
  - tests/test-sandboxed-plan-worker.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/plan-execution-state.py
  - scripts/project_workflow/plan_authoring.py
  - tests/test-plan-execution-state.py
  - tests/validation_tools/support.py
  - references/validation.md
  - references/template-development.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/455-repair-routed-native-review-preparation-prose.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-copier-template.py
  - python3 scripts/validate-changes.py --all
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - An operator can prepare the exact current native review input from real admitted state and explicit originals, follow target/specification, declaration/witness and before/after references, and pass its unchanged packet through the existing formal review route without preparation claiming a review, receipt or acceptance.
  - Missing, stale, foreign, duplicate, contradictory or unadopted material cannot become current successful evidence or authority; raw private logs and credentials are not copied. Verified observations, matching declarations and unknown semantic sufficiency stay distinct, with canonical state/history and existing safety gates unchanged.
  - The existing root/generated runner and preflight skill expose one reusable operation, with coherent installed/update distribution and all callers/checks aligned. Actual preparation burden and newly found evidence gaps are recorded without a second evidence format, new mandatory model call, control self-adoption or weakened validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:90fc88c9f9cf33b37809aab5414b6ebf7458bfea2b71d4dcf546257e3e44cd11","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:37ba4c02201e1b72cd9364880a6d8ecd99756eb107951328084ee13a85c57e36","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:a85b4f94a43ff7efdf3d364f54f783018a0c6d5575d3a7e6d3f81620d45db3cc","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 既存packetによるレビュー入力生成と証拠参照を実装

## Decisions

- Use adopted necessity-1 serial parent-direct execution after checked453, preserving the canonical reviewer registry and all previous stops/findings/unknown consumption; do not modify any adopted controller dependency or generated seed.
- prepare-native-review means the read-only existing-runner action that verifies an already reserved current prospective native review and prepares its unchanged packet with metadata references; it never executes or accepts review.
- Keep the implementation in root project_workflow/native_review_inputs.py and its existing-layout generated counterpart; early dispatch must avoid writable runner leases/gates while retaining all current-target and adopted-control checks.
- Reuse existing state/journal/pointer/registry/target/preflight/specification and capture/receipt readers, verifying adopted dependencies before indirect verifier loading. Reject stale reservations, actual holds, unsupported legacy/group/candidate authority and unadopted inputs; never fall back to old budgets or fabricate authority.
- Emit bounded ordinary reviewer instructions/source references followed by exactly the existing canonical eight-field ReviewPacket declaration. No new evidence schema, receipt, reviewer identity, turn-zero/verdict claim, output registry or authority record.
- Only explicitly selected evidence is hashed/read for existing bindings; never embed arbitrary evidence/log bodies, private transcripts, credentials or uncontrolled caller claim text. Before/after and current/historical bindings must remain explicit; unavailable proof stays not_observed.
- If an original authoring input is explicitly supplied, reuse its existing profile and plan_authoring structural checks and compare derived protected correspondence to the admitted source plan. A matching declaration is not proof of original authorship or behavioural sufficiency; missing originals remain unavailable.
- Reuse existing preflight references rather than a new skill. Include changed generated consumers and references in the versioned update fixture; exercise actual root/generated and installed consumer paths. Delete the obsolete runner byte-copy test rather than repin it; retain production parity enforcement.
- Use existing standalone control fixture helpers as explicitly synthetic setup, not real runtime/adoption evidence. Consume the prepared input in this task actual fresh native final review; the parent independently verifies its packet before dispatch and keeps all existing receipt/validation/commit/publication gates.

## Tasks

- [x] Implement the shared read-only current-target input preparation and thin existing-runner CLI dispatch, without touching adopted control or writable authority.
- [x] Connect retained observation references and optional existing authoring correspondence while preserving missing/stale/unknown and private-data boundaries.
- [x] Exercise actual root/generated CLI, stale and missing counterexamples, existing hook/native-consumer composition and nonmutation; preserve existing runner behaviour.
- [x] Align current skill/orchestration guidance, inventories, test registration and actual installed update consumers, and record observed preparation effort and evidence gaps without invented benefits.
- [x] Obtain exact-target independent native review and every declared focused/full witness, commit the accepted product and record committed implementation acceptance.

## Validation Notes

- Owner instruction explicitly selects existing Issue33 mechanization after31; issue prose alone supplies no authority. Accepted453 product ca6839a321bd5da9ea658b6197cdd151a30ce42e and local publication dc7d8a708127e4f76b3c5a4cc00d7f9ef0939387 permit the next fresh admitted execution, never reopening452 or any legacy stop.
- Parent performed bounded current/counterexample CLI feasibility before numbering; the offline fixture is not actual service evidence. Full decision audit and advisory referent contract stay local outside numbered plans.
- Implementation is parent-direct because evidence/provenance handling is high risk; no writable worker or lower classification is used to obtain authority. Read-only helper investigations are advisory and require original-source checking.
- No remote push, PR mutation, merge, release, payment, provider, credential or permission change is part of this implementation. Existing separately authorized exact-target public communication remains subject to its policy.
- Completion, archive and managed local publication remain mandatory parent closing gates after committed product acceptance; task checkboxes do not assert those future receipts.
- Formal focused command `python3 tests/test-validation-tools.py` exited1 on target `sha256:6cd33a6e10d95d36b811eec5e2a2878c5c1c7a76d8b05d6160b3019e8e642873`: 516 tests, one error in the unchanged routed-prose guard. Output digest `sha256:4b9adfce7a29c41d6f640b9730322a3f1623609284e84dd223c8163af41af2ad` and the failing prefix remain retained; no success is claimed for unrun focused/full commands.
- A bounded read-only reproduction exited1 at the same predicate. Fresh actual native independent diagnosis, packet `sha256:3d437e0c7ffc3d02f010ee4ed7017123c8c2e93aa629c8a182e3259822876d7a`, confirmed one still-unfixed Medium formatting defect: fences and continuation backslashes in both routed preflight references.
- The parent recorded confirmed diagnosis and `repair_required` against that exact failure, unchanged primary invariant and independently bounded two-reference scope. This source execution is stopped, not reopened; its candidate15 paths, observations, unknown historical consumption, failure and review originals remain in frozen source custody.
- Repair authoring exposed a parent classification error before publication: repair_validation included `python3 tests/test-validation-tools.py PlanValidationCommandsTest.test_assumption_cases_and_guidance_are_registered`, which existing authoring rejects as an unallowlisted authoritative command. A two-suite repair mismatches the exact recorded list; the matching four-command draft fails admission. The provisional455 bytes remain local and unpublished, not an admitted prerequisite.
- Adopted control requires the repair manifest's validation list to equal the recorded classification, rejects product records after repair_required, and admits neither unrelated work nor reconstruction from that state. No supported post-stop classification correction was found. Do not alter the stopped journal, relabel the stop, relax the command allowlist or self-adopt changed control to continue.
- This is an admission contradiction, not count exhaustion. No repair or source product is accepted. All three source acceptance items, scope15, specifications, required validation, safety and external-effect boundaries remain unchanged; resume only through an authorized admitted path that retains this stopped execution and its unresolved finding.
- The later adopted6076197 correction path retained immutable correction5c9924d and the original stopped history/candidate; newly checked and published repair455 is a distinct admitted plan, not the unpublished draft described above. Genuine repair product7eb4987d96cf818d5eabec7cb85479a41400785c passed native exact-target review and every unchanged classified focused/authoritative capture. Its protected checked archive was managed-local-published atd8b07a30db1800d7b41ca32b1dc7cf41d4f03cdb with task/branch retirement; actual source current-work verified relocated review custody afterward.
- Rebind only that same repair prerequisite to its exact checked archive and activate this source through the existing checked-repair-resume route. All original requirements, three acceptance items,15-path scope, primary invariant, specifications, focused/full validation, safety and external-effect authority remain unchanged. Original454 execution stays stopped; this metadata update accepts no source product and grants no old-run correction or validation.
- Publish this activation before preparing a fresh454 execution against its new published source HEAD, same canonical reviewer registry and retained checked-repair proof. Preserve the original15-file candidate/failed records, accepted corrected prose and all separately accepted upstream changes; any continued feature changes require the fresh admitted execution and actual route. Existing owner-selected native input code5dc9640 applies only within its recorded this-directive scope and adds no private-config/process/writable/model/payment or remote-publication authority.
- Fresh execution51b149c against publisheda01f3fd was admitted through checked_repair_resume with the same canonical reviewer registry and actual fresh route proof. Original454 state6148990 and journal511d749 remain byte-identical and stopped. The original6cd33a6 candidate remains in immutable correction.patch, stash1b20373, verified local tar and external raw-index backupefdc985; advancing the live checkout/index did not rewrite historical custody or accept that candidate.
- Three-way composition preserved separately accepted39/native-admission code and the accepted455 prose. Actual benign filter-driver counterexamples reproduced effects for literal set/unset/unspecified drivers before correction and passed afterward. The out-of-scope hypothesis was not reproduced, so no broader guard redesign was added. Incidental source-wording tests were deleted rather than repinned; behavioral/race checks remain.
- Actual root/generated CLI, refusal/nonmutation and versioned Copier update consumers passed12 domain tests in102.067s. Installed code was not repaired from source-tree copies after installation; the actual hook-produced packet-start bytes reached the existing explicitly offline synthetic formal consumer. Fixtures prove protocol behavior, not provider/runtime execution.
- The real live missing-reservation call exited1 with empty stdout and unchanged canonical state/journal/registry/pointer/index. The reserved real prepare-native-review call exited0 in1.012815226s, emitted7401bytes and left those same protected inputs unchanged. Parent independently verified its unchanged eight-field packet432af85. Original authoring and explicit before/after originals were not supplied; no semantic sufficiency, provenance or quality/time improvement was inferred.
- Genuine fresh native independent review session01a1450b-86e1-7401-bf14-15f02979e137 performed65 observed tool calls and returned REVIEW-VERDICT: none on exact103063-byte targetf7e9b975. Strict source-bound turn-zero/verdict checks passed; actual receipt and manifest were admitted through the canonical registry. Session digest4d10e7e, transcript9940c307 and hooksfb9673d8 remain local originals. Capability resolution itself proved no named-profile execution.
- Every unchanged focused command passed and its actual capture was recorded: test-validation-tools229.941s/outputbd785018; test-sandboxed-plan-worker193.043s/output44261363; check-copier-template49.656s/outputcda00fe8; validate-changes --all0.573s/outputd98f915c. No diagnostic result replaced a declared witness.
- Both unchanged mandatory commands passed in this task worktree's own uv run --locked environment with TMPDIR=/var/tmp: lint-project-workflow749.859s/outputaa70b79f and smoke121.331s/outpute5d978f6. Exact-target assertions held throughout; both canonical validation captures were accepted.
- Product1350b355a52cdae68dd0233249c82b6faccd2ecd contains only the reviewed15-path scope's13 changed artifacts and was accepted through implementation_accepted. Detailed originals remain under .agent-logs/issue33-source-validation and .agent-artifacts/issue33-source-reentry; external execution identity is issue33-native-review-inputs-resume454-20261016. Completion/archive and managed local publication remain separate closing gates; no push, PR mutation, remote merge, release or extra payment is authorized or claimed.
