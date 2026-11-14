# Deliver owned run resources with real unavailable-manager validation

status: in_progress
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/567-apply-owned-run-resource-controls-and-observations.md
replan_contract: docs/plan/replanned/contracts/567-to-569-owned-run-resource-refusal-method.json
successor_plans:
  - docs/plan/active/569-deliver-owned-run-resources-with-real-manager-refusal.md
integration_source_ids:
  - 567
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
  - {"evidence":"Actual source3693 focused177/0 then SDK36/1 failed at helper1231. Fresh Medium receipt109808c425aad45ad3651575f4c67da21a17cb7ddaabebccd9b3b3613c6d0aa7 and confirmed diagnosis2da50979d60a046f65fac9b9180fb3099a0ed342e98e741e251167e11137a218 establish ineffective manager-unavailability injection; original requirements remain intact.","kind":"reproduced_defect"}
  - {"evidence":"One read-only DBUS-only query still reached active user root. A distinct bounded query with absent DBUS and XDG runtime paths exited1 and created neither path: proof0801728e6d9f61faa2aec4fd5ff7ae1d042a5bc8f5d01073a07fe7a1dc79c8e6. This establishes the corrected fixture method, not SDK side-effect absence or product completion.","kind":"bounded_prototype"}
  - {"evidence":"Installed schema4 can promote the complete sorted15 dirty paths unchanged to one parent_direct successor with live worktree-local reserved569. Full175664-byte candidate3693c9ee1103092fa714d1139d957f8d6609ab43fd0cc55bc712745a109ed3ac is retained; actual guards require lifecycle-only publication and fresh source authority.","kind":"existing_mechanism"}
  - {"evidence":"Existing allowlist accepts only the whole worker test script, not the old two-class selector. The full script imports both original SDK/readonly classes and calls unittest.main in one process. Preserve every original36 case plus broader checks without editing the guard; proof3ff086cf88e7f40c609ac75392a94e1be2bcea5054eb247188575ede5b6219d3.","kind":"mechanical_transformation"}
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
  - Prove the complete exact source567 acceptance and all four original completion conditions. Preserve both original SDK/readonly classes in the declared broader allowlisted full worker suite, both other focused commands and the exact unchanged authoritative commands; reconstruction is not checked completion.
  - Publish only the verified lifecycle transition with the complete unchanged dirty15 retained, then admit this parent_direct successor and a genuine native route before any product edit. Preserve all prior stops, known/unknown consumption, canonical registry and original control/policy.
checked_summary_ja: 実際のmanager拒否を含め、run専用の資源制御と観測を両runtimeへ接続する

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
- This is the whole source567 resource implementation and final integration, not a fixture-only helper, investigation, stopping record or execution-context reset. Preserve the exact source invariant, four conditions/maps, one acceptance/witness, fifteen paths and all original consumer coverage and exact2mandatory commands; use the broader allowlisted worker suite for both original SDK/readonly classes. The inherited admission counts remain historical observations, never new-operation ceilings under necessity-1.
- Correct the unavailable-manager test premise by scoping both DBUS_SESSION_BUS_ADDRESS and XDG_RUNTIME_DIR to the demonstrated nonexistent temporary paths. Retain every malformed-data case, BackendUnavailable expectation and zero authorization/upstream/observer assertions. Do not change production manager routing or source/control validation to satisfy a fixture, skip/delete meaningful cases, or substitute expected wording.
- Promote the complete fifteen-path3693 candidate unchanged through schema4 with one live reserved parent_direct successor. Do not reset, stash, delete, commit or apply product during reconstruction. Only journal-declared lifecycle bytes may enter the transition commit; actual normal retain-worktree publication and fresh ledger/native route precede all product edits. The inherited candidate and prior diagnoses are not current acceptance.
- Continue implementation under the owner’s exact autonomous-development directive and latest continuation instruction, preserving all original user and safety requirements. The contract records that quotation; it grants no controller self-adoption, account/provider/model/payment/permission change, old refused-operation resend, log trimming or code push.
- The unchanged lineage command guard rejected the source two-class selector before any transaction write. Replace only that validation method and its third condition witness with the existing allowlisted whole worker script, which includes both classes in one unittest process. Keep every original case/assertion, other focused commands and exact mandatory suite; do not bypass the guard by renaming the rejected command as smoke or authority.

## Tasks

- [ ] Complete the exact schema4 full-dirty promotion and lifecycle-only journal publication with the original task worktree retained; initialize the verified successor parent_direct lineage with all history/registry/control/policy and genuine native route/execution gate before any product edit.
- [ ] Correct the actual unavailable-manager fixture method using the demonstrated scoped absent DBUS and XDG paths, preserving all invalid-input and zero-side-effect assertions, original product/safety boundaries and the complete resource implementation; do not count the corrected fixture alone as Issue delivery.
- [ ] Prove all four inherited conditions through both actual runtime consumers, strict verification/comparison, real kernel/default/private-cache behavior and actual Root/fresh/all-supported Copier consumers; run every declared focused command including both original SDK/readonly classes inside the broader full worker suite, preserve failed prefixes/gates, and update existing usage/changelog only with measured behavior.
- [ ] Obtain genuine final exact-target full-scope independent clearance and all unchanged locked authoritative witnesses, commit only the accepted fifteen-path product and record real implementation_accepted with its SHA. Leave normal completion/archive/local publication/worktree and branch retirement and exact original Issue reflection to mandatory parent closure.

## Validation Notes

- Original source1de target3693 passed177 evaluator tests, then failed the selected SDK/readonly suite36/1 at the false unavailable-manager premise; third Copier and all authoritative commands were unrun. Failure d4d529fcd90a75024fb4e3f578cd9ac75a2f59a6bb8d8f72774cda852bcd91cc, fresh independent Medium109808c425aad45ad3651575f4c67da21a17cb7ddaabebccd9b3b3613c6d0aa7 and confirmed diagnosis2da50979d60a046f65fac9b9180fb3099a0ed342e98e741e251167e11137a218 remain retained, not clearing product evidence.
- Installed classification a0ecbd5ab6d931d9ce0d37f2176d8d80d11783b47f5ff32379bca9e8044d314f stopped source1de as replan_required/spec_drift because this candidate-only fixture/API cannot have independently accepted baseline repair validation. That category does not assert changed user requirements, required-spec bytes, authority, multiple invariants or an authoritative-stage failure. Full parent decision audit sha256:1caec88ed7a075ed840960c6575bf5ec2fdc27d81f78da961367d4cb0e0a6e9b stays outside active plans.
- One bounded read-only DBUS-only query still observed an active user manager. A separate absent-DBUS/absent-XDG query refused with exit1, proof0801728e6d9f61faa2aec4fd5ff7ae1d042a5bc8f5d01073a07fe7a1dc79c8e6. Systemd internal socket selection, old failed SDK return contents and later authorization/upstream/observer values remain unknown; no failed test was replayed and no manager unit/control/permission was modified by these causal queries.
- Owner source: the original user autonomous-development directive and latest continuation instruction in this conversation; user-message timestamp was not supplied. Exact continuation quotation persisted in the schema4 contract: 事前に決めていた作業が終了したとき、Issueのチェックボックスをつけ、残っているIssueの未実装機能から今後の開発方針を再整理し、自律的に次の作業目標を作り開発作業をせよ。 Latest instruction: 続きの作業をせよ. This authorizes continuation of the requested implementation through the existing preservation mechanism, not a requirement, budget, security or external-effect bypass.
- Original291e/f1 stop, checked repair568 accepted17349272ee00a761e95fd191a257b53956b6f8d3/closing8e80b39b0ea4763a6b2ed564671248e2dec6f91d and source activationa6233004f666aad2b37ef1825a3e98d4a12203a4 remain separate. Source1de inherited112 corrections/16 diagnoses/204 formal reviews/8 reconstructions/230 requests and observed its own2 requests/1 formal/1 diagnosis; retain all known/unknown consumption and eight old obligations, including the first diagnostic preparation failure. No historical zero or repetition ceiling is inferred.
- ID569 came only from the live worktree-local shared reservation input sha256:885559207988bd21b6b075b2f36d2933352f6241700a271a0243c50dd19e4782. The complete175664-byte3693 patch and original f1/Git object remain private preserved evidence. Promotion retains all fifteen dirty bytes; metadata is provisional until actual verified journal publication, which itself is not product validation or acceptance.
- Before any v1.4.5 Copier migration step, directly read the whole validation-witness migration guardian in references/orchestration.md; retain actual disposable update, conflict/rejection/deletion and project-owned behavior checks. No live downstream update, model/provider comparison, global cache control, practical speedup, full hardware isolation or public remote code publication is authorized or inferred.
- Initial private schema4 specification sha256:4cd6abe2cd37438b673c4237110c7f6926c019bf545372ceb698472af00f5302 was rejected before successor/archive/contract writes because the original two-class focused command is not allowlisted. Actual refusal f087cb7147ad978991962a5bce50dd3a087b9f6b5264c5d711130de38f0e70dd and zero-effect custody fa514895e91fc98e7590283efe792e32feb07a54010415f56a81aabaa60f776b remain retained. Supplement sha256:3ff086cf88e7f40c609ac75392a94e1be2bcea5054eb247188575ede5b6219d3 records the explicit broader method; all four condition texts/digests, original acceptance, other focused commands and exact authoritative commands remain intact. The full worker runner explicitly imports both source classes before unittest.main(), so the original36 cases are not silently removed or moved into separate processes.
