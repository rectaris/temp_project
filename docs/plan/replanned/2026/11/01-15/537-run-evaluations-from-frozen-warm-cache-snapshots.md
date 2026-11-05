# Run evaluations from frozen warm-cache snapshots

status: replanned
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
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/537-run-evaluations-from-frozen-warm-cache-snapshots.md
replan_contract: docs/plan/replanned/contracts/537-complete-frozen-warm-cache-with-approved-runtime.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/538-complete-frozen-warm-cache-with-approved-runtime.md
inherited_acceptance_digests:
  - sha256:0b6a87db37666510e8d78fcc69cf9be87b768226b060f47b60cf693774ec258a
  - sha256:5b62a7c16c9f50e4fc252caf040d30ca136573e0a16e5aac40115d48a8a60984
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
- Append-only parent diagnosis evidence,2026-11-06: the exact scoped target remains sha256:b7c2b12c868e514bbde6a92e67ba1b526e8def477719ac094840a4d99022bdc0. The unchanged focused evaluator command passed144 tests; the unchanged sandboxed-worker command exited1 after339 tests with6 errors. The third focused command and the product authoritative pair did not run. Failure event sha256:7b6ae5e6388c4d7c30df748af602a56cdd9c09ca4073304d2ea55027b6365077 retains the failed command and output sha256:1fad74b58168fdf86cb829efbd4c0af6e0fc79236ecf20ead744b53ed6c33ca9. No failed command was rerun.
- The parent directly read those retained output bytes. All6 reported errors belong to RealOpenCodeConformanceTests: test_the_installed_cli_answers_through_the_relay_and_ignores_hostile_project_configuration, and the shell/execute/subagent/bash/task subtests of test_the_installed_cli_refuses_model_requested_shell_and_subagent_tools. Each traceback reaches OpenCodeGoBackend.__init__ -> copy_approved_binary and reports BackendUnavailable: "the OpenCode executable differs from the parent-approved SHA-256". These are bounded noncredential error facts, not a raw-log dump or independent OS attestation. Source run_real supplies APPROVED_REAL_OPENCODE_SHA256 and no cache seed; the constructor raises before backend.run or its new cache path is reached.
- A subsequent parent-owned read-only SHA-256 observation of the selected installer executable recorded sha256:8d060e1d2fbb9bb44cf09ae6ed1f3f6a7cff070b5227e2f90970132b23a92050, versus the unchanged fixture approval sha256:b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077. Its runtime version, origin, prior identity and exact image at every failed copy remain not_observed. The parent did not execute it, change PATH/approval/installed bytes, acquire new credentials or contact a real Go provider.
- Genuine product review01 retained Low: the Go API accepts512-byte paths through the shared normalizer while the resolver/documentation impose400; the finding is unresolved. Genuine diagnosis01 was inconclusive because the source-only request provided output identities, not the failed-method/error facts above, and forbade raw-log reads. Its receipt sha256:80cdc45b8c533a72d8d3213dbd0717f0d15163c8093a378118f26664cdc6cd19 and the separate inconclusive diagnosis remain retained; neither its none verdict nor these parent observations confirm diagnosis or accept the product.
- These diagnosis notes append only lifecycle evidence. The immutable admitted plan bytes/digest remain those at source68a475ada7c99f59158f4e68ff7440f6c2ff14ff; admitted metadata, acceptance, write scope, specifications and validation commands are unchanged. A further independent source-only cause assessment may read these bounded reported facts and original code, but must preserve their acquisition uncertainty, the runtime approval boundary, the Low finding and the diagnosis hold. No product correction, acceptance, archive, publication or Issue completion update is authorized by this note.
- Diagnosis02 independently examined the tracked bounded facts and original source, resolved the historical admitted plan separately from these lifecycle notes, and found no scoped product defect explaining the six errors. It identified executable-approval inequality before probe/run/cache handling as the immediate cause; why the executable differs remains unknown. Fresh receipt sha256:46b4788317b2355840ad6bec37ddeccf3bd5aef86d36184dd98b2b729c5452c1 was admitted, then the parent recorded confirmed immediate cause with report sha256:5448c0a0f8344bf607db58893165bbe27270a431f343ecc8a2f7f4e1f79214fe and event sha256:90db0157d33b090a67f3a32e17256bac0b4227bda47aff741ffb854868d4454f. This does not approve either executable or infer a version, origin or repair.
- The run remains diagnosis_required with confirmed cause and no repair/replan classification. It retains3 actual formal reviews,4 review requests and2 diagnosis attempts, including the first inconclusive result and one known pre-model preparation failure. That failure wrongly supplied this tracked0664 plan as a private optional original; source ordering and the absent claim/directory established no model effect. The parent retained it, changed no mode and made no admissibility copy, then used the same verified-unclaimed native id with a fresh counted reservation and only the normal tracked-source role.
- The runtime prerequisite and legitimate recovery authority remain unresolved; do not recast an environment-only approval failure as a cache code defect, fabricate scope drift, weaken validation, repin the installed bytes or create a plan only to reset execution context. The separate Low path-bound finding is still uncorrected because product changes remain closed. Preserve the nine-path candidate, this worktree/branch, failed captures, unknown history and all prior stops. Product commit/acceptance, archive/publication, feature checkboxes and Issue closure remain withheld; any later recovery must use the supported parent-owned classification/admission path.
- The observed source-input workaround and operating omissions have only an ignored local template-feedback draft at .agent-artifacts/template-feedback/native-diagnosis-input-facts-537.json, checked digest sha256:328d1fd5742b3b8076b98d526aa38f808dda9ab0cc66d9f031314408b4abfcc4. Attribution and template revision remain unknown. No tracked feedback record or external template report was saved, and the draft grants no source-task repair or continuation authority.
- The unchanged current-work command restored this held execution with next_action classify_confirmed_failure, no classification and known cumulative90 corrections/13 diagnoses/157 formal reviews/7 reconstructions/170 requests, plus unknown historical consumption,8 obligations and retained stops. Its captured projection is sha256:052A as a reader snapshot only; use the real-file digest rather than interpreting that four-digit reader tag as content identity.
- Bounded approval lookup found the historical fixed2.0.15/b8ed approval context and fixture pin, but no8d adoption evidence in the inspected root agent/plan/reference/test files, current Issues14/15/17 bodies or Issue14's sole returned comment. This is not a claim about unseen sources. Runtime restoration versus separate examination of the observed bytes, and the consequent legitimate recovery classification, remain owner decisions; no installer or approval change was made.
- Issues15/17 received only append-only diagnostic/next-prerequisite reports, one PATCH each followed by exact readback. Issue15 remains open with body sha256:2f95177f65675a7ebff327c213d180bee765528b693bf543bb8b3d6497dd7b99 at2026-11-05T19:59:00Z; Issue17 remains open with body sha256:1ec951498a91279cfaec2685131696902d1f7c82cc0d4d786ecea6bf5f9089ad at2026-11-05T19:59:03Z. Both preserve the complete old body prefix and every feature/completion checkbox unchanged. Neither report accepts this candidate, closes an Issue, publishes code or substitutes for the missing validation.
- Identity correction for the projection note above:052A is only the reader's four-digit snapshot tag; the sha256 prefix attached to that tag was a writer-label error, not a content digest. The actual held-projection file was measured with sha256sum as sha256:c7ac57d4d7667a792af0e7f3283d0b130f2d49a646e74ef20c54fd5c8643cc92. Use this full digest for identity; neither the erroneous label nor this correction changes any ledger event or resource count.
- Subsequent explicit owner selection is "承認済み版で後継計画へ進む", bound by sha256:71f051e30f37853e5558e771297cdf88c11c43bae103670c6caca00096c85eb0. The presented and selected method is private acquisition of the fixture-approved bytes without changing the installed CLI, and a normal successor preserving requirements, acceptance and unresolved findings. The official fixed2.0.15 npm archive matched its published SHA-512 integrity; its streamed executable matched the unchanged approved SHA-256 b8ed44e893a3307cf23b4e0c83a4bb52b2c38d580fff33d3d9ec16477efb6077. Receipt sha256:e82d47e7e6a589be049f1aa2c50a5ef80348a6f9ac6cf3a2e9e3c4e071450e2e records private0500 bytes, no execution, no installer/package-script execution, and no host/PATH/approval/account changes. Publication signatures were not cryptographically verified; authority remains the pre-existing exact executable approval.
- The owner-selected successor adds an explicit parent-owned fixed-runtime acquisition, identity and per-validation-process selection prerequisite in place of this stopped method's incidental installed-runtime assumption. This reconstructs execution/validation-method scope, not the product requirement or nine-path write scope. It does not reclassify the environment failure as a cache-code defect or treat the Low as its cause. The decision audit sha256:62375af6884319edf07b19e834547b1c179958e3a07fd22bf4c46e95cdd9942d selects external private storage and command-local PATH, retains both original acceptance items, all five completion conditions and all three focused/two authoritative commands, and permits no control adoption, live provider effect or ledger reset. Existing schema4 complete dirty promotion to one parent_direct successor must retain the entire candidate, its review/failure receipts, known and unknown consumption, eight obligations and every prior stop; Low400/401 behavior and the full product lifecycle remain implementation work, not a context-reset-only plan.
- The supported parent classification was admitted as event sha256:718cb0097b97aa95f687966c85d34e33825796b3e08643dbc606955a18815c1d, binding the exact confirmed failure and unchanged product target, with scope_drift for the owner-selected execution/validation method reconstruction above. The source execution is now replan_required and must remain stopped. It retains3 formal reviews,4 review requests,2 diagnosis attempts and the unresolved Low; no product correction or validation was run. An expired same-owner worktree lease refused the first classification call before any event; normal managed prepare resumed the exact worktree/branch and unchanged locked environment, then the single classification event was accepted. The old ledger is not reopened.
