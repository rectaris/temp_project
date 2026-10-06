# Add owner-selected delegated cloud review mode

status: in_progress
primary_invariant: Only an explicitly owner-selected new cloud genesis may accept a complete fixed parent-acquired cloud result for its exact target; it grants no native authenticity, budget reset, stopped-run continuation or external authority.
task_types:
  - template_workflow
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
standing_continuation_authorization: 承認を求めず開発を進めて良い。
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"plan-execution-state.py centrally validates genesis, route, bounded review receipts, append-only locked reviewer registry, checkpoint claims and completion. Native callers use these shared gates; root and installed source are mirrored.","kind":"existing_mechanism"}
  - {"evidence":"The parent supplied actual public create threadId/turnId/admissionOutcome and paginated read threadId/latestTurn/items/nextCursor with per-item truncated flags. Fixed-turn structured results plus two complete parent captures can be checked offline without online provenance claims.","kind":"existing_mechanism"}
  - {"evidence":"The accepted nine-path scope adds no module, authentication key, collector, provider or host change. Existing execution-state, root lifecycle and Copier tests admit behavioral and mirror witnesses; lint and smoke remain authoritative.","kind":"mechanical_transformation"}
completion_conditions:
  - Only an owner-selected new genesis enables delegated_cloud; omitted mode and old schemas retain native behavior, and existing stopped ledgers cannot change mode or replenish budgets.
  - Strict bounded duplicate-key-rejecting intake binds the exact reserved request, task, turn, result, target, specs and preflight to parent create/read and immediate preaccept reread captures.
  - Fixed-turn intake rejects missing, conflicting, truncated, duplicate or incompletely paginated public results and never substitutes a newer turn or claims native/provider authenticity.
  - Reservations consume finite creation and review capacity before creation, survive failure, timeout and crash, and retain observed High/Medium reviews as blocking consumed results.
  - Cloud identity remains separately tagged through receipt, registry, checkpoint issuance/claim and completion; task/result reuse, implementation-task reuse and mode/owner mismatch refuse.
  - Exact-target parent validation captures, adversarial preflight, existing cumulative limits and latest-review acceptance gates remain required; failed validation or a changed target cannot grant acceptance.
  - Root and managed template policies describe the parent-acquisition trust boundary and non-guarantees, and all mirrored runtime/specification surfaces remain aligned.
completion_witness_map:
  - {"condition_sha256":"sha256:beadd0bed9653944cf1824fa0ba7e488607b0f07fde3cd9cb4861b8c262e006b","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:e7ef1b5f5b8ae92b3bc64d4244c3968691439e292dacef8b591755d0bc1cd5cf","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:4d61346222afcf4a5d6d8545bbb1fd10bb3dc9e562cef0dbc7a9519e0388ecc5","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:0df82d4b7754573d71c10f5abb87f089931c67d52ff05bec082a6e3cdc0b2f12","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:711be2fcc3c69a9978ad270ffb8316677043a696a8536da5a731fc3f233579c3","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:2bbb0eb2dcee5d30b2f0d9a2f8aa06397ec13ffb006b31117748e03e3578d2ea","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:2109ef3af3d527f5f2d2c4a44dc719b7faad554b7714cdb98b43daf0077c9068","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - AGENTS.md
  - template/.project-agent-workflow/AGENTS.md.jinja
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/manage-plan-worktrees.py
  - scripts/project_workflow/plan_authoring.py
  - scripts/plan_validation_commands.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The owner-selected new cloud genesis and all receipt/registry/checkpoint/completion entries enforce one immutable mode and owner binding while legacy native behavior stays valid.
  - Complete fixed public cloud results and preaccept rereads bind the exact review target and reserved request; malformed or conflicting acquisition evidence is refused without acceptance.
  - Finite precreation reservations, observed blocking reviews and exact-target actual validation preserve cumulative budgets, stops and one-use source identities across retries and handoffs.
  - The nine-path implementation and mirrored policies retain the explicit parent-acquisition trust boundary and existing validation commands; fixtures never claim service or native authenticity.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f06c6047c372f013401eb8e6c5c8dacd09b3273cf3b0d776cbb272697f170c9c","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:d3ca307752f44886ca8c3f2dd4685506ec0305c9e9661cdb72126a475bea2133","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:4d32e0762cdb72eae674d6168cfc26334e3e65a75245895d7bd9872ba0d203ed","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:59722d46ba98efc7c497c2641c5fd6c348f740b80310e47f81675e6371ca18f9","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - Use bounded parent-direct implementation in the exact task worktree. The owner separately approved introducing this mode under the new nine-path proposal; preserve plan439 adoption and all existing ledgers unchanged.
  - Bootstrap binds the new owner approval to this exact nine-path source/diff/target, one initial independent review and one bounded rereview, actual focused/authoritative results and parent adoption. Never describe this bootstrap as native gate success or self-authorize installation from fixtures.
  - After focused checks, freeze the exact target and patch hashes and return the review packet to the parent for its separate independent cloud review before authoritative validation, adoption, completion and local dev publication.
  - No paid real API/model inference, auth/OS/host change, VM, push, PR or release is authorized by this implementation. Future mode use still needs the existing owner authority, finite budgets and unchanged stops; 425-428 scopes are not implemented here.
checked_summary_ja: 親が取得した公開結果を結合する別のレビュー方式を追加する。

## Decisions

- Reuse the accepted nine-path design. Keep default native and old exact schemas unchanged; append separately tagged cloud genesis, capture, receipt and registry forms in the existing central state command.
- Trust the parent direct acquisition records and immediate preaccept reread. Validate internal consistency and exact bytes only; coherent fabrication by the parent is outside this boundary. Do not use signatures, source_verified flags or child reports as authentication.
- Capture every public read page from the initial cursor through null. Bind the parent-reserved exact turn and one explicitly structured review result. Require its fixed terminal status where the public response exposes it; reject unavailable status, contradictory results and newer-turn substitution.
- Reserve finite task creation and formal review capacity before the parent creates a cloud task. Retain failed reservations and observed High/Medium reviews separately; preserve existing cumulative epoch budgets and stopped histories.
- Keep cloud connector/task/turn/result identity separate from native reviewer-session digests, retain unknown inherited turns, native tool count, provider execution and monetary spend, and refuse task/result reuse or implementation-task identity.
- Keep actual parent command, target, exit status and output digest as validation evidence. Require exact-target preflight, no unresolved High/Medium and existing authoritative validation before acceptance.
- Mirror the approved policy/runtime surfaces and run the existing execution-state, root lifecycle and Copier focused witnesses; keep lint/smoke authoritative unchanged.

## Tasks

- [ ] Implement new-genesis owner selection and separately tagged bounded public capture/structured-result validation without changing native branches.
- [ ] Implement precreation reservations, retained failures, observed blocking reviews and mode-bound receipt/registry/checkpoint/completion enforcement.
- [ ] Add normal chains and the eight accepted adversarial groups to the existing execution-state tests, including actual entrypoint rejection and retained state after failure.
- [ ] Mirror policies/runtime, run focused witnesses, freeze exact review packet, obtain parent independent review, then perform unchanged authoritative validation and bootstrap adoption before local dev integration.

## Validation Notes

- The actual public response shapes were supplied by the parent on 2026-10-06; the 439 example is shape material only and is not this target review evidence. Parent captures cannot independently prove tool origin to a local validator.
- Decision audit and protocol derivation remain in /tmp; this active plan contains accepted bounded decisions only. The earlier /tmp-wide listing refusal is unrelated and no refused directory is used.
- Run the additional existing focused compatibility command tests/root-plan-lifecycle.sh before freezing the review target.
