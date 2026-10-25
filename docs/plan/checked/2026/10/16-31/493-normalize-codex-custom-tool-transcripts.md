# Preserve written custom tool records and recognized call counts in the existing Codex importer

status: checked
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

- [x] Extend the existing importer for custom written calls/results and accurate recognized-call counting without changing legacy or authority semantics.
- [x] Add behavioral mixed/association/privacy/custody regressions and extend existing actual fresh/supported updated installed CLI scenarios with the missing source registration.
- [x] Exercise actual changed public CLI normal/counterexample paths, then mirror existing logging specification and changelog.
- [x] Obtain genuine exact-target independent clearing review and every unchanged focused/full witness before committing and accepting the exact product.
- [x] Complete/archive, normally managed-publish and retire the task, update only supported Issue checks, then select/start the next reachable requirement.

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
- Actual authoring commitdf4bf2c6fcd96464a95c20186774da0059c43f2d was normally published to local dev with its exact direct-task branch/checkout absent, receipt17b04e9662746cd4fa538e7c3a323fc837393d35d205fcd0a87be8b755762891. Canonical product genesis e432c52f78efdd3413137bea939ee23a58c39bbe1a23bfa16df1c0707a0c5e42 then admitted this published plan, source and primary invariantf5e433ee456c46fb2f0b0feea74328bccd97290d939db7ad6f3a9414ca399eab under the unchanged necessity policy, accepted491 ancestry and original reviewer registry. Known81 formal reviews,55 corrections,7 diagnoses,5 reconstructions and88 requests remain historical observations, with unknown consumption still explicit and no legacy epoch created.
- The genuine fresh product route completed0, observed inherited0 and one actual source-read command, and was collected then canonically admitted through the exact returned parent command; evidence6a39a5e0247290515f23b7bf24f60c72fc889cd6ccc7e1dc8fb4f0c9b01d265a. This route is not product review or validation, and neither named-profile nor provider-resolved execution is inferred.
- Actual same-input root CLI before/after observationc0a305587ff3ad1aee7a0a126306f9f7430772c8f7fb02811b98906498ba49c1 confirmed custom records retained, recognized calls0-to1 and mixed1-to2, byte-identical legacy projections, unchanged input/unknown-usage/redaction boundaries and synthetic no-overwrite/explicit replacement. No historical run, recorded command or model was executed by that smoke.
- Two consumer-visible regression selectors genuinely failed before implementation, stderr93057a44559130517d9bd43f8799a13a0c53a5f0208dde333e59141f0d994c99, then both passed unchanged in0.235s, stderrd70580f4b0032e7063414ac9ead85a886c950b11c4ef2f3e90b1595be6877e9b. They cover interleaved legacy/custom correlation, unsupported kinds, non-parsed freeform input, hook overlap without double-counting, privacy/truncation and lower-count explicit replacement of own synthetic retained data. These bounded diagnostics are neither declared full focused commands nor acceptance.
- The actual early selector identified eight existing checks for the seven product paths, report9b99475299aa149cc5e5a5796ba59d508d2e7b1392640c91f904e652abed5c95, while retaining uncovered correspondence and the original full lint/smoke. Importer language-server diagnostics reported OK; automatic counterpart checking, actual installed delivery and final exact-target review/focused/full acceptance remain outstanding.
- Initial exact-target native review completed0 with observed inherited0 and32 completed read-only source/metadata commands, all0; genuine receipt9a7d2fdee6a0cfa584b973dd2ca373e62ea930c84405d9348bf5e1dfb5bd187e retained two Medium findings for unbounded custom call_id metadata and tool-produced usage misattribution. Main admitted the actual returned parent command, event2114b30b85e5ac920bd322ceabff34cf6a6f5db3abf0165eddb018560bae8aa9, without accepting the product or inferring named-profile/provider-resolved execution.
- Actual root counterexamplec32b1798c07c3a971a16ddda270ae0eac55e99a4cde78543c497e5caa07147af reproduced both findings using only owned inert synthetic inputs. Parent audit6047d2ec32abbac0abc7f790f592413e6c447ac41bc9603471ad679163c372a9 retained the same seven paths, one acceptance item, safety/permission boundary and all validation commands; one same-genesis correction classifies the new record kinds before metadata usage extraction and applies existing bounded redact to their call_id, leaving legacy projections and genuine token_count handling unchanged.
- The reviewed-boundary regressions failed before with three failures across two methods, observation1865c159d6db364a69e28cc06737198dbac71917c6640a3d751866d0e5cc732b; those unchanged methods then passed in0.207s, observation18f69c96650a879dd5d5e538eaeccae1678d96e39cafc4a644c80ce2f0e76234. Actual identical-input root after evidencedbe3e0a8aef97d0dac9915b0dde6f7c60c40f2ba6eb5d83e59603a5a60108321 preserved bounded redacted call/result association and source/digest custody, rejected tool-body usage and retained separate genuine usage records.
- Actual raw-source API and unchanged strict manifest-checker smoke43d4e57e0e6a23acbb9aa0acef7e5154cc52b1b55820fef87ba2ef014e3206d9 passed, including a bounded call_id object; two earlier throwaway-helper setup failures remain explicit and are not product/validation failures. Original root smoke output76c02aa01fadb09f55ac6ec31df8179b215bd4c5a9bb8623484c597b6bfe6933 is byte-identical to the initial after output, and its legacy case is identical to the original before case; no historical run or recorded command was executed.
- Early capture01 retained the new temporary-fixture run_id/directory mismatch, reporte118e2afd4374af6ab499554fd5545bb3d72ffbfa96acc6dbf682d80d5e815a1; only that fixture directory was corrected, cause83586d9e02a82687dd5ca1a105957744d30248e0548db8688cd58ab785b35c2d. Fresh capture02 then passed eight selected diagnostics, reportee184f18cd1814bb51ddb7cee1b966a2ee43c704dad1c1712f2d28217c4bb7c4. After the reviewed correction, fresh capture03 again passed all eight, including automatic counterpart alignment and actual fresh/all supported installed updates with structured tool-body usage kept unobserved, report51b01941237f4b19e14bf86c022039a9b446cc309b6dffbfae4b4bd3b64863c7.
- Parent actual correction evidence37dde9021fc8abfc8fa03316f585f952ae4edb5780f190ddbae5cd989bd76201 closed the changed-target correction under the unchanged e432 genesis and boundary. Current product targetbd81349fcdcf8a873186e5aa5f1b3c502e9f875c021b3062cb90850f62ecad69 still requires a fresh exact-target independent clearing review, both original focused commands, lint/smoke, actual descendant commit/acceptance and managed publication/retirement. Early results are diagnostic-only with bounded child-output tails, not those formal captures.
- Fresh changed-target review completed0 and returned REVIEW-VERDICT:none, genuine receipt6f03d43f01c7a8671f0858ede8e33f90d3fb95d7e1cb2898f27b06c35d248ba4 and canonical eventa5ef913f64bf99a9fe2fbc1902d9fd2c4512965b3f907a5a8a759a69fb41d6c9. Main verified actual read-only source operations, current specification/target/packet binding, observed inherited0 and unique sessione5d59766da5c945ec2b0e2c6198c1645bcd7d94a51db41d2063a36e91b6f9f0d; canonical registry event_count83 preserves every prior admission.
- Original focused commands python3 tests/test-hooks.py and tests/copier-update.sh --require-copier both completed0 in order on the same e432 genesis and bd813 target in this task's own locked environment;248 hook tests passed. Complete raw outputsc9d93519ebf25cb4dadc12fc1b2c2470f72c27c760fac724db77b3cf55f4d014 andaf95661080852289675faa0d0a87bd624e95cba614ff8e56b9f0296271bcb32b were independently checksum-verified before canonical admission.
- Original authoritative scripts/lint-project-workflow.sh then tests/smoke.sh both completed0 on that same execution/target, full outputsfe80fcfd0b6072acd4ff54502abb8b9e25f414940d1bffadddb22ab5d0653288 and9afa7ee0e777dc105a5a6facd93495e24b6ec4e08d988e9e3b919f2720b65f44. Main verified command order, own environment, actual output bytes and canonical admission; no diagnostic selection substituted for either suite.
- Actual product commit35dae48cfb600061199c075f0a40d8559fa77af1 contains exactly the seven reviewed/validated product paths, with plan-lifecycle bytes excluded. Canonical implementation acceptance18cae5b6776c9bdeeedeea19205a5e4804afb03ee291a51301d1e96164ce6569 binds that actual descendant commit and bd813 target, with two observed formal reviews and one completed correction; known/unknown history and every original stopped source remain retained.
- Exact reviewed feedback input92f0037a6d5c002828769660e113461396ee46f51740214dd3ca184cd091bc4d passed check and draft only under agent_select_local; ignored draft is .agent-artifacts/template-feedback/custom-tool-metadata-and-usage-boundaries.json with template revision/attribution unknown. The reported decision:record is eligibility, not a saved tracked record; no record command, upstream write or duplicate policy was introduced.
- Final checked task markers and completion/archive metadata are unpublished transaction bookkeeping, not observations of later publication, checkout/branch removal, Issue synchronization or next-goal admission. Parent must obtain actual normal source-branch publication/retirement and evidence-scoped public Issue readback before reporting those effects; code push, release, operational adoption, full-Issue completion and productivity benefit remain unclaimed.
