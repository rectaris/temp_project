# Complete frozen warm-cache execution with approved runtime

status: in_progress
implementation_mode: parent_direct
primary_invariant: Every opt-in warm evaluation starts its XDG cache from the same explicitly pinned bounded eval-local input bytes in a fresh private writable copy, never host or previous-run state; preserve credentials, immutable sources, cold frozen bytes/defaults, verifier provenance, once-only behavior, original validation and all historical and external-effect boundaries.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"kind":"bounded_prototype","evidence":"Source537 actual CLI Codex/offline Go warm resolve/run/verify/compare, source drift refusal, same-time cold bytes, real fresh/versioned-updated installed consumer and full144 evaluator tests passed. Six no-seed conformance errors occur at the unchanged executable approval guard, not cache handling; product remains unaccepted and Low400/512 remains."}
  - {"kind":"bounded_prototype","evidence":"Owner selected private approved-runtime acquisition and a requirement-preserving successor. Official fixed2.0.15 npm archive matched its SRI; the200955360-byte executable exactly matches fixture-approved b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077. Private receipt sha256:e82d47e7e6a589be049f1aa2c50a5ef80348a6f9ac6cf3a2e9e3c4e071450e2e records no execution or host changes."}
  - {"evidence":"read_fixture_tree and fixture_tree_manifest already acquire bounded no-follow eval-local regular files and canonical content identity. Existing environment JSON byte digests cover an explicit snapshot digest, preserving comparison/configuration binding without a new hash contract.","kind":"existing_mechanism"}
  - {"evidence":"Codex already has per-run scratch XDG_CACHE_HOME. Go run/sandbox_argv uses fresh private tmpfs but has no seed API; add an optional parent-bytes input and one isolated copy there, mirrored in the installed backend. Do not claim enum-only support.","kind":"existing_mechanism"}
  - {"evidence":"Actual current resolve accepted cold with8 balanced cells and refused warm_snapshot before output. Real Bubblewrap independently changed two fresh writable copies starting from fixed-start; original digest stayed unchanged and auth was absent. No model, relay or V2 runtime API ran.","kind":"bounded_prototype"}
  - {"evidence":"Complete evaluator and sandbox suites exercise real Bubblewrap, fake Codex, private fake V2 API and loopback relay; Copier covers fresh and supported updates. Prospective control closure was directly read and excludes the declared evaluator/backend paths; leave all control paths unchanged.","kind":"existing_mechanism"}
completion_conditions:
  - Resolve freezes explicit bounded eval-local cache files only for warm_snapshot, verifies the declared canonical manifest SHA-256, and rejects invalid/private paths, identity drift or bounds before runtime/runs; the same-time three cold frozen records retain all bytes.
  - Actual Codex and offline Go runs each observe the same initial seed, isolate their writes from source and other runs, retain fresh credential/config/state boundaries, record the initial frozen cache descriptor and complete valid independent verify/compare with once-only/error/teardown behavior preserved.
  - Root and installed Go backend support an opt-in bounded parent-byte seed with a fresh writable XDG copy per request, reject invalid inputs before runtime acquisition, never inherit host state or expose the relay credential, and leave existing no-seed behavior unchanged.
  - Real fresh and versioned-updated Copier consumers exercise the optional cache through the installed backend, observing identical initial bytes and separate writes with source/product data preserved, rather than only checking copied files or function signatures.
  - The unchanged real Copier suite passes fresh and every supported update path while preserving project-owned product code, policy, plan history and validation and receiving aligned backend tooling; no update gate or preservation condition is weakened.
completion_witness_map:
  - {"condition_sha256":"sha256:562af337d5000c90a43e4522414f6319f6ac673c61faac7ac4c2430943bc9cc6","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:ac16c05151665903d0946e900c50816129b37053e84be34d06b5a710d6e062ac","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:94b93aaab54e416ded450d32e64e4c89c98f55e6ce118f084dc8d52dea3d4b16","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:cfba6de123e177de96e6700981d75b7d91f8a2e3894b429df5d7800d10cbc2c0","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:b62c8eac57c92fbc862338ffb41f98064aaf53160e45281c6e2a6cfc51ab3f49","witness":"tests/copier-update.sh"}
write_scope:
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/project_workflow/opencode_go_backend.py
  - template/.project-agent-workflow/scripts/opencode_go_backend.py
  - tests/test-agent-eval.py
  - tests/opencode_go_helpers.py
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
replan_sources:
  - docs/plan/active/537-run-evaluations-from-frozen-warm-cache-snapshots.md
replan_contract: docs/plan/replanned/contracts/537-complete-frozen-warm-cache-with-approved-runtime.json
successor_plans:
  - docs/plan/active/538-complete-frozen-warm-cache-with-approved-runtime.md
integration_source_ids:
  - 537
inherited_acceptance_digests:
  - sha256:0b6a87db37666510e8d78fcc69cf9be87b768226b060f47b60cf693774ec258a
  - sha256:5b62a7c16c9f50e4fc252caf040d30ca136573e0a16e5aac40115d48a8a60984
integration_gates:
  - Satisfy every original537 acceptance item and all five completion conditions with their unchanged focused witnesses and the full unchanged authoritative suite.
  - Clear the retained Low400/512 finding through actual400/401-byte consumer behavior, and keep source537 replan_required/replanned plus all failed and unexecuted validation evidence distinct.
  - Retain source478 refusal/non-runnable findings,521 diagnosis,534 replanned, all eight obligations and cumulative/unknown consumption; fixed-runtime selection does not grant live provider, payment, endpoint, account, control-adoption or remote-push authority.
context_files:
  - docs/plan/replanned/2026/11/01-15/537-run-evaluations-from-frozen-warm-cache-snapshots.md
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/agent-eval.py
  - scripts/project_workflow/worker_backends.py
  - tests/test-sandboxed-plan-worker.py
  - tests/copier-update.sh
  - docs/plan/checked/2026/11/01-15/536-reject-unverifiable-validation-executables-before-evaluation.md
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
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 tests/test-sandboxed-plan-worker.py
  - tests/copier-update.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete opt-in frozen warm_snapshot resolve/run/verify/compare for Codex and offline Go, with pinned bounded eval-local initial bytes, per-run write isolation, honest initial-input records and refusal of drift; preserve cold frozen bytes/defaults, strict provenance, once-only semantics, frozen benchmarks and original authority.
  - Complete and align the optional Go backend initial-cache API in root/template, exercising fresh independent writable copies and invalid-input refusal without host cache/auth/state inheritance, credential exposure, policy weakening, new live-provider effects or changes to adopted controls.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0b6a87db37666510e8d78fcc69cf9be87b768226b060f47b60cf693774ec258a","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:5b62a7c16c9f50e4fc252caf040d30ca136573e0a16e5aac40115d48a8a60984","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
checked_summary_ja: 承認済みruntimeで固定キャッシュ評価を完成する

## Decisions

- Use opt-in cache_policy warm_snapshot with a cache_snapshot object containing exactly path and digest; path is under evals/cache-snapshots and digest is the existing sorted fixture_tree_manifest canonical SHA-256. Cold admits no new cache field and preserves existing three frozen record bytes at the same freeze time.
- Reuse bounded tree acquisition and shared private-path syntax/denials. Admit at most64 regular files, at most1MiB each and8MiB total, with existing tree entry/depth/path limits. Reject links, special/empty trees, conflicting paths, mismatched identity and private inputs; never enumerate a host cache. Keep raw bytes parent-owned for fresh copies, not logs or prompts.
- Keep the original environment JSON byte digest and configuration/comparison contract: its explicit expected snapshot digest binds content. Freeze the validated initial descriptor and recheck actual bytes before runtime/runs, acquiring one bounded source set instead of rereading mutable state for every run.
- Seed only XDG_CACHE_HOME in a fresh private writable copy per run. Keep auth, HOME, config, conversation/agent state, tmp and verifier scratch separate and fresh. No global/page cache, all harness-specific caches, cache-hit rate, latency control or practical benefit is claimed.
- Extend existing Go backend run with one optional parent-byte input, validate it before probes/credential/runtime acquisition, and prepare/dispose its own private cache copy. Mirror root/template in the same change. Existing no-seed API, public advisory evidence and provider relay behavior stay unchanged; no new worker/backend or template evaluator is added.
- Warm execution records identify the initial frozen descriptor, not final cache contents. The existing verifier compares it to the frozen environment and retains strict current-source/runner provenance. Do not rewrite historical evidence or promise nondeterministic execution bytes or obsolete-verifier acceptance.
- Parent owns serial Tier2 authoring, published-plan admission, implementation, real CLI and installed-consumer smoke, genuine exact-target independent review, all focused/full validation, accepted commits, normal archive/publication/retirement and proven Issue updates. Do not ship a partial enum-only or Codex-only feature.
- Leave adopted controls, comparison/scorers, frozen benchmark copies, cgroup, provider/account/payment/endpoint settings and external authority unchanged. Preserve534 replanned,521 diagnosis,478 retained refusal/non-runnable findings, all eight obligations and all known/unknown consumption; no old refused operation is resent or substituted.
- Use the owner-selected parent-owned approved2.0.15 executable in private external storage and prepend its bin only to each declared validation child environment. Require the unchanged fixture SHA-256 guard; never execute or approve the different installed bytes, run an installer, change global PATH, weaken or skip a conformance test.
- Treat the selected explicit runtime acquisition/selection prerequisite as reconstruction of execution/validation method scope, not a cache defect or acceptance/safety/validation-authority change. Use installed schema4 complete dirty promotion and the shared-lock reserved ID, preserve the whole candidate, and keep the old ledger stopped.
- Finish Low400/401 boundary behavior and the complete warm feature under inherited parent-direct execution. This is implementation outside plan lifecycle records, not feasibility discovery, re-verification alone, review-budget reset or partial feature delivery.

## Tasks

- [ ] Publish the verified schema4 reconstruction with full-nine-path dirty promotion and retain the exact checkout; admit inherited serial parent-direct execution and a genuine native review route before further product writes.
- [ ] Reproduce the unresolved Go400/401-byte cache-path boundary through an actual consumer, align root/template and documentation without changing unrelated normalizers, and exercise actual warm/cold/error paths and fresh/versioned-updated installed consumers.
- [ ] Obtain genuine exact-target clearance and all three original focused/two authoritative commands in this task own locked environment with only the parent-approved private runtime selected per child process; retain any failure and its required diagnosis.
- [ ] Commit/accept only the reviewed nine-path scope, then complete/archive/publish/retire through managed operations and update only proven Issue children; preserve original conditions, all stops, unknown history and remaining obligations.

## Validation Notes

- Unnumbered feasibility observed current cold0/eight balanced cells and warm1/no output, then real Bubblewrap two independent writable copies with identical initial bytes and unchanged original digest. No model, relay, runtime API or live billing measurement occurred.
- Parent directly reviewed resolver, recheck, Codex scratch, Go run/sandbox, verifier and actual adopted control closure. The unnumbered decision audit and advisory referent contract remain local; compatibility wording was corrected before admission to distinguish cold frozen bytes from runtime/provenance values.
- Previous536 product a80b54981becbbbd450d315260ce4601a294ad3a and normal publication03de76263e2b715ca04566b036ba5d382f28843f were accepted and task-retired. Current-work restored89 corrections/11 diagnoses/154 reviews/7 reconstructions/166 requests plus unknown history,8 obligations and old stops. Issues15/17 exact readbacks retain whole incomplete conditions.
- Owner choice is 承認済み版で後継計画へ進む; record sha256:71f051e30f37853e5558e771297cdf88c11c43bae103670c6caca00096c85eb0. The exact private binary matches existing approval; receipt sha256:e82d47e7e6a589be049f1aa2c50a5ef80348a6f9ac6cf3a2e9e3c4e071450e2e; no executable has yet run and signatures were not cryptographically verified.
- Source537 confirmed diagnosis event sha256:90db0157d33b090a67f3a32e17256bac0b4227bda47aff741ffb854868d4454f and method-scope classification sha256:718cb0097b97aa95f687966c85d34e33825796b3e08643dbc606955a18815c1d retain target b7c2b12c868e514bbde6a92e67ba1b526e8def477719ac094840a4d99022bdc0. Source has3 formal reviews,4 review requests,2 diagnoses; maintained totals90 corrections/13 diagnoses/157 reviews/7 reconstructions/170 requests retain unknown history and8 obligations.
- All original acceptance text, completion conditions, witness maps, nine write paths and five command strings are preserved. Source smoke and144-test pass are historical candidate evidence only; sandbox339/6errors is retained failure, Copier focused and product authoritative pair did not run. Neither source candidate nor this provisional successor is accepted.
- Canonical scope-candidates authoring check passed without repository writes for input sha256:8963085251a49f36d2a1bc592035e8498d18161841d6810019425c5063908f0f. The shared-lock reservation is sha256:04b1dd929eb0dc73ce8a40d7fdae139996268ee81e5baf51d1e81296a74b8bd0 for exact plan538; executable membership/dynamic relations and actual runtime behavior remain unknown, not inferred from static candidates.
- Full original source bytes digest sha256:db27aa4ff6bc1d8fffd9534fd7847a9fb0c62c31f54d0358bae6440e6f911d40 and all acceptance mappings are preserved by the schema4 contract. The selected reconstruction audit sha256:62375af6884319edf07b19e834547b1c179958e3a07fd22bf4c46e95cdd9942d is local evidence, not active-plan debate. The nine-path staged candidate must remain intact through lifecycle-only publication; this plan adds no permission to commit it before review and full validation.
- The first reconstruction call refused before transaction application because the checked authoring step had rebound the same unwritten target reservation to its authoring-input digest. Source reserve_plan_id explicitly replaces that digest for the same worktree/lifecycle/slug. Refresh the existing exact-source reservation through the installed helper after authoring check, retain the refusal evidence, and never edit the shared registry or guess another ID. No product or ledger reset is involved.
