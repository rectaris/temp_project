# Add owner-selected delegated cloud review mode

status: checked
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
checked_summary_ja: 親が取得した公開結果を結合する、所有者が選べるレビュー方式を追加した。

## Decisions

- Reuse the accepted nine-path design. Keep default native and old exact schemas unchanged; append separately tagged cloud genesis, capture, receipt and registry forms in the existing central state command.
- Trust the parent direct acquisition records and immediate preaccept reread. Validate internal consistency and exact bytes only; coherent fabrication by the parent is outside this boundary. Do not use signatures, source_verified flags or child reports as authentication.
- Capture every public read page from the initial cursor through null. Bind the parent-reserved exact turn and one explicitly structured review result. Require its fixed terminal status where the public response exposes it; reject unavailable status, contradictory results and newer-turn substitution.
- Reserve finite task creation and formal review capacity before the parent creates a cloud task. Retain failed reservations and observed High/Medium reviews separately; preserve existing cumulative epoch budgets and stopped histories.
- Keep cloud connector/task/turn/result identity separate from native reviewer-session digests, retain unknown inherited turns, native tool count, provider execution and monetary spend, and refuse task/result reuse or implementation-task identity.
- Keep actual parent command, target, exit status and output digest as validation evidence. Require exact-target preflight, no unresolved High/Medium and existing authoritative validation before acceptance.
- Mirror the approved policy/runtime surfaces and run the existing execution-state, root lifecycle and Copier focused witnesses; keep lint/smoke authoritative unchanged.

## Tasks

- [x] Implement new-genesis owner selection and separately tagged bounded public capture/structured-result validation without changing native branches.
- [x] Implement precreation reservations, retained failures, observed blocking reviews and mode-bound receipt/registry/checkpoint/completion enforcement.
- [x] Add normal chains and the eight accepted adversarial groups to the existing execution-state tests, including actual entrypoint rejection and retained state after failure.
- [x] Mirror policies/runtime, run focused witnesses, freeze exact review packet, obtain parent independent review, then perform unchanged authoritative validation and bootstrap adoption before local dev integration.

## Validation Notes

- The actual public response shapes were supplied by the parent on 2026-10-06; the 439 example is shape material only and is not this target review evidence. Parent captures cannot independently prove tool origin to a local validator.
- Decision audit and protocol derivation remain in /tmp; this active plan contains accepted bounded decisions only. The earlier /tmp-wide listing refusal is unrelated and no refused directory is used.
- Run the additional existing focused compatibility command tests/root-plan-lifecycle.sh before freezing the review target.

- Implemented only the nine declared product paths in accepted product commit e1aca30b3dfe0cd99973008fbeca66c48abeea8e; its full-index binary diff from 5dd830b15cb55204ada46fc07aefe576857a895a is sha256:673ec6a2382d5f5dbc04cd6c2a02dab1b1e13785d7c7d920f4015a96fe7c6b11, exactly the independently reviewed patch.
- Fixed review target is sha256:5e9edcc1f1456295e4b82a646a4751febba190052a1e4a59fd57f65a7ff7aa07; the frozen source/base, 15 policy/context inputs and bootstrap snapshots remain in /tmp/plan440-delegated-cloud-review-mode-finite-correction-20261006/.
- Parent focused validation passed: python3 tests/test-plan-execution-state.py (320 tests), python3 scripts/check-copier-template.py, python3 scripts/check-root-agent-policy.py, tests/root-plan-lifecycle.sh and git diff --check, using this task worktree's locked .venv.
- Preserve the earlier focused cloud fixture failure and nonexistent guessed lifecycle command exit 2 as unsuccessful history; the bounded fixture correction, complete 320-test pass and actual declared compatibility command are recorded separately in FOCUSED-RESULTS.json and TEST-FIXTURE-DIAGNOSIS.json.
- Initial independent review and bounded rereview found blocking defects; their exact reports and /tmp/plan440-bootstrap-exhaustion-analysis-20261006/STOP.json remain unchanged.
- The owner explicitly authorized one additional same-scope correction and one independent review through final tests and local dev integration after success; FINITE-EXCEPTION-AUTHORIZATION.json preserves the quoted question/answer, and DIRECT-USER-APPROVAL.json binds the later direct approval that resolved two retained patch approval denials.
- Third and final bootstrap review returned REVIEW-VERDICT: none, with High/Medium/Low each zero, for this exact target and patch; /tmp/plan440-independent-finite-review-20261006/REPORT.md and EVIDENCE.json retain the independent 37 cloud tests, 9 native tests, mirror checks, real receipt IO failure and three actual SIGKILL persistence-boundary probes.
- The trusted parent directly acquired the completed, error-free, untruncated review from thread 01a11043-0979-73f9-82c1-e3f1dd51c0b2, fixed turn 01a110b2-26ea-718f-8854-4ca3fce61ffb; local hashes establish byte consistency, not third-party source authentication.
- Actual unchanged authoritative scripts/lint-project-workflow.sh and tests/smoke.sh each passed once with exit 0 in this task worktree's activated locked .venv; the nine reviewed source hashes matched before and after both commands.
- /tmp/plan440-bootstrap-adoption-20261006/AUTHORITATIVE-RESULTS.json binds exact commands, exits, source hashes and log digests; lint log is sha256:4c1d61db83e5df0fc0d39f7452ad50deaf0e07a7306fdb80c26ab086fac46341 and smoke log is sha256:b8e83b82453efaf8dc770c109d0ca597009e298d6c5d47ec364d150d2bfb6c23.
- After those successes, the parent explicitly adopted this installation bootstrap in /tmp/plan440-bootstrap-adoption-20261006/BOOTSTRAP-ADOPTION.json (sha256:4e85f2fd41d4e80d5978d299ebc974f395de92fc60300d3e487f10759cfc5d43); the new validator and synthetic fixtures are not their own independent installation proof.
- Bootstrap consumed three total reviews under the finite owner exception, with zero remaining; no fourth review, native epoch, native gate success, budget reset, stopped-ledger continuation or old-ledger conversion is claimed.
- The cloud result is retained before registry admission and external publication; incomplete publication blocks subsequent operations, including crash reclassification and replacement by a later clear result. No automatic recovery endpoint is provided.
- Live acquisition authenticity, provider model/effort, native inheritance, internal tool completeness/RO/retries/spend, power-loss durability and complete cloud candidate/terminal-continuation execution remain unproven; coherent fabrication by the trusted parent is outside this boundary.
- Plans425-428 and deferred plan438 remain outside this implementation. The owner must select any future delegated_cloud genesis separately with finite budgets and exact parent acquisition; native remains the default.
- Prepared one ignored local template-feedback draft under .agent-artifacts/template-feedback/plan440-result-retention-before-publication.json; attribution and released template revision are unknown. No persistent feedback record was written under this product task.
- Main executor used no helper agent, changed no links, and performed no push, PR, release, real API inference, VM, authentication or OS/host setting change.
