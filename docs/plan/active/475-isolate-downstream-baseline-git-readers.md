# Isolate downstream baseline Git metadata readers

status: in_progress
primary_invariant: Every Git metadata/object read used to identify the template checkout and recorded downstream baselines uses trusted offline finite capture without ambient credentials or Git redirection, while existing immutable identity checks and per-baseline refusal reporting remain intact.
task_types:
  - template_workflow
  - security
  - planning_docs
  - read_only_delegation
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Private valid baseline on canonical9fb5601 was blocked as baseline_remote_unavailable: caller PATH fake Git ran and observed an unrelated non-secret canary. Source sha9076c944 and actual result retained locally. No question-builder reproduction repeated.","kind":"reproduced_defect"}
  - {"evidence":"Accepted C471 process_runtime.immutable_git_capture provides trusted executable/offline environment, separate stream caps, deadline and unreaped-leader group cleanup. Parent-authority176-202 supplies an existing bounded same-source loader pattern; no new runtime API needed.","kind":"existing_mechanism"}
  - {"evidence":"Parent traced exactly five reads in verify-downstream-baselines.py96/194/254/272/282. The latter three share one baseline-only Git wrapper; no Git writer exists here. Long verifier367 and triage376 are different purposes and remain unchanged.","kind":"existing_mechanism"}
  - {"evidence":"Existing DownstreamBaselineTest uses real private repositories and actual root source. Exact path search found no copied standalone baseline consumer or generated counterpart. Root runtime and locked YAML dependency exist; existing alignment enforces shared root/flat delivery.","kind":"existing_mechanism"}
completion_conditions:
  - All five main-root, candidate-origin, baseline-origin, ref and committed-answers reads use existing shared immutable capture with trusted Git, minimal local environment and offline/no-replacement/config protections. Real private identities and existing normal/mismatch/missing/ref/answers results remain correct under hostile caller PATH and Git settings.
  - Each Git query has60seconds,4MiB stdout and64KiB stderr bounds with owned cleanup from accepted runtime. Actual nonzero Git keeps current stage refusal codes; unavailable/timeout/overflow/decoding raises a bounded setup error or per-baseline environment block, never success, invented process status or alternate read. Other baselines remain reportable.
  - The unchanged alignment checker accepts the existing process_runtime root/generated pair and current managed registrations; no new shared module or generated inventory entry is introduced. Its named static predicates alone are credited to this witness.
completion_witness_map:
  - {"condition_sha256":"sha256:bc66098e8330f414faaf2b5e494b82e1193f4ab44ffb3bf9c5817db9f15c2e6b","witness":"python3 tests/test-verify-copier-update.py"}
  - {"condition_sha256":"sha256:8dc8e1f81b176db7d7a015a8335574f5fd66108380ca927f82aa354a9748102c","witness":"python3 tests/test-verify-copier-update.py"}
  - {"condition_sha256":"sha256:a2a12ba130582b84804aedda942cadb25aa774a1f29572bdbde88c373261c8b6","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/verify-downstream-baselines.py
  - tests/test-verify-copier-update.py
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/474-separate-copy-and-update-repository-validation.md
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - scripts/check-copier-template.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-verify-copier-update.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - All five root-only baseline Git reads use shared immutable capture. Private real Git preserves fixed-commit identities and stage refusals despite hostile caller PATH/settings. Capture faults report bounded setup/per-baseline failure without success or alternate reads.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:c75ebb10285a8927c74aed29d5c88341fa37cba26b6a980bbdbd357d40e9c2d1","stage":"focused","witness":"python3 tests/test-verify-copier-update.py"}
checked_summary_ja: 下流baseline検証のGit読取りを用途別の共通処理へ移す。

## Decisions

- Parent-direct Tier2/high-risk/ordinary-ambiguity maintenance under SPEC_PLAN_WORKFLOW715-738, from canonical9fb5601. Preserve original467 execution/pointer/journal/reviewer registry, failures/findings/known and unknown consumption and adoption60761972217e4aa8686213d2fa00bef02d474fe6. No new execution ledger, controller, synthetic receipt, reset or operational adoption.
- One repository-path Git helper replaces the existing baseline-only helper and two direct launches; migrate every caller without aliases. Load accepted same-source process_runtime with the existing bounded local-loader pattern. Startup/import hardening remains separate N, not implied by this reader repair.
- Reuse immutable_git_capture,60seconds per read,4MiB stdout and64KiB stderr, discard bounded stderr content. No new runtime API or global environment mutation. Preserve actual nonzero stage refusal codes and strict UTF8 stdout; capture/unavailable/decoding faults become BaselineError. Setup exits2; verify catches such error into baseline_git_unavailable/environment so later baselines still report. Never synthesize a child exit status or try another read/backend.
- Keep immutable ref resolution and committed answers, canonical origin semantics and linked-main directory meaning. Long verifier and triage processes retain their existing environments/lifetimes; their N/D startup/transport remains unfinished. No other-project invocation or update.
- This is root-only tooling, explicitly audited as such. No corresponding template baseline script exists; do not add one. Existing root process_runtime and generated counterpart remain untouched/aligned. Actual tests load root source and need no copied helper augmentation. Confirm runtime dependency reachability, actual source/index/copy correspondence and discriminating old-fail/new-pass private cases before heavy checks.
- Use existing behavioral domain, no wiring/source-text/incidental-default or mock-echo tests. Real private normal/refusal/linked/global/replacement/overflow cases and actual CLI offline smoke precede heavy validation. Existing meaningful tests stay; no real credentials or services.
- Independently review exact final product through genuine prescribed native read-only change_reviewer profiles, preserving actual source/runtime provenance and any stops. No OMP substitute, nested reviewer, model/backend fallback or refused-operation retry. Configured runtime/source opinions do not prove provider weights or OS confinement.
- Run every declared focused and unchanged authoritative command in this task own uv-locked environment. Root-only byte alignment is not evidence of baseline semantics or ledger/pin preservation; parent records those separately. Original469failure and untraced old shell site stay retained;474real early update success and formal acceptance are not rerun.
- Latest owner narrows this session to finishing474 plus exactly this independent unit. Keep every other Git/worktree/writer, child/sandbox/UV/Orca, startup/hooks/distribution, producer/BrokenPipe, optional CLI and pinned-integration N/U unfinished. No next unit implementation after acceptance.
- Publish checked plan before code, then commit exact accepted product, normal complete/finalize, source-review lifecycle, archive commit and local managed publish/task+branch retirement. No remote push/PR/Issue/merge/payment/login/account/permission/home-config/other-project/pin change.

## Tasks

- [ ] Replace all five metadata read paths with the shared immutable capture and remove the obsolete direct/baseline-only launches. Preserve ordinary stage outcomes; explicitly report capture failures per baseline without entering long verifier/triage.
- [ ] Add only meaningful real-repository regressions in the existing baseline test domain. Confirm required runtime and YAML dependency reachability, linked and hostile configuration behavior, actual bounded failure and private CLI reporting before heavy tests; retain a failing-before/passing-after case.
- [ ] Update audit/changelog with exact root-only reader guarantee and retained N/U families. Obtain exact native independent final-source clearance, then full focused domain/alignment and unchanged own-task formal lint/smoke.
- [ ] Accept and commit scoped product; use normal completion/archive/local managed publication and observe task/temporary branch retirement. Stop after this one unit, retaining all remaining work unfinished.

## Validation Notes

- Plan474productb70fed245b4c45a244015bec88b4e3add2ebe440/archive9fb56018c38ac3507cc6add33c3f6019a05bfb06 accepted and locally published; task/branch removed. Do not rerun its completed stages or468-473.
- Decision audit and actual before proof are unnumbered task-bound artifacts under baseline-git-authoring. Required independent source/focused/formal acceptance is pending implementation. Main outer transcript/hook sources unavailable; original native sessions and actual CLI captures are retained and not recast as formal receipts.
- Current remaining caller audit is authoritative for unfinished families; a successful scoped unit, empty remaining_tasks or original accepted467pointer does not complete the whole audit. Known smoke BrokenPipe remains N.
