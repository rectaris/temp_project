# Match native metadata responses to fresh typed request identities

status: in_progress
primary_invariant: Only a coherent response to the currently outstanding fresh native metadata request may establish the existing route; authenticated context, stable runtime/account fingerprints, authority and all retained caller obligations remain unchanged.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - task_worktrees
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual root/flat dispatch CLI probes at source56a069d accepted Boolean IDs and anticipated account success despite a later null account. Both reached only a disposable Bash-ELF peer and isolated Python synthetic exec; normal controls were not mocked or disabled.","kind":"existing_mechanism"}
  - {"evidence":"The selected installed Codex0.162.1 app-server generate-json-schema completed locally and defines RequestId as string or int64. Existing strict record parsing, bounded pipes, two route probes, Copier source inventory and early registration are reusable; no provider/account/model identity was inferred.","kind":"existing_mechanism"}
completion_conditions:
  - Each metadata request uses a fresh unpredictable string identity; mismatched or wrong-type responses, missing response IDs, stale or anticipated success and incoherent request/response envelopes cannot establish route success. Valid notifications remain supported.
  - The existing route return shape, authenticated environment, executable/account bindings, pre-inference recheck, no-model-turn contract, deadlines, output limits and cleanup remain intact. Changed account metadata refuses before synthetic inference.
  - Actual root and flat runner CLIs exercise normal and hostile metadata peers using only explicitly selected existing local ELF and isolated fixture Python; no real authentication, provider or model invocation is needed or claimed.
  - Fresh-current and disposable-updated projects execute the installed metadata consumer through actual Copier delivery and preserve pre-existing product, configuration, policy and plan history without post-install managed-code repair.
  - The unchanged native module source/generated inventory, root/template byte and mode parity, update-overlay registration and existing aggregate test-domain import remain valid under the installed alignment checker.
completion_witness_map:
  - {"condition_sha256":"sha256:543994fdec1fe52cf0fd988ed5863d5700dd7b55781ad98bd81a7a103912650b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:db26d9c869d46e2857d14e2fe9081fc7d25cdbbc782c49473f4c2f4773e5ef74","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:27b2f839733011639267d817ba019f3cf1726e4fd22f7ed541da0a29885d381d","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:36441b1290781ea3d4cda045670778963cf469775412fcfaa011c3507f9749bb","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:2547af89b0ba3ce5c3084835d6f00f6a2837cb46109cfc66014d689f27d70f42","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/native_review_execution.py
  - template/.project-agent-workflow/scripts/native_review_execution.py
  - tests/validation_tools/native_review_inputs.py
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/468-separate-noncredential-local-policy-children.md
  - docs/plan/checked/2026/10/16-31/467-check-github-publication-prerequisites-before-implementation.md
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/native_review_inputs.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - scripts/validate-changes.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - scripts/check-external-service-policy.py
  - docs/agent/external-services.yaml
  - copier.yml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Boolean・float・別のIDや、要求前に届いた古い成功を現在の応答として受理しない。正当な通知と通常のmetadata応答は維持し、実CLIと実子プロセスで確認する。
  - 認証に必要な元のcontext、runtime/account照合、直前の再確認、no-model-turn、出力・期限・終了処理を維持し、account変更時は実行へ進まない。
  - root・flat・新規生成・使い捨て更新の実consumerで応答照合が動き、既存の製品・設定・方針・計画履歴を保持する。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ea783a0a17cd427126e37e664039bd9f639dd71f8869abd9d9e29449a37b6593","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:c91d2193923baf15ba0b1cfd56fbbbd30bae0a3b55647860a02347dcabc8378c","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:88077318e9a84c9546e3c606085ee7d8c2adf031c9516700d8eef9dbe0126049","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: native metadataの応答を現在の要求と厳密に照合する。

## Decisions

- Use the published explicitly owner-approved pinned-control caller-maintenance procedure. Keep accepted467 execution/pointer/journal/reviewer registry/adoption pin, old failures/findings/counts and historical unknowns unchanged; no replacement ledger, controller, fabricated receipt or operational adoption.
- Completion is local managed publication only. No remote push, PR/Issue mutation, merge, payment, account/permission changes or other-project update. Preserve any actual prohibition or refusal for its operation; do not use a different backend/account/model or resend an unsettled effect.
- Keep request identity private to each RPC. Combine the existing counter with a new per-request cryptographic nonce and require exact string identity. A session-only nonce with a predictable suffix or input draining alone does not establish request freshness.
- Accept only coherent current-request results; separate valid ID-less method notifications and retain existing error/nonobject/duplicate-key rejection. Preserve the same returned route dictionary, every authenticated input, complete runtime/account digest and immediate recheck; add no new protocol controller or authorization condition.
- Extend the existing native review test domain with actual disposable CLI/pipe peers using an explicitly selected trusted existing Bash ELF and own isolated Python. Keep synthetic state and runtime evidence explicitly offline, not proof of native profile/provider/model execution. Do not add a compiler or real credentials as a validation dependency.
- Exercise actual fresh-current and disposable-update installation without copying managed code into installed targets afterward. Existing wildcard/inventory/early registration already covers this in-file test extension; inspect actual selection and retain uncovered paths rather than inventing another registry.
- This is one independent confirmed native-response invariant, not whole-audit completion. Git semantics, startup/source loading, remaining local children, CI explicit-run association, test producers and final pinned-closure integration remain required under the audit.
- Parent owns all writes, validation acceptance, independent exact-target review, commit/archive and managed publication in each own task environment. Candidate code runs only in declared offline fixtures before independent clearance; every unchanged focused and authoritative command remains mandatory.

## Tasks

- [ ] Update root and flat native metadata RPC matching together; keep per-request identity fresh, exact and internal, preserve valid notifications and all unchanged authenticated runtime/account, no-model-turn and cleanup contracts, and leave no old numeric matching path.
- [ ] Extend NativeReviewInputsTest with real offline subprocess and runner-CLI cases for valid/notification traffic, Boolean/float/coerced/mismatched IDs, early or stale success with later denial/null, contradictory frames, and changed account before invocation. Assert consumer-visible refusal and unchanged route binding, not helper-name or source-text pins.
- [ ] Reach the same consumer from actual fresh-current and disposable-updated Copier projects without managed target repairs, retaining product/configuration/policy/plan bytes and explicit synthetic-runtime provenance.
- [ ] Use existing inventories, parity, test registration and early selection; record any unsupported correspondence and keep formal commands unchanged. Update the source-evidenced audit and changelog with changed/unchanged callers and all remaining obligations.
- [ ] Obtain independent exact-final-diff clearance, run all focused and unchanged authoritative commands in this task own locked environment, commit accepted product, complete/archive and managed-publish, and observe the exact task checkout and temporary branch absent.

## Validation Notes

- Source baseline56a069df99cdc041749b978998c067836a938853 contains accepted local Plan468 product5340837346a983707610cc4548b967557d03945b. Its exact reviews/full checks/archive/local publication and task retirement are retained. No first-slice result is global caller clearance.
- Maintenance approval/policy9d896c503b5a7e74e82069c68b505ddef2970627 remains the applicable bounded procedure. Verbatim owner replies: 限定した保守手順を承認する; 許可を求めず自律的に進めて良い。 No new execution or adoption authority is inferred.
- Original accepted467 observations remain reviews43,requests49,corrections35,diagnosis3,reconstructions2 and unknown historical consumption. Record actual new source/review/command evidence separately without changing old records, treating unknown usage as zero, or claiming a generic helper was a named profile.
- Unnumbered feasibility and decision audit live in the bound native-response-authoring artifacts. Six established before CLI probes (root/flat valid,Boolean,anticipated-account) reached only local synthetic exec with exit0. The early incomplete prototypes and missing-root-entry diagnosis remain beside them, not overwritten as successful baselines.
- The first Python-ELF prototype did not reach metadata; later generic policy-refusal diagnostics were traced by read-only fixture inspection to an absent root-only checker. Neither SOURCE_REQUIRED nor installed generic config alone describes every root fixture prerequisite. Only new complete public offline fixtures were used; no actual provider rejection or source authorization change was observed.
- Read-only caller/test helpers returned source advice, no execution proof. Parent verifies source hashes, both real callsites and current early/inventory registrations. The extra template-runner counterpart was not enumerated in the first resolver input list, so its conclusions require parent source verification; do not infer missing native profile/model/confinement evidence.
- Pre-write parent semantic check separated the alignment checker enforced inventory/parity predicate from actual early-selector behavior. Early selection remains a required diagnostic task, not an alignment-command claim; full-audit N/U/history obligations remain explicit in decisions/audit rather than being misrepresented as runtime-test proof. Existing check reuses the same per-worktree/target reservation and replaces only its input digest.
