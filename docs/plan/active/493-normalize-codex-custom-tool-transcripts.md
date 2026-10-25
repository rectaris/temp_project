# Preserve written custom tool records and recognized call counts in the existing Codex importer

status: in_progress
primary_invariant: Existing Codex transcript import preserves supported written custom calls/results and recognized-call proxy counts alongside unchanged legacy records, bounded redaction, source custody, unknown usage and review/execution authority across root and delivered consumers.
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
  - {"evidence":"Actual root importer CLI on isolated synthetic legacy/custom/mixed inputs exited0 but counted1/0/1 calls for1/1/2 supplied calls; custom pairs became system_event. Probe1807f09873564384cadea47801c7988cd5d647a3cf933e1c804ac4ef57658401 preserves original inputs and does not execute recorded commands.","kind":"existing_mechanism"}
  - {"evidence":"The sole template importer already normalizes legacy calls/results through bounded redact, retains call_id metadata and derives proxy counts from normalized tool_call records. Root delegates to it; current hook-backed count37 was correct and is not the affected offline metric.","kind":"existing_mechanism"}
  - {"evidence":"Existing CodexTranscriptImportTest exercises actual CLI, unknown usage, overwrite and manifest verification. Existing Copier fresh/all-supported update cases and exclusive source inventory permit adding the importer consumer without a second runner; the missing importer inventory entry is confirmed.","kind":"existing_mechanism"}
completion_conditions:
  - Recognize response_item custom_tool_call/custom_tool_call_output as tool_call/tool_result. Preserve written name, optional namespace/result name, freeform input, call_id and result through existing bounded redaction, without parsing input into arguments or copying encrypted/internal metadata wholesale.
  - Count each supported legacy/custom call record once, never a result or execution success. Preserve legacy function-call/message bytes, normalized evidence digests, unknown usage/model/cost, redaction and no-overwrite/explicit-overwrite behavior. Never rewrite an original retained run to upgrade its history.
  - Root and actual fresh/all supported updated installed public CLIs preserve custom records/counts, legacy compatibility and project-owned product/policy/history/validation. Register only the existing importer in the update-source inventory and retain every existing admission and mandatory validation gate.
completion_witness_map:
  - {"condition_sha256":"sha256:e8441bd6435e25f07c6778d352d2277361927d7fb0e4b590ba94c7cbc22c3843","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:84b37ea8f49ab8b5cb820a635c7ec014b48a04f9aea16c49939da87758157f5a","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:0582784f81fa442b3966f54da8cc608cfb3de8a245cc1c5b9eb15b01b2378b73","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/import-codex-transcript.py
  - tests/hooks/logging.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/import-codex-transcript.py
  - template/.project-agent-workflow/scripts/agent_log_manifest.py
  - template/.project-agent-workflow/scripts/check-agent-log-manifest.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/hooks/support.py
  - tests/test-hooks.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/491-surface-governing-catalog-scope-references.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root/fresh/updated Codex import CLIs retain written custom calls/results and recognized-call proxy counts with legacy compatibility, bounded redaction and source custody. Never parse freeform input as arguments, expose encrypted/internal payloads, invent usage, rewrite retained logs or change schemas, review/execution authority or policy.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f753006380d363895195a9b9bacbb662502413314b44a0747ad7a8961efa2055","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Source491 actual commit45f61259e9e3f7660a05b009635283f1d186306f is locally published with branch/worktree absent; supported Issue17 checks and Issue35 completion/closure are read back. Fresh maintained view selects the next authorized requirement, with Source478 retained non-runnable.
  - Use checked authoring with current optional scope candidates and publish the active plan before product implementation. Its suggestions never require root-wrapper edits or automatic scope expansion. Keep one active serial plan and all normal authority/effect gates.
checked_summary_ja: 新形式のツール呼出しと結果を既存ログ取込みで保持する

## Decisions

- Tier1 with exactly one acceptance item and one normalized written-tool evidence invariant. Serial parent-direct necessity-1 retains accepted491 ancestry, all original stopped runs, observed/unknown consumption and the one canonical reviewer registry.
- Extend only response_item custom_tool_call/custom_tool_call_output in the sole existing template importer through the unchanged root wrapper. Use existing tool_call/tool_result schema and metadata, no new parser, collector, manifest schema, flag or execution/control engine.
- Keep custom input as a source-written freeform input field rather than parsed arguments; retain written name/call_id and optional namespace. Preserve optional custom result name only via bounded redact in metadata.tool_name; keep result content through the existing redactor. Never copy encrypted_content or wholesale internal passthrough; existing allowlisted turn/session identifiers remain unchanged.
- Count recognized call records, not result records, unique IDs, process success, actual reads or provider execution. Preserve legacy function-call/message bytes, unknown usage/model/cost, normalized source digest binding, redaction/truncation and no-overwrite/explicit-overwrite behavior. Never replay a retained original run to upgrade history.
- Declare both existing logging specifications, current hook regression file, actual fresh/update scenario and the one missing importer registration in the existing exclusive update-source inventory before editing. Current catalogs govern evaluation/security specs, not AGENT_LOGGING, so no catalog rewrite is needed.
- Add only consumer-visible mixed/association/privacy/custody regressions, not source-text, wiring or incidental-default tests. Exercise actual before/after root CLI and fresh/updated installed consumers; after smoke mirror documentation/changelog. Main owns final exact-target native clearing review, every original focused/full witness, exact commits, archive and managed publication/retirement.
- Local dev completion only. No push/PR/release/deployment, new runtime/provider/account/access/payment, controller adoption or Source478 retry/rephrase/reroute is authorized. Existing Orca coordinators remain advisory with empty write scopes and ended tabs closed; no unnecessary single-slice delegation.
- Repair observed logging correctness before the still-unadmitted quartile candidate; preserve that candidate and every separate Issue15 uncertainty/holdout/resource/baseline/live-backend/effectiveness requirement as unfinished.

## Tasks

- [ ] Extend the existing importer for custom written calls/results and accurate recognized-call counting without changing legacy or authority semantics.
- [ ] Add behavioral mixed/association/privacy/custody regressions and extend existing actual fresh/supported updated installed CLI scenarios with the missing source registration.
- [ ] Exercise actual changed public CLI normal/counterexample paths, then mirror existing logging specification and changelog.
- [ ] Obtain genuine exact-target independent clearing review and every unchanged focused/full witness before committing and accepting the exact product.
- [ ] Complete/archive, normally managed-publish and retire the task, update only supported Issue checks, then select/start the next reachable requirement.

## Validation Notes

- Unnumbered parent audit and actual offline CLI before evidence are outside plan records under issue15-custom-tool-transcript-20261025 and source491 retained evidence. Their observations are feasibility evidence, not implementation acceptance or causal productivity proof.
- The public protocol blob351f45c03c943fac9bc9d2f195a5b927fa844ba2 documents custom input/output shapes; it is not attestation of installed-source identity or all-version compatibility. Preserve as-written values and unsupported telemetry as unknown.
- Live hook-backed count37 was correct. This plan repairs standalone written-event projection/counting, not a claimed live-hook failure, real model/process execution proof, statistical uncertainty or whole-Issue completion.
- Parent checked exact input6b7a9327b2e4329d2f49f19326c73db9accb0b5633db752b4a2af96fa6ba08bf with the accepted optional scope diagnostic before lock-allocated creation; complete report67fa79210202e214a8986eec3c4417abb574bb41f114d610770918a9ab6e821e. The missing importer update registration is already inside this seven-path scope; the tentative reverse root wrapper is deliberately unchanged because it delegates to the sole template implementation. Unknown dynamic/executable correspondence remains unknown, not an editing obligation or proof of completeness.
- Existing early selection for the authoring-only plan/index changes returned only default diff checks and left both paths uncovered, with the original lint/smoke still required; reporta37c2498995df77732006c32b2eb784620e2dda691072423f369005744a09ee2. No diagnostic selection or single0.118550-second renderer self-timing establishes semantic coverage, saved time or feature acceptance.
- This authored plan and its index remain provisional in direct:issue15-codex-custom-transcript-authoring-20261025 until its own unchanged root validation, scoped commit and normal local publication retire that exact checkout/branch. Do not implement product paths or initialize a new product execution before those actual postconditions.
- Before any product execution, authoring capture01 retained lint exit1, outputbfe464acd9ca03c7f5c3a08a14e99421f4d32a0887573e01b4c1641d350ee0cf:665 cases with one failure in the actual-reference fixture positive path, because its copied active index named the new untracked493 plan but its git-ls-files overlay omitted that file. Smoke was not run. Parent recorded diagnosis_required84a5448b3b7f1b1f5e8d276062b23709a8a69d854fa02ecca4001930c3be6cc5 before any repair; no accepted/stopped product ledger was reopened.
- Fresh post-failure native read-only source evidence completed0 and independently confirmed that snapshot-membership prerequisite, final8fb718b0f21ba7e2f2912b82757a7fc7d30bcbc12f5147504c4aad1fc2f43eed, actual processfc9cdd56f12078ee83c47407452be550d7851cc8ec8d72f12fecbab3a412d135. Main verified all six completed source/metadata commands, original failed bytes and current membership. The helper did not read the raw failure or untracked plan; its answer is not a canonical product receipt, profile/provider execution attestation, turn-zero proof or authorization.
- Parent confirmationaacd523beb97e978576879eaf54300c4f0fd73e00f6bf1e3c310d6351424ab99 and bounded direct-authoring staging classificationd67bf3a6c693e97c1572471f30662a466a97792a3736a68358bf47c6a97a0c59 retained the old failure and same task custody. Only the existing own plan/index pair was staged, with no working-byte, requirement, product/test/parser/policy or authority change; proof401dae5da9a74f56f84fed569c1b0985e67eab64ea8acacae0a53c3b169b4c1c. The exact existing actual-CLI regression then passed1 case in2.240s, observation02b8919aa713a0914ca213e5ce87c9b210ec5249bda28c2db7f8252769efe3aa. No lifecycle-only numbered repair, new product execution, old-run continuation or counter reset was invented.
- Distinct authoring capture02 ran both unchanged commands from the beginning in this same task's own locked environment: scripts/lint-project-workflow.sh output449aee910a44e015e654106e84e14629a2f4eaf8bebdb82befc38d6046c02b86 and tests/smoke.sh output3ebfbf56a5eeb9b3c9588d2fd1de3543a2765dc9e6c890bc0130a5592bf7aeda, both exit0. Main verified ordered outputs, unchanged input/plan bytes and retained failed capture before admissione2f15aa23a4ea0916f238146dc215889b5a86cf2b123444c12bfd41a555f9e7c. These are authoring prerequisites only; scoped commit, managed publication/retirement and actual product493 admission remain outstanding until their real receipts.
