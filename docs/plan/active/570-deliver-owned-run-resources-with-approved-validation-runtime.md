# Deliver owned run resources with the approved validation runtime

status: in_progress
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/569-deliver-owned-run-resources-with-real-manager-refusal.md
replan_contract: docs/plan/replanned/contracts/569-to-570-owned-run-resource-approved-validation-runtime.json
successor_plans:
  - docs/plan/active/570-deliver-owned-run-resources-with-approved-validation-runtime.md
integration_source_ids:
  - 569
inherited_acceptance_digests:
  - sha256:25258297525af42086f0ba1329d8fa930c45138d9d41935f1f7a5e0252372363
predecessor_plans:
  - docs/plan/checked/2026/11/01-15/568-preserve-refusal-behavior-without-diagnostic-pins.md
primary_invariant: An explicitly frozen per-run resource configuration is applied only to its new owned payload subtree before the approved sandbox exec and agrees with parent-collected kernel/source/interval/teardown evidence; unavailable or inconsistent control never becomes controlled success, while legacy defaults, retained histories and authority stay unchanged.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - harness_evaluation
  - template_workflow
  - read_only_delegation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing UID user-root cpu/memory/pids and systemd259.9 support one fresh owned service/retained leaf. One actual five-case probe0 showed CPU throttle8, 32MiB OOMkill1, pids4 EAGAIN and separate-session cleanup. Unit absent; parent/shared unchanged. Proof28c91b4adf6e0bf866178303b2399517fb68630c3b14a3eeb0148432b0102c05.","kind":"existing_mechanism"}
  - {"evidence":"A distinct actual join-before-exec probe0 entered its leaf, closed control/metadata FDs and execed real Bubblewrap: namespace0::/, only FD0/1/2, 8MiB allocation, memory.peak14458880, pids.peak3, final populated0 and absent unit. No model or repeated first cases. Proofcab42db5b4166629c5ff6c773e5859dae72e9c51df433ba816ab6594a1343f9a.","kind":"existing_mechanism"}
  - {"evidence":"Both existing evaluator Popen paths, Go parent observer, frozen environment rederivation and existing comparison environment axis/detail are mapped. Shared sibling loading, flat-template alignment and real Root/fresh/all-supported Copier consumers are reusable. Baseline024feef0567ec52b88e90ed0db03c9b9a0824d72; method proof7ff6d21f017642a9a2d6905acdd1fcd203e445ba3da4e7a4fd1eec79c7c224a2.","kind":"existing_mechanism"}
  - {"evidence":"Final source-grounded auditsha256:547679849d67534284b2ea7b5286a9c526ddba4b05a6a6267ab81155e41e0c9c fixes versioned opt-in, actual controller-code pin, data-only SDK API, join/FD/cleanup ownership, honest counter/elapsed limits and fifteen exact files. Kernel primary docs confirm fair-class quota, page rounding and temporary memory overshoot; these do not become false observations.","kind":"existing_mechanism"}
  - {"kind":"reproduced_defect","evidence":"Target4067 evaluator177/0 then full worker347/errors6 stopped at unchanged b8ed approved-CLI gate before backend.run. Native source-supported none receiptbad823565f6799fd99043ae5894d5d31cfb7a5a6644577c60361314d7528d48b and parent confirmed868dd7d3b87c7e0b0accfd6e9c15e4fd182cb9962bded0b78c605c9550cb036a bind exact failurea9a4; no resource defect or later assertions inferred."}
  - {"kind":"existing_mechanism","evidence":"Existing owner-selected private2.0.15 artifact is still available and hash-matches immutable fixture b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077. Read-only proof348015cdc9063baa40f07f06a631a3441787a9eee7ec155313b7850262ae05c7 executed nothing. Accepted538 decisions110-112 and539/540 already specify child-only approved-runtime selection."}
  - {"kind":"existing_mechanism","evidence":"All15 dirty product paths and full175950-byte4067b856f50d5f2a274c178c0dbb8fe02b79ee3057ad8e0509c9ac106807f54c candidate are preserved. Installed schema4 complete dirty promotion and actual worktree-local shared reservation admit one parent_direct successor; no product bytes enter reconstruction commit or publication."}
completion_conditions:
  - Schema2 freezes five strict integer limits, explicit uncontrolled I/O and actual controller source, deriving comparison environment identity from definition plus controller digest. Changed/malformed source/input rejects. Schema1 frozen shapes/uncontrolled defaults, old history and cold/warm_snapshot/balanced stay unchanged.
  - Both Codex/offline-Go apply/read back own CPU/memory/task limits before approved BWrap exec. Parent host membership, ancestry, counters/unavailable states, measured/resource windows and verified owned teardown bind each run. Verify rejects absent/contradictory evidence; existing comparison distinguishes actual conditions and intervals without controlled-latency claims.
  - Optional data-only Go limits and shared installed code enforce real kernel controls only on the new payload; parent/shared state stays intact and authority FDs close before exec. Timeout/exit kills own separate-session strays and removes unit/leaf. Invalid/unsupported control fails before provider work; cleanup failure cannot succeed. Real kernel, default and private-cache cases pass.
  - Full Copier tests exercise actual resource consumers on this supported host in Root, fresh and every supported update. Shared code is aligned/inventoried; project-owned code, policy, config, history and validation survive. Evaluator stays Root-only; generic comparator/authority, fixed cases, accounts/providers/models/payment and stopped history stay unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:76277a34fd19c4d02fd655fce49770fc89bf1274a8007fdfde12d1506ab4ac30","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:724fae4331f285557d18c6799dfd5cc26df116448751c3c97cd97f4561e1f9b5","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:ca3eb241d06bacf24dd3e5f09c356a3bfec2ecbbf012d29288aa737432598b1d","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:9c8c60050cfb3bde15166a624d1a7e0b5b22f5189ca1fdda16b84483a747e964","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/cgroup_resources.py
  - template/.project-agent-workflow/scripts/cgroup_resources.py
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - tests/test-agent-eval.py
  - tests/opencode_go_helpers.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_read_only.py
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/opencode_go_transport.py
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-sandboxed-plan-worker.py
  - docs/plan/checked/2026/11/01-15/566-retain-declared-use-across-case-id-renames.md
  - docs/plan/replanned/2026/11/01-15/567-apply-owned-run-resource-controls-and-observations.md
  - docs/plan/replanned/contracts/567-to-569-owned-run-resource-refusal-method.json
  - docs/plan/replanned/2026/11/01-15/569-deliver-owned-run-resources-with-real-manager-refusal.md
  - docs/plan/replanned/contracts/569-to-570-owned-run-resource-approved-validation-runtime.json
  - docs/plan/checked/2026/11/01-15/538-complete-frozen-warm-cache-with-approved-runtime.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 tests/test-sandboxed-plan-worker.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Deliver Issue44 resources and run/comparison integration in both runtimes: source-frozen opt-in, actual owned kernel control/evidence/teardown, strict verify and honest limits. Preserve defaults/cache/history, installed consumers and authority. Exact-target independent review and all focused/lint/smoke pass before accepted commit/local publication/retirement; no helper-only completion.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:25258297525af42086f0ba1329d8fa930c45138d9d41935f1f7a5e0252372363","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - Finish the complete original567/569 resource acceptance and all four original conditions. Preserve exact current3focused and2mandatory commands, all original and expanded cases, strict immutable approved runtime identity, and every source failure/unknown. An execution-environment prerequisite is not Issue completion.
  - Publish only the verified schema4 lifecycle transition with the complete unchanged15 candidate retained. Admit fresh successor parent_direct lineage and original native route/gate before any product operation; select the unchanged already-approved private b8ed2.0.15 bin only in declared validation children.
checked_summary_ja: 承認済みの実行物で、両runtimeのrun専用資源制御と観測を検証する

## Decisions

- Tier2 high-risk/low-ambiguity serial parent_direct, one owned-resource/evidence invariant, one acceptance, fifteen exact product paths. The demonstrated prerequisite is complete but not product completion. Preserve controller2b212a2ff731b0bae3eea870af819e6683b7043c, policycdb04a4c0de1edf012fea005de4cdfcfe7968426 necessity-1, original canonical reviewer registry, known110 corrections/15 diagnoses/202 formal reviews/8 reconstructions/225 requests, unknown historical consumption and all eight stopped obligations. No writable delegated worker, ledger reset or controller self-adoption.
- Keep schema1/default frozen shapes unchanged. New environment schema2 strictly admits the five integer resource_limits fields cpu_quota_us/cpu_period_us/memory_max_bytes/memory_swap_max_bytes/pids_max and explicit io_control uncontrolled; use actual cgroup readback, do not silently normalize mismatched kernel values. Bind actual shared-controller bytes and derive new resource environment comparison identity from definition plus controller digest, retaining real raw definition digest. Resolve is pure data/source reading, not a runtime/cgroup operation.
- Use only the existing enabled user root and a fresh unique transient service with Delegate cpu/memory/pids, DelegateSubgroup supervisor and finite trusted sleeper TTL; configure only its workload leaf. Check ownership/description/cgroup identity and held directory descriptors. Never move parent/existing processes or change shared controllers/limits/permissions. Required unsupported control refuses before evaluated/provider work.
- Add one generic shared resource module, identical Root/flat-template bytes, inventoried in Root static/compiled/generated and actual versioned update distribution with enforced alignment. Extend existing Go run with optional data-only resource_limits and use its existing parent observer; opt-out has no unit or extra FD/dependency effects. Root evaluator remains Root-only. Do not replace approved Bubblewrap/runtime, add arbitrary launcher hooks, use threaded preexec_fn, create a new backend/comparator or constrain version/verification probes.
- The new child self-joins before existing sandbox exec, confirms host membership/PID to parent, and closes control/metadata authority before exec. Record actual parent-observed settings, ancestor upper bounds, affinity/scheduler, counters or unavailable states, source and boundaries. Capture final empty subtree and remove only own leaf/exact unit; kill remaining separate-session descendants via owned cgroup.kill. Refusal, timeout and cleanup failure never become successful controlled evidence.
- Preserve Codex process_start_to_exit and Go backend_call_start_to_return; cgroup counters cover a different payload subtree interval. CPU quota is fair-scheduler bandwidth, memory peak may temporarily exceed max, pids counts threads and migration semantics differ from fork. I/O/cpuset exclusivity/provider or local-model/GPU/OS cache/parent relay/contention remain uncontrolled or unobserved; no full latency-isolation, provider truth, authentication or speed claim. Parent source-linked observations are local evidence, not an adversarial-operator OS signature.
- Root verify rederives every new resource/source link and refuses absent/contradictory control or unsafe teardown. Reuse existing environment axis and Root --evaluation-classes detail; compare configuration bounds/initial affinity without ephemeral unit IDs or dynamic usage counters, and do not accept different observed bounds as equal conditions. Generic report schema, adoption authority and unselected legacy outputs stay unchanged.
- Use meaningful behavior/boundary/error regressions and real kernel consumers, not wiring/copies/mock echoes. Preserve all existing local Codex/offline-Go, private warm/cache/default and actual Copier nondestructive update checks. Run the stated focused commands and unchanged root lint/smoke only in the own task locked environment and accept only genuine independent exact-target native clearance.
- Main owns interpretation, plan and integration, validation acceptance, exact reviewed product commit and canonical implementation acceptance. Publish the verified schema4 lifecycle-only transition with retained worktree first, then admit this promoted successor in a fresh parent-direct lineage and genuine native route before any product edit. Product tasks end with actual implementation acceptance; normal completion/archive/closing commit/local dev publication/checkout and branch retirement and exact-effect original Issue reflection remain mandatory parent closure, never future facts. No code push, account/provider/model/payment change or stopped-operation replay.
- This is the same whole original fifteen-path resource implementation and final integration, not a numbered environment-only repair, investigation, re-verification-only task, stopping record, source reset or helper delivery. All original acceptance/fourconditions/maps/product boundaries, exact five commands and broader full worker coverage remain unchanged.
- For every declared focused and authoritative command, prepend only the existing owner-selected private bin /home/rectaris/.local/state/project-agent-workflow/executions/issue-orca-development-20261030/approved-runtime-opencode-2.0.15-b8ed44e8/bin to that validation child PATH. Require its existing immutable b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077 identity and unchanged real-conformance2.0.15 assertions. This is reuse of the accepted538/539/540 selection method, not new runtime approval.
- Leave parent/global PATH, host installed bytes, native reviewer executable/account/profile/model/provider, all credential and payment boundaries unchanged. Do not install/download/upgrade or repin any executable, hide installed binaries to skip cases, reduce a suite, claim a later assertion from passing the first hash gate, or perform live-provider inference. Record actual child selection and outcomes without inventing missing history.
- Preserve the already implemented scoped absent DBUS plus absent XDG manager-unavailability fixture and all meaningful invalid-input/no-authorization/no-upstream/no-observer assertions. Source569 evaluator177/0 is observed; expanded worker347/errors6 and unexecuted later real-conformance assertions remain failed/unknown historical evidence, not rewritten by future passing checks.
- Promote the entire unchanged4067 candidate with the actual reserved successor, normal complete journal/lifecycle-only commit and retain-worktree publication. Do not reset, stash, delete, commit or apply product during reconstruction. Fresh successor ledger and original genuine native route/execution gate precede product work; failed source0c8360 remains terminal.
- Continue only under the exact original owner autonomous-development quotation and latest continuation instruction. Preserve all known/unknown cumulative consumption, canonical reviewer registry, all stopped obligations and current control/policy. Historical counts in inherited source decisions are historical observations, not new-operation ceilings or fresh budgets.

## Tasks

- [ ] Complete the schema4 full-dirty promotion and lifecycle-only journal publication, retaining original task worktree and full15 candidate; initialize the verified fresh parent_direct successor lineage with original registry/control/policy/history, genuine native route and execution gate before any product operation.
- [ ] Complete the whole inherited resource implementation and all four conditions across actual Codex/offline-Go consumers, source pinning, kernel/FD/cleanup/default/private-cache behavior, strict verify and existing comparison. Preserve the corrected unavailable-manager fixture and resolve only evidenced in-scope product findings without expanding authority or replacing the implementation with an environment helper.
- [ ] Use the already-approved private b8ed2.0.15 runtime only in each validation child. Run all unchanged focused commands, including every original36 and broader full-worker case, then actual Root/fresh/all-supported Copier consumers and preservation checks. Record failed prefixes and exact outcomes; a hash match alone proves no later runtime behavior.
- [ ] Obtain genuine final exact-target full-scope independent clearance and both unchanged locked authoritative witnesses. Commit only the exact accepted15 product paths and record real implementation_accepted. Mandatory parent closure then completes/archive/local publication/retirement and original Issue effects; none is a future fact.

## Validation Notes

- Original source567 acceptance and all four condition texts/digests/maps, fifteen product paths, ordered required specifications and exact current three focused/two authoritative commands are preserved. This successor adds only explicit already-approved validation-child runtime selection to the execution method; no user, safety, command authority or external-effect requirement is removed.
- Failed source569 genesis0c8360b3cf770d86ea7947ba78d2b75c66175eb32e36652bd0662f2a2e505324/target4067 passed177 evaluator tests; full worker347/errors6 stopped at the unchanged approved-CLI SHA check. Actual failurea9a4f091f84ade566a77796e544349eff8b5aeef7f148ff6f3601016673afcb9 and output423de8fa4452d9dfb2d38d86ceb70d3acfd331511317f9098143adef88915f11 remain retained. Third Copier and final-target mandatory checks were not run.
- Genuine fresh native diagnostic receiptbad823565f6799fd99043ae5894d5d31cfb7a5a6644577c60361314d7528d48b returned no product findings and independently supports source/selected-metadata cause; it explicitly did not read raw failure capture or execute CLI/tests. Parent directly read all six raw traces and confirmed868dd7d3b87c7e0b0accfd6e9c15e4fd182cb9962bded0b78c605c9550cb036a. This is bounded cause confirmation, not whole-feature clearing or proof of later version/authorization/transport/answer/tool/repository assertions.
- Existing classifier2176060a2101233d73b1264aade39b7149e9e306c06f3a460b0ff02fbf831abd derives replan_required/spec_drift because a zero-product-code environment fix has no separately admissible independent product-repair validation unit; treating the complete unaccepted feature as a repair would not be independent. It does not assert changed requirements/specification bytes/validation commands/authority or an authoritative-stage failure. Full audit947055f95020a00d79106c1baded31e74c959cad7b614b31b5799b5c4c2ad690 remains outside active plans.
- Current selected host file post-failure hashes589253d36810f21217edd51545cd435b328cdc3cf4f451fbe0cce6f88afcf5e1; this does not identify its bytes/version at each past call. Retained original private runtime hashesb8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077 by read-only proof348015cdc9063baa40f07f06a631a3441787a9eee7ec155313b7850262ae05c7; it was not executed/downloaded/installed for diagnosis. Existing owner-selected validation-only method is documented in checked538:110-112 and539/540.
- Preserve source291e/f1 repair stop, accepted56817349272ee00a761e95fd191a257b53956b6f8d3, source1de3693 fixture failure/diagnosis/replan and all prior contracts/archives, old failed intake/role-loss/unknown-absence evidence and cumulative known/unknown consumption. Source569 native none does not clear the feature; native account/profile/provider/model/controller and intake cap stay unchanged.
- Parent accidentally called lint-project-workflow.sh --plans-only during metadata admission; that unsupported flag was ignored and the process timed out after300s. It is not a passing or declared authoritative witness. Actual correct check-agent-completion.sh --plans-only passed before lifecycle-only publication96f2a7a286b15a2810218a772284dc44ec74914f. Private records8c9a221827cd732fccb7079f3d0e80c0feaaee79c6a7ab6b72275ac0d13ee433/254ad457b26e2f2f5960fd28889e2771347502868f6ccabc26ff9d22b21c655f preserve the timeout and withdraw one unverified artifact locator.
- ID570 is only the actual shared-lock reservation from input sha256:ad5d287a6187a0f0e9ea00b960ec25b8498970ddb8c12c8e2bc9fb66de2c2d27. Entire175950-byte4067 candidate remains private and unchanged through reconstruction; lifecycle publication is not product validation or acceptance.
- Owner continuation source is this conversation: 事前に決めていた作業が終了したとき、Issueのチェックボックスをつけ、残っているIssueの未実装機能から今後の開発方針を再整理し、自律的に次の作業目標を作り開発作業をせよ。 Latest instruction: 続きの作業をせよ. User-message timestamp is unavailable and not invented. Reuse of an existing exact approved artifact adds no external account/payment/inference, new host installation or code push authority.
- Before any v1.4.5 Copier migration directly read the entire references/orchestration.md guardian rule. Disposable actual updates must preserve project-owned code, policy, config, history and validation and refuse unsafe conflicts/rejection/deletion. No live downstream update, source authenticity, complete latency isolation, OS-global cache, actual provider/GPU observation, practical speedup or parent Issue completion is inferred.
