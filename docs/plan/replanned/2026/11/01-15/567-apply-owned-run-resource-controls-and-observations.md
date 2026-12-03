# Apply frozen owned run resources through both runtimes and existing comparison

status: replanned
predecessor_plans:
  - docs/plan/checked/2026/11/01-15/568-preserve-refusal-behavior-without-diagnostic-pins.md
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
completion_conditions:
  - Schema2 freezes five strict integer limits, explicit uncontrolled I/O and actual controller source, deriving comparison environment identity from definition plus controller digest. Changed/malformed source/input rejects. Schema1 frozen shapes/uncontrolled defaults, old history and cold/warm_snapshot/balanced stay unchanged.
  - Both Codex/offline-Go apply/read back own CPU/memory/task limits before approved BWrap exec. Parent host membership, ancestry, counters/unavailable states, measured/resource windows and verified owned teardown bind each run. Verify rejects absent/contradictory evidence; existing comparison distinguishes actual conditions and intervals without controlled-latency claims.
  - Optional data-only Go limits and shared installed code enforce real kernel controls only on the new payload; parent/shared state stays intact and authority FDs close before exec. Timeout/exit kills own separate-session strays and removes unit/leaf. Invalid/unsupported control fails before provider work; cleanup failure cannot succeed. Real kernel, default and private-cache cases pass.
  - Full Copier tests exercise actual resource consumers on this supported host in Root, fresh and every supported update. Shared code is aligned/inventoried; project-owned code, policy, config, history and validation survive. Evaluator stays Root-only; generic comparator/authority, fixed cases, accounts/providers/models/payment and stopped history stay unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:76277a34fd19c4d02fd655fce49770fc89bf1274a8007fdfde12d1506ab4ac30","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:724fae4331f285557d18c6799dfd5cc26df116448751c3c97cd97f4561e1f9b5","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:ca3eb241d06bacf24dd3e5f09c356a3bfec2ecbbf012d29288aa737432598b1d","witness":"python3 tests/test-sandboxed-plan-worker.py OpenCodeGoSandboxTests ReadOnlyLayoutTests"}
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
  - python3 tests/test-sandboxed-plan-worker.py OpenCodeGoSandboxTests ReadOnlyLayoutTests
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Deliver Issue44 resources and run/comparison integration in both runtimes: source-frozen opt-in, actual owned kernel control/evidence/teardown, strict verify and honest limits. Preserve defaults/cache/history, installed consumers and authority. Exact-target independent review and all focused/lint/smoke pass before accepted commit/local publication/retirement; no helper-only completion.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:25258297525af42086f0ba1329d8fa930c45138d9d41935f1f7a5e0252372363","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/567-apply-owned-run-resource-controls-and-observations.md
replan_contract: docs/plan/replanned/contracts/567-to-569-owned-run-resource-refusal-method.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/569-deliver-owned-run-resources-with-real-manager-refusal.md
inherited_acceptance_digests:
  - sha256:25258297525af42086f0ba1329d8fa930c45138d9d41935f1f7a5e0252372363
checked_summary_ja: run専用の資源制限と実観測を両runtimeと既存比較へ接続する

## Decisions

- Tier2 high-risk/low-ambiguity serial parent_direct, one owned-resource/evidence invariant, one acceptance, fifteen exact product paths. The demonstrated prerequisite is complete but not product completion. Preserve controller2b212a2ff731b0bae3eea870af819e6683b7043c, policycdb04a4c0de1edf012fea005de4cdfcfe7968426 necessity-1, original canonical reviewer registry, known110 corrections/15 diagnoses/202 formal reviews/8 reconstructions/225 requests, unknown historical consumption and all eight stopped obligations. No writable delegated worker, ledger reset or controller self-adoption.
- Keep schema1/default frozen shapes unchanged. New environment schema2 strictly admits the five integer resource_limits fields cpu_quota_us/cpu_period_us/memory_max_bytes/memory_swap_max_bytes/pids_max and explicit io_control uncontrolled; use actual cgroup readback, do not silently normalize mismatched kernel values. Bind actual shared-controller bytes and derive new resource environment comparison identity from definition plus controller digest, retaining real raw definition digest. Resolve is pure data/source reading, not a runtime/cgroup operation.
- Use only the existing enabled user root and a fresh unique transient service with Delegate cpu/memory/pids, DelegateSubgroup supervisor and finite trusted sleeper TTL; configure only its workload leaf. Check ownership/description/cgroup identity and held directory descriptors. Never move parent/existing processes or change shared controllers/limits/permissions. Required unsupported control refuses before evaluated/provider work.
- Add one generic shared resource module, identical Root/flat-template bytes, inventoried in Root static/compiled/generated and actual versioned update distribution with enforced alignment. Extend existing Go run with optional data-only resource_limits and use its existing parent observer; opt-out has no unit or extra FD/dependency effects. Root evaluator remains Root-only. Do not replace approved Bubblewrap/runtime, add arbitrary launcher hooks, use threaded preexec_fn, create a new backend/comparator or constrain version/verification probes.
- The new child self-joins before existing sandbox exec, confirms host membership/PID to parent, and closes control/metadata authority before exec. Record actual parent-observed settings, ancestor upper bounds, affinity/scheduler, counters or unavailable states, source and boundaries. Capture final empty subtree and remove only own leaf/exact unit; kill remaining separate-session descendants via owned cgroup.kill. Refusal, timeout and cleanup failure never become successful controlled evidence.
- Preserve Codex process_start_to_exit and Go backend_call_start_to_return; cgroup counters cover a different payload subtree interval. CPU quota is fair-scheduler bandwidth, memory peak may temporarily exceed max, pids counts threads and migration semantics differ from fork. I/O/cpuset exclusivity/provider or local-model/GPU/OS cache/parent relay/contention remain uncontrolled or unobserved; no full latency-isolation, provider truth, authentication or speed claim. Parent source-linked observations are local evidence, not an adversarial-operator OS signature.
- Root verify rederives every new resource/source link and refuses absent/contradictory control or unsafe teardown. Reuse existing environment axis and Root --evaluation-classes detail; compare configuration bounds/initial affinity without ephemeral unit IDs or dynamic usage counters, and do not accept different observed bounds as equal conditions. Generic report schema, adoption authority and unselected legacy outputs stay unchanged.
- Use meaningful behavior/boundary/error regressions and real kernel consumers, not wiring/copies/mock echoes. Preserve all existing local Codex/offline-Go, private warm/cache/default and actual Copier nondestructive update checks. Run the stated focused commands and unchanged root lint/smoke only in the own task locked environment and accept only genuine independent exact-target native clearance.
- Main owns interpretation, plan and integration, validation acceptance, exact reviewed product commit and canonical implementation acceptance. Publish/retire the separate authoring task first, then prepare implementation checkout and native route/genesis before product writes. Product tasks end with actual implementation acceptance; normal completion/archive/closing commit/local dev publication/checkout and branch retirement and exact-effect original Issue reflection remain mandatory parent closure, never future facts. No code push, account/provider/model/payment change or stopped-operation replay.

## Tasks

- [ ] Publish the checked authoring plan/index and retire that exact direct task; prepare this plan implementation checkout and restore original adopted history, registry, route and parent execution authority before product writes.
- [ ] Implement and mirror the complete owned cgroup module, strict source-bound opt-in environment and optional Go API, both actual Popen integrations and parent observations, preserving defaults and every safety boundary; do not count the helper alone as Issue delivery.
- [ ] Connect strict new records through existing verification/environment comparison and evaluation-class detail, add meaningful actual-kernel/runtime/installed consumers and preserve non-destructive inventories, then prove local smoke and update existing usage/changelog without live providers or false performance claims.
- [ ] Obtain genuine exact-target independent review, run every declared focused and unchanged locked lint/smoke witness, commit only accepted scoped product and record actual implementation_accepted with its real SHA; leave normal lifecycle/publication and exact original Issue reflection to mandatory parent closure.

## Validation Notes

- Decision auditsha256:547679849d67534284b2ea7b5286a9c526ddba4b05a6a6267ab81155e41e0c9c and actual method receipt7ff6d21f017642a9a2d6905acdd1fcd203e445ba3da4e7a4fd1eec79c7c224a2 are private parent evidence, not new numbered feasibility work or product completion. CPU/memory/pids and distinct join/exec tests each ran once before this implementation plan.
- Shared program/source/control readback and parent membership/descriptor boundaries are premises to re-prove through the implemented module and both consumers. Counter unavailability is explicit, metric peaks are not silently capped, sandbox namespace membership is not host membership, and resource window is not the full parent measured interval.
- Ruff references provider already returned unsupported -32601 and was reported; do not rerun it to reconfirm. Existing actual callers, loaders, record and environment-digest projections are mapped by bounded literal references. All new required consumers and exact root/template/distribution files are included before admission.
- This plan changes no original Issue15/44 requirement and does not assert live provider/model access, practical performance, full resource exclusivity or complete global cache control. Only fresh acceptance against the original entire Issue after actual product publication can justify checkbox/closure changes.
- First actual focused attempt exited1 with177 tests and2 stale-diagnostic assertion failures; output SHA ba59441ab9b9f241fbca9fe2a4e5d0c5f992e4450966de8a0e29d1b01c3cbf93. Fresh native Medium receipt abd69ad5c0515c6a1a20062fba228094ec992e851b8e7dca698fe743fbe3b154 was formally admitted before parent cause confirmation and independent repair classification. No failing check was rerun.
- The original run remains stopped as repair_required; its complete175664-byte candidate SHA f1bc2456b2b1c4180d781cd8ca955b050290c1923008442bdcf5cf5e078defe7 and all failures/findings/history are retained. Separate Plan568 must be checked before supported fresh source resumption. No-artifact assertions were not reached in the failed calls. Preserve this plan's entire acceptance, all15 paths, original3focused and2mandatory commands; auxiliary repair is not Issue44 completion.
- Actual independent repair568 product17349272ee00a761e95fd191a257b53956b6f8d3 was canonically accepted after complete focused173/0, genuine exact-target native none receipt c4431e7ef26ea59652d022331c49c1dbf4b7ac287b72ceb5d3182fb01bbfddbd and both unchanged own-task lint/smoke0. Its normal checked path is docs/plan/checked/2026/11/01-15/568-preserve-refusal-behavior-without-diagnostic-pins.md; closing8e80b39b0ea4763a6b2ed564671248e2dec6f91d was actually published to local dev and its exact worktree/temporary branch retired. Observation sha256:4ed1f6c6863372b5112aeb83770de276409ad53f98cdb5bb094db0d8a47a376d binds those effects; no push or Issue effect occurred.
- This parent-owned lifecycle activation changes only the status, resolved added repair prerequisite, deferral field, appended observations and active-index row. Every original product requirement, protected manifest, primary invariant, acceptance/witness, task wording/checkbox, decision and existing validation note remains unchanged. The original stopped source state/journal and entire175664-byte f1 candidate were independently checked unchanged before this metadata edit; no source product was applied or validated here.
- Publish and retire this separate metadata task before implementation starts. Resume only through a fresh installed checked_repair_resume lineage using the retained canonical registry, original adopted control/policy and genuine native route/execution gate; never reopen the old repair_required run or reset findings/known/unknown consumption. Only then integrate the preserved original candidate with the accepted repair and re-prove all original3focused+2mandatory witnesses, final exact-target source clearance, actual acceptance and normal publication/retirement before original Issue44/15 reflection. Repair173/0 and metadata checks are not resource delivery or proof of artifact absence in the original failing calls.
