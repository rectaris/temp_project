# Seed a disabled project-owned OpenCode Go backend configuration

status: checked
implementation_mode: parent_direct
standing_continuation_authorization: 4回目のレビューまでの続行を承認する
primary_invariant: Every installation starts with no capability enabled for the OpenCode Go backend, and a project-owned backend configuration is never replaced by a Copier update.
replan_sources:
  - docs/plan/active/397-isolate-read-only-opencode-go-helper.md
  - docs/plan/active/398-seed-opencode-go-helper-configuration.md
  - docs/plan/active/399-integrate-opencode-go-read-only-helper.md
replan_contract: docs/plan/replanned/contracts/397-target-read-only-capability-backends.json
successor_plans:
  - docs/plan/active/404-run-read-only-capabilities-through-opencode-go-backend.md
  - docs/plan/active/405-seed-disabled-opencode-go-backend-configuration.md
  - docs/plan/active/406-discover-read-only-capabilities-through-registry.md
inherited_acceptance_digests:
  - sha256:0f2aa0b08b8ce5b5075270f29fd79217bd0cfce1885217c44dac8f8953941adb
integration_source_ids:
  - 398
predecessor_plans:
  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md
task_types:
  - template_workflow
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"kind":"existing_mechanism","evidence":"ownership.yaml marks docs/agent/** seeded_project_owned, so a template/docs/agent/opencode-go.json.jinja seed is rendered on copy and preserved on update, as template-feedback.json already is."}
  - {"kind":"existing_mechanism","evidence":"Adding a Copier question to copier_inventory.py QUESTIONS would force edits to every answers fixture, the pairwise table, the smoke answer loop and the copier-update data list, so a seed without a question keeps the change bounded."}
completion_conditions:
  - docs/agent/opencode-go.json and its generated seed hold schema_version 1, an empty enabled_capabilities list, an explicit model map, the chat_completions protocol and bounded execution limits, store no credential, and are asserted by the template checker.
  - Capability resolution never selects the OpenCode Go backend for a capability absent from enabled_capabilities, and dispatch is refused when the model map lacks the requested model, the protocol is unsupported, or enabled_capabilities names a capability the registry does not map to the backend.
  - A real Copier update keeps a locally edited opencode-go.json byte-identical, and a fresh copy renders the disabled seed.
completion_witness_map:
  - {"condition_sha256":"sha256:6e9c8578689d097d88857139c87a7bea3a9a41ea3e70dc6d94788e559acfa63f","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:1f980f56541a260a22bf51bbb1946aa9f9175a62089467627ae1451dbec48011","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:b86bcdefa103c4b24e6e351b4bbe4f5f7ee1e49950b2cd2dbf00f26190eea08f","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - docs/agent/opencode-go.json
  - template/docs/agent/opencode-go.json.jinja
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/test-sandboxed-plan-worker.py
  - tests/opencode_go_helpers.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - template/.project-agent-workflow/ownership.yaml
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-copier-template.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Versioned Copier update sources include the new managed files and copy/update fixtures install them without replacing existing project-owned policy or configuration bytes.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0f2aa0b08b8ce5b5075270f29fd79217bd0cfce1885217c44dac8f8953941adb","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
checked_summary_ja: OpenCode Go の実装の設定を、どの能力も有効にしない状態で配布し、更新でプロジェクトの設定を上書きしない。

## Decisions

- Implement parent-direct and keep the parent orchestrator's final ownership.
- Treat opencode-go.json as backend-specific configuration that the Capability Registry references. The registry stays the routing source of truth; this file only enables registered implementations and supplies the model map, protocol and limits.
- Express enablement as an enabled_capabilities list of registry capability names, empty by default, instead of a provider mode switch, so a later writable capability needs no new field.
- Seed the configuration without a Copier question. The project owner enables a capability by editing the project-owned file; no installer, account or credential step is automated.
- Keep docs/agent/opencode-go.json in the root with no capability enabled as well; the root repository enables one only by an explicit local edit.

## Tasks

- [x] Before product edits, resolve every predecessor and integration gate to its checked archive or recorded evidence, prepare the parent-direct execution ledger with the reviewer registry, continuation registry, review-route check and adversarial preflight, and record the unchanged baseline behavior this plan must keep.
- [x] Add the root configuration and the generated seed, register the seed in GENERATED_REQUIRED and assert its content in the template checker.
- [x] Make OpenCodeGoBackend load the project-owned file by default and add the unenabled-capability, unknown-model, unsupported-protocol and unregistered-capability refusals.
- [x] Extend tests/fixtures/orchestration/copier-update-source-inventory.txt and tests/copier-update.sh so the versioned update source contains every managed file this plan adds, reading the whole v1.4.5 migration guardian rule in references/orchestration.md before running the update suite; do not weaken the fixture grammar.
- [x] Obtain independent review of the exact in-scope patch and its security cases through a fresh read-only reviewer whose first prompt carries the ReviewPacket marker, resolve findings within the existing budget, run the focused checks, then the unchanged authoritative suites once, and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Reconstructed on 2026-09-26 from plans 397 to 399 on the owner's instruction under Issue #14: the source plans added an OpenCode-specific helper command, skill and routing entry, while the owner now requires read-only delegation to request a capability through the Capability Registry and the WorkerBackend boundary, with OpenCode Go as one optional backend.
- Promoted on 2026-09-30 following the owner's implementation request in this conversation. The owner's verbatim standing continuation authorization is 「4回目のレビューまでの続行を承認する」; it permits only the existing eligible same-plan continuations through the fourth review, not diagnosis, repair, reconstruction or final owner acceptance.
- The predecessor resolves through the 404 → 388 → 389 reconstruction chain to checked plan 389. Checked plan 359 establishes the unchanged credential-isolation gate. Native Codex resolution and the approved-runtime, relay-only security boundary remain unchanged.
- Execution plan-405-20260930 stopped after authoritative scripts/lint-project-workflow.sh exited 1 on the protected standing_continuation_authorization projection; tests/smoke.sh was not reached. The three focused commands had passed on reviewed product target sha256:4c046a87558a62327de77d1d36d5c61abd8310f4d2599d47554b2e247d6045f4. One added-test module-isolation correction preceded the second clearing review.
- Bounded read-only reproduction confirmed the exact verifier failure; fresh independent diagnosis and separate classification receipts bound invariant sha256:abe8ce7fc85606d29dac521debd997d3ee19a9f5f651e160215d723dac6ce449 and unchanged requirements, safety, write scope, acceptance, validation authority and external effects. The external ledger is repair_required and must not reopen. Separate repair 392 must be checked before canonical activation and a fresh source run.
- The dirty product patch remains isolated in the plan405 task-bound worktree. Independent reviewer manifests are retained locally for codex-session-eeb833edd822a8cc, codex-session-9bfa3396ac45ea74, codex-session-528a29ebf92293ef and codex-session-c3b6834d97b3bf3c; raw transcripts and validation output remain outside the plan.
- Repair392 is checked at docs/plan/checked/2026/10/01-15/392-record-standing-authorization-at-reconstructed-plan-start.md and locally published in commit 26442326685fe6e3cec4b1584e93144ee7d40a00, after clearing its fourth independent review and passing its unchanged focused and authoritative suites. The owner's separate instruction 「392を実行して405を再開」 authorizes this source resumption.
- Canonical activation changes only deferred to in_progress and removes the exact fulfilled repair prerequisite. The leading owner quotation, all requirements, acceptance digests, safety conditions, scope, validation authority and external-effect authority remain unchanged. Initialize a fresh source ledger; never reopen plan-405-20260930. Retain its two prior formal reviews and the complete nine-path product patch; the next fresh source review is the third, within the owner's fourth-review bound.
- Fresh execution plan-405-resumed-20261001 binds canonical activation commit 8541ef54e3a8a3c81cb5140bfd6f5d83e39cef16 and the unchanged nine-path product target sha256:4c046a87558a62327de77d1d36d5c61abd8310f4d2599d47554b2e247d6045f4. The exact leading owner quotation was registered before formal review; the original stopped ledger and preserved product bytes remain unchanged.
- The fresh adversarial preflight passed 14 default-loading, configuration-refusal, native-resolution and signal-isolation tests. The actual run-read-only-worker.py CLI with the disabled root seed printed backend codex, native profile repo_explorer and process_started false.
- The third source formal review, runtime-proven fresh read-only codex-session-f78f95efebe611b7, cleared the complete exact patch with REVIEW-VERDICT: none. Its first turn carried the exact ReviewPacket, and observed hook evidence plus the receipt were admitted into the fresh parent-owned reviewer registry. No fourth source review or additional source correction was needed.
- All three unchanged focused commands passed once in the task worktree's locked environment: python3 tests/test-sandboxed-plan-worker.py (322 tests, including actual OpenCode 2.0.15 local-fixture conformance and bounded failure cases); python3 scripts/check-copier-template.py; tests/copier-update.sh --require-copier (real fresh copies and updates preserving customized project configuration bytes).
- Both unchanged authoritative commands passed once in the same task environment: scripts/lint-project-workflow.sh and tests/smoke.sh. No command, acceptance item, witness, fixture grammar, security boundary or external-effect authority was weakened.
- Parent completion and archive gates passed before any source HEAD or plan-byte mutation. The accepted nine-path product patch is isolated in commit 476245c; the lifecycle commit records completion and checked archival separately. Publication uses manage-plan-worktrees.py to update only local dev and remove the exact task worktree and branch, without a push.
- Generic automatic discovery remains outside this plan in 406. tests/test-sandboxed-plan-worker.py stays unchanged because its existing helper-class import already includes the new consumer-visible default-loading and refusal cases. Root and generated seeds contain no credential; real upstream Go inference was not attempted.
- Exact fresh receipts, manifests and captured validation output remain local under /home/rectaris/.local/state/project-agent-workflow/plan-405-resumed-20261001; raw transcripts and local feedback drafts remain untracked.
