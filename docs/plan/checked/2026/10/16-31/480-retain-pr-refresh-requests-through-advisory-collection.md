# Retain PR refresh requests until coherent advisory collection is saved

status: checked
primary_invariant: Each accepted refresh request remains pending until coherent collect results for its exact enrolled PR are atomically retained; duplicate input, failures and concurrency preserve requests and review history without granting execution or publication authority.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"scripts/project_workflow/pr_review_intake.py:318-342 retains edited/head-specific review versions;430-480 classifies/reports them;533-587 and724-738 already lock collection and atomically replace bounded private state.","kind":"existing_mechanism"}
  - {"evidence":"The CLI at pr_review_intake.py:699-738 exposes collect/reconcile/classify/report only. Adding explicit refresh-request ingestion to that existing state connects directly to the existing complete GET-only collector at626-696.","kind":"existing_mechanism"}
  - {"evidence":"tests/validation_tools/pr_review_intake.py has actual root/generated CLI fixtures, fake_github, collection-failure and lock-order cases. tests/smoke.sh:937 exercises the generated CLI; tests/copier-update.sh owns disposable real update lanes.","kind":"existing_mechanism"}
  - {"evidence":"Existing wrapper loaders, tests/test-validation-tools.py imports, copier_inventory.py membership and check-copier-template.py:4206-4225 already cover both intake modules/specs. No new installed file or provider operation is needed.","kind":"existing_mechanism"}
completion_conditions:
  - Existing schema1 report/classify/collect/reconcile retain their format and behavior; only explicit request-refresh creates schema2, preserving all prior PR observations, versions, decisions, CI and provenance. Report remains read-only.
  - An operator can persist safe bounded IDs for the exact initialized PR, replay an identical ID without duplicating work, and report pending versus served requests separately from unclassified review inputs; absent/foreign/unsafe/oversized input refuses without replacing state.
  - A coherent collect may serve its captured pending IDs in one atomic replacement. Before replacement, acquire/serialize/store failure preserves old bytes. After replacement an error leaves outcome unconfirmed until actual state is read; all IDs/history remain, with no partial records or assumed success.
  - Offline reconcile never serves requests. Every failed writer retains request IDs/history under the same replacement boundary; interruption and subsequent read reconcile actual state without blind replay. A request serialized after collection stays pending; later operations preserve served records.
  - Actual fresh and Copier-updated installed CLIs exercise initialization, schema2 opt-in, duplicate IDs, successful fixture collection and refusal retention. Updating preserves schema1 private state and project-owned product, policy, configuration, plan history and validation.
  - All CLI layouts continue to report advisory_only=true and grants_authority=false. Requests carry no raw event/comment body or credential; no inference, repair, remote writer, workflow installation, push, reply, mandatory-check waiver or source478 authority is introduced.
completion_witness_map:
  - {"condition_sha256":"sha256:c4f7d5125ada3d46cf1b7e07e67b1d6e0ae7e0c525f08ae4af1793c17fee5959","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:a7c2494109d3a5db5d22b445077a6f418e2c77a56071a4fb8a3ac9170af7dafc","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f35525863b9f2e3ba74b9eca156344863013b5db01fe14c3ade02d504bb18cc1","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:a17ae1a67d85883d0fdcefe83118901e2909572708175a5930a4083992531039","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:8d0c1c76324d9cb84cb0438d2598773aca2e029abb2109a837d86a7cb46806b1","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:25ababafbba02428b7677c357562c47d8d2d1c26132718649c4351e01e207bca","witness":"python3 tests/test-validation-tools.py"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - tests/validation_tools/pr_review_intake.py
  - tests/smoke.sh
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/pr-review-intake.py
  - template/.project-agent-workflow/scripts/pr-review-intake.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - scripts/plan_validation_commands.py
  - scripts/run-sandboxed-plan-worker.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/447-collect-and-reconcile-read-only-pr-review-input.md
required_specs:
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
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
  - An operator can persist and consolidate refresh requests for one enrolled PR through existing root/generated CLI acquisition and reporting, preserving schema1 behavior and prior review history while only explicit request-refresh opts into schema2.
  - Acquire/store/reconcile failures, interruption and concurrency lose no accepted IDs or history. Before replacement old bytes remain; after replacement unconfirmed outcomes are read back as pending or served against coherent retained observations, without blind replay or invented authority.
  - Actual freshly generated and Copier-updated CLIs provide the same normal/refusal request-to-collect-to-report behavior while retaining prior schema1 state and project-owned files; all remaining Issue23 deployment and write-operation requirements remain required.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:30a650553c1df57d49b34a86615606e20759f3bf02e7e170f8ebcbe5f1526f30","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:72e45e5030f652504035a39b5954a354cf72c4b39038bed74b54e6f6174c6ece","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:a90b240ab0eba47c1910bb416faf421ae2cc21d0a0ed418adbde6b82732a2ef1","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Implementation starts only after parent completes the owner-selected adoption of7501ae6 for independent work, publishes this checked plan and admits its exact managed task with supported independent-work evidence and canonical retained history.
  - The supplied JSON is a proposal, not an allocated plan or execution authority. Parent must check actual bytes, correspondence and command admissibility through normal authoring before publication.
  - No production host/App/pilot/bot/inference setting is needed for these offline fixtures; actual deployment, source transmission, permissions, fees and remote effects remain separately unfulfilled and unauthorized.
checked_summary_ja: PRの再取得要求を保持し、正常に保存した観測へ結び付ける

## Decisions

- Use the existing private advisory state, persistent file lock, bounded parser/text checks and atomic replacement; add no queue service, parallel authority ledger, controller, provider endpoint or workflow.
- request-refresh means the explicit operator command that records a safe supplied request ID for the exact initialized PR without collecting or authorizing effects.
- pending means a retained accepted request not yet tied to a coherent collect observation saved atomically with it.
- served means a retained request tied to the exact coherent collect observation saved in the same state replacement; it is not action authority.
- Add request-refresh --state FILE --repository OWNER/REPO --pr NUMBER --request-id ID for an existing exact initialized PR. IDs are caller-declared acquisition hints, not authenticated GitHub deliveries or permission.
- Keep schema1 operations on schema1 unless explicit request-refresh opts into schema2. All schema2 readers/writers preserve refresh records and complete prior observation/version/decision/CI/provenance history; read-only report never rewrites state.
- Store bounded pending/served request records. Identical repeated IDs return retained status. Tie served IDs to the locally retained target/head/observation metadata; do not fabricate provider receipts or use untrusted event timestamps as collection ordering.
- Keep collection inside the existing state lock and capture pending IDs there. One atomic replacement saves coherent observation plus served metadata. Before replacement, failure retains old bytes; an error after replacement means outcome is unconfirmed until actual state is read as pending or served against that same coherent observation, never partial records or assumed success. Retain every accepted ID/history; add no rollback machinery or automatic replay.
- Offline reconcile may update advisory observations but cannot serve refresh requests. Failed reconcile/classify follows the same pre/post-replacement uncertainty boundary and never loses IDs/history. Classify/report cannot serve requests; later successful writers preserve every request record.
- Use existing record/byte limits conservatively and refuse before mutation when full; retain served history without pruning. Lock-timeout ingress is unaccepted input, never successful delivery. This feature provides no timer, transport guarantee, automatic retry or exactly-once claim.
- Extend existing tests with deterministic process rendezvous, normal/failed fake-provider acquisition, same-ID replay, failures before os.replace and directory-fsync failure after successful replacement. Verify actual-state readback without partial records, lost IDs, invented success or blind replay. Never call a real provider or claim fixtures prove live delivery.
- Exercise actual freshly rendered and Copier-updated installed entrypoints, including a schema1 state retained across update before explicit opt-in; do not substitute copied-source equality for consumer behavior.
- Keep the wrapper loaders, existing test import, registered inventory and alignment checker unchanged: all required files already exist and are registered. If another necessary path is discovered, obtain checked scope amendment before writing it.
- Use parent_direct implementation for all eight paths, as the outer parent explicitly selected after source inspection. The current sandbox runner refuses seven protected paths; ordinary risk does not override that gate. Do not split scope to bypass it, launch a writable worker, edit the runner or add another controller.
- Retain exact-target independent review, every declared focused and mandatory command, own-task-worktree locked environment, parent acceptance and managed publication. Full test command without diagnostic selectors is the declared witness.
- Preserve all remaining Issue23 requirements: authentic notification delivery/scheduling, exclusive remote writer, model-backed judgment, isolated repair/trusted publication, head freshness, required latest CI, push/reply reconciliation, permitted subjects, host/private storage, App/authentication and spending decisions.
- Preserve source478 stop, original candidate/findings/history/unknowns and actual service/administration refusals; this task grants no source continuation, inference, account/credential/payment change, remote write or operational installation.

## Tasks

- [x] Implement explicit refresh-request ingestion, strict schema2 validation and opt-in migration while keeping schema1 ordinary operations compatible.
- [x] Connect pending capture and served metadata to existing collect/reconcile/report, preserving the lock and coherent replacement. Distinguish pre-replacement byte preservation from post-replacement unconfirmed outcomes resolved by actual-state readback.
- [x] Extend root/generated CLI regressions for replay, privacy, identity, overflow, all failed writer paths, pre/post-replacement interruption, actual-state reconciliation and deterministic concurrency.
- [x] Extend existing fresh and actual-update installed consumer checks; mirror the specification and document the bounded capability and retained obligations in CHANGELOG.md.
- [x] When the entire slice is ready, parent obtains independent exact-target clearance and runs declared focused/full checks in its own locked task environment, retaining all failures.
- [x] Parent accepts only the reviewed validated in-scope commit and performs normal lifecycle completion and managed publication; keep all deferred requirements and source stops retained.

## Validation Notes

- Read-only source inspection established existing mechanisms and missing CLI behavior; no defect reproduction, tests, authoring check/write, plan allocation, execution initialization or product edits were performed for this proposal.
- The parent selected Tier2 for persisted-format and actual-consumer changes while retaining ordinary risk/ambiguity and the single refresh-request invariant.
- No standing_continuation_authorization is inferred. Actual owner adoption choice does not grant source478 resumption or turn a blocked reviewer installation prompt into a source-review result.
- scripts/plan_validation_commands.py allows python3 tests/test-validation-tools.py with no arguments; the previously discussed class-selected invocation is not declared as a witness or authoritative command.
- The parent clarified the existing os.replace then directory-fsync boundary: errors after replacement cannot promise old bytes. Preserve every accepted ID/history, report uncertainty and read actual state; no rollback machinery, blind replay or automatic retry.
- Parent authoring subsequently checked the exact structured input sha256:e45237de6a5f5b4dd1f13bc43e9930f85db798efa66c33f30921bffc6ebf036a, reserved identifier480 under the shared lock and rendered this implementation plan in its task-bound authoring checkout. No product implementation or acceptance is claimed by authoring.
- The owner-selected independent-only adoption was published locally as f7724d0f92337ee31cf7fe46724dff101331915e after mandatory validation. The retained active source still refuses current-policy restoration; independent admission must verify its own explicit evidence, not clear or rewrite that refusal.
- Only the new source checkout moves Plan478 to its exact same-name backlog path with status changed to backlog. Its original managed checkout, original plan/index, execution, journal, pointer, registry, candidate, findings and unknown effects remain retained unchanged.
- Parent-direct implementation ran in its exact managed Plan480 checkout from published source 25cdc9cea15d863a5bcc3c4489df6ba652311d1e. Supported independent admission produced execution genesis sha256:f35a215d6724fa62e1d71818c3829b7b0a561e41749b9059e7187b4db17c3344, preserving the stopped source and cumulative known/unknown history; no legacy epoch or second controller was created.
- A separate Orca execution coordinator dispatched the actual native route and two fresh read-only product reviews in its original configured runtime. It had no tracked write scope; parent retained editing, receipt admission, validation, acceptance, commits and publication. The coordinator reported succeeded for that bounded runtime scope. Orca protected its reused terminal as user_owned/retained with reason user_takeover; it was not forcibly closed.
- Native round1 retained one Medium finding: updated consumers exercised only the pre-update state, not initialization of a second absent state. One recorded same-invariant correction adds that actual updated-CLI path without removing the existing migration/preservation checks. Round2 returned REVIEW-VERDICT: none for exact target sha256:4d43193e21f349f270dac3382ff15d21f131b8ed1f54f4fd89d02a06e6607587. Both actual receipts were admitted into the canonical reviewer registry; SDK advice and route evidence were not substituted for formal review.
- Parent focused validation passed in declared order through this task's locked environment: python3 tests/test-validation-tools.py passed 640 tests, then tests/copier-update.sh --require-copier exited 0. The actual fresh consumer and earliest-supported, oldest-supported and latest-stable updated consumers all completed; updated lanes exercised both preserved schema1 state and separate absent-state initialization.
- Both unchanged authoritative commands then passed in the same task environment: scripts/lint-project-workflow.sh exited 0 and tests/smoke.sh exited 0. Their actual combined stdout/stderr bytes, timestamps, statuses and digests are retained outside the repository under the execution directory and bound to this genesis and target.
- Product commit 53b4f79d1810b107c59a2eb9d4b63ea03351a204 contains exactly the reviewed eight-path product diff. The supported implementation_accepted event and committed completion gate passed. This authored lifecycle record remains provisional until the managed publication transaction verifies the exact final accepted commit, advances local dev and removes this task checkout/temporary branch; the external publication journal records those actual effects.
- Retained early diagnostic failures were not formal validation: an added case branch lost bounded fixture path provenance, the new disposable fresh-copy invocation initially omitted the existing local-task trust option, and two added EOF blank lines failed whitespace checking. Equivalent existing if guards, the established trusted-copy convention and blank-line removal addressed them without changing the validator or weakening assertions. All raw early captures remain retained. A bounded 36-test diagnostic had passed but has no local full raw capture; it is not a declared witness.
- After product acceptance, original source478 state/journal/plan/index bytes, device/inode and modes matched the preserved baseline, and the frozen 212114-byte candidate retained digest sha256:cba2bf824cf42c78db65ed789e9192daf89bad702d3620a81a300be9411206eb. Independent admission intentionally advanced the canonical pointer, retaining its former bytes; the original reviewer-registry prefix and identity remain, with two verified new admissions appended. Do not describe all six originals as byte-identical. No new Git diff measurement of the stopped original checkout is claimed.
- Source478 remains non-runnable with its old High/Medium findings and unidentified cyber_policy refusal outstanding. No refused operation was replayed, reconstructed or replaced. Issue23 live deployment/writing and Issue14/15 comparison prerequisites remain unmet; this feature grants no host/App/authentication, comparison inference, payment-setting change, push, PR, release or operational-controller adoption.
- Actual CLI smoke exercised root and installed wrappers, opt-in/history preservation, merged IDs, duplicate nonreplacement, coherent collection and historical served records. Full tests cover bounded/privacy/identity refusals, all writer replacement boundaries, actual interruption/readback and deterministic lock contention; no live-provider delivery or power-loss durability is claimed.
- A reviewed local-only template-feedback draft records the bounded fixture control-flow workaround under agent_select_local. Template revision and attribution remain unknown, no raw logs were copied, and no feedback record was persisted. Human effort, billed cost and workload reduction remain unobserved.
