# Run evaluations from frozen warm-cache snapshots

status: in_progress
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
context_files:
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
checked_summary_ja: 固定キャッシュから独立した評価runを開始する

## Decisions

- Use opt-in cache_policy warm_snapshot with a cache_snapshot object containing exactly path and digest; path is under evals/cache-snapshots and digest is the existing sorted fixture_tree_manifest canonical SHA-256. Cold admits no new cache field and preserves existing three frozen record bytes at the same freeze time.
- Reuse bounded tree acquisition and shared private-path syntax/denials. Admit at most64 regular files, at most1MiB each and8MiB total, with existing tree entry/depth/path limits. Reject links, special/empty trees, conflicting paths, mismatched identity and private inputs; never enumerate a host cache. Keep raw bytes parent-owned for fresh copies, not logs or prompts.
- Keep the original environment JSON byte digest and configuration/comparison contract: its explicit expected snapshot digest binds content. Freeze the validated initial descriptor and recheck actual bytes before runtime/runs, acquiring one bounded source set instead of rereading mutable state for every run.
- Seed only XDG_CACHE_HOME in a fresh private writable copy per run. Keep auth, HOME, config, conversation/agent state, tmp and verifier scratch separate and fresh. No global/page cache, all harness-specific caches, cache-hit rate, latency control or practical benefit is claimed.
- Extend existing Go backend run with one optional parent-byte input, validate it before probes/credential/runtime acquisition, and prepare/dispose its own private cache copy. Mirror root/template in the same change. Existing no-seed API, public advisory evidence and provider relay behavior stay unchanged; no new worker/backend or template evaluator is added.
- Warm execution records identify the initial frozen descriptor, not final cache contents. The existing verifier compares it to the frozen environment and retains strict current-source/runner provenance. Do not rewrite historical evidence or promise nondeterministic execution bytes or obsolete-verifier acceptance.
- Parent owns serial Tier2 authoring, published-plan admission, implementation, real CLI and installed-consumer smoke, genuine exact-target independent review, all focused/full validation, accepted commits, normal archive/publication/retirement and proven Issue updates. Do not ship a partial enum-only or Codex-only feature.
- Leave adopted controls, comparison/scorers, frozen benchmark copies, cgroup, provider/account/payment/endpoint settings and external authority unchanged. Preserve534 replanned,521 diagnosis,478 retained refusal/non-runnable findings, all eight obligations and all known/unknown consumption; no old refused operation is resent or substituted.

## Tasks

- [ ] Publish this checked authoring plan through its exact managed task; prepare fresh serial parent-direct product execution and admit a genuine native review route before product writes.
- [ ] Reproduce unsupported warm input with actual CLI, implement bounded frozen input and both sandbox cache copies/record checks, update usage/changelog and meaningful regressions, and exercise actual warm/cold/error paths and installed consumers.
- [ ] Obtain genuine independent exact-target clearance and all original focused/full validation, commit/accept only the reviewed scope, then complete/archive/publish/retire and update only proven Issue feature/completion children.

## Validation Notes

- Unnumbered feasibility observed current cold0/eight balanced cells and warm1/no output, then real Bubblewrap two independent writable copies with identical initial bytes and unchanged original digest. No model, relay, runtime API or live billing measurement occurred.
- Parent directly reviewed resolver, recheck, Codex scratch, Go run/sandbox, verifier and actual adopted control closure. The unnumbered decision audit and advisory referent contract remain local; compatibility wording was corrected before admission to distinguish cold frozen bytes from runtime/provenance values.
- Previous536 product a80b54981becbbbd450d315260ce4601a294ad3a and normal publication03de76263e2b715ca04566b036ba5d382f28843f were accepted and task-retired. Current-work restored89 corrections/11 diagnoses/154 reviews/7 reconstructions/166 requests plus unknown history,8 obligations and old stops. Issues15/17 exact readbacks retain whole incomplete conditions.
- Checked authoring input sha256:f520739e352cc31dbf16bfd5e63ec1fca1c5dd93b884e1c1473c23b403b7a964 mapped all9 write paths,5 completion conditions,2 acceptance items and3 focused commands with zero check writes. Existing backend counterpart and update inventory were already declared/registered; executable-source membership, update-loop completeness and dynamic callers remain unknown rather than proof. No new source or registration file is required by the selected method.
- The intended provisional plan/index were staged before broad validation so the existing tracked-name consumer includes both. Early print/run diagnostics passed only their selected syntax checks, retained both uncovered paths and the unchanged full pair as still required. Own locked Python3.13.2 authoring lint/smoke both passed in1651.409691559 seconds; report sha256:10537cdf7a9f5775036710c29b203b2135adf75a697b909dd78ecf2a38b22ac6 binds input bytes and actual outputs. This is authoring proof only, not product validation or warm support.
- The advisory semantic contract was reopened before admission to tighten cold compatibility to the same-time three frozen records and strict provenance. Its literal-definition checker initially refused missing exact terms/definitions; the same referents were resealed with explicit Japanese definitions and the draft then passed. No independent semantic/product review or performance improvement is inferred from that mechanical check.
