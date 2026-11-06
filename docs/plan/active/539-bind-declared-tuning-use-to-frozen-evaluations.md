# Bind declared tuning use to frozen evaluations

status: in_progress
primary_invariant: Explicitly pinned operator declarations of tuning use must mark a fresh evaluation used_for_tuning whenever a selected case is named, without rewriting frozen case/history bytes or authenticating real-world use; preserve input rechecks, cold/warm defaults, verifier provenance, once-only semantics and all existing authority.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - harness_evaluation
  - template_workflow
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual root/shared comparison CLI consumers in both schemas and all3 declared holdout states passed12 scenarios: used_for_tuning adds the existing blocker and withholds adoption. Existing evaluator resolve freezes each state and refuses mixed case declarations before output; no model ran.","kind":"bounded_prototype"}
  - {"evidence":"read_regular bounds eval-local no-follow files and can reject hard links; raw SHA-256 pins and strict JSON readers already exist. recheck_resolved recreates all3 frozen records at their original time before run/verify/compare, so the new explicit input needs no second verifier.","kind":"existing_mechanism"}
  - {"evidence":"Frozen matrix identifies each case/run; execution.json binds experiment/protocol/matrix digests and run identity. An offline stdout-only declaration producer can reuse those existing inputs without runtime acquisition, raw answer reads, historical mutation or new provider authority.","kind":"existing_mechanism"}
  - {"evidence":"Existing plan-question build at accepted c9c2814 enumerated537 plans, returned398 questions and verified the saved report without mismatch. Its Git-time/lineage partition is a different domain, not evaluation case-use history; do not rebuild or claim that protection.","kind":"bounded_prototype"}
completion_conditions:
  - Offline declare-tuning-use emits the bounded immutable union of prior selected declarations and one existing rechecked frozen-run/execution identity; it preserves prior entries, deduplicates exact statements and refuses missing or mismatched identities before stdout, with no source/history writes, raw-answer reads, runtime/probe/auth/provider effects.
  - Optional tuning_use pins one evals/tuning-use JSON path and raw SHA-256, bounded at64KiB/64 declarations with existing ID syntax; reject malformed/private/link/special/oversized/mismatched input before output. Any selected case_id match marks the whole fresh protocol used_for_tuning; nonmatching use and original mixed-status refusal remain honest.
  - Freeze retains the explicit declaration identity and content, and existing fresh3-record rederivation refuses source, pin or frozen-record drift before runtime/auth/runs and during verify/compare. Original case definitions, frozen benchmark copies, historical execution bytes and strict source/runner provenance are not rewritten or weakened.
  - Actual Codex and offline Go consumers generate a declaration from a retained run, pin a separate immutable version into a new experiment, resolve/run/verify/compare and expose the existing holdout_used_for_tuning blocker. Metadata remains operator-declared, with real use, complete history, ID lineage and independent protection unknown.
  - Without tuning_use the same-time original3 frozen records remain byte-identical for cold and warm inputs; normal/error/once-only, credential separation and verifier behavior remain intact. Explicit stdout declarations do not mutate prior manifests or evidence, infer no prior use as zero, or silently requalify new case IDs.
  - The unchanged real Copier suite passes fresh and every supported update path while preserving project-owned code, policy, configuration, plan history and validation. The evaluator stays Root-only; shared comparison, backend APIs, adopted controls and all external-effect authority remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:0b0a7ebeafd0c71ae469f97e8a09cb81b8dd41f30f8ed119d283bc0b33c210a7","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c130c8e16bae370a07a2ebe759d0319a9839994cf6a8268fba703163d97780e7","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:4a7e37933d98b78d908355c7ea9dc04ac87e0ed18699f0b0f0f9d8122df706e2","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:ddb426f98bcd6d450d6355eb7e1df0fc6a490180036dacdb60be2e1293c3ab20","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:a5a3951e6891d60677c1885e36b02fdb9b3fec7a747fec5eea1156d1a8d791ad","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c9ee776c2d01c68953080e34b6037c7f103d0960c5b4dfb044b5f5e051cca1ee","witness":"tests/copier-update.sh"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - tests/test-agent-eval.py
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/project_workflow/agent_eval_verification.py
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - scripts/build-plan-question-set.py
  - tests/copier-update.sh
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
focused_validation:
  - python3 tests/test-agent-eval.py
  - tests/copier-update.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete the optional offline declared-tuning-use path from identified frozen run to immutable pinned input and a freshly frozen used_for_tuning evaluation with actual Codex/offline Go verify/compare; preserve original frozen data/defaults, bounded rechecks, provenance, once-only and authority, and never imply authentic use, complete history or independent holdout protection.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f4fd04354fced9083212d8c7688aee3a7f898e2abf829980ab9cc7d438e5e5e6","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - Publish this checked implementation-changing plan before product edits; admit a normal serial parent-direct execution with inherited current-work history, route proof, exact-target preflight and genuine independent clearing review.
  - Preserve all declared conditions and focused/full commands, frozen corpus and historical bytes, stopped537/534/521/478 and eight obligations; new input or identifiers never establish independent holdout truth or reset known/unknown consumption.
  - No shared comparator/backend/control/template evaluator, provider/account/payment/endpoint or cgroup changes, old refused-operation resend, host CLI modification, runtime repin or remote push.
checked_summary_ja: 調整への利用申告を固定した評価入力へ接続する

## Decisions

- Use optional experiment tuning_use with exactly path and digest, selecting one immutable JSON under evals/tuning-use. Reuse confined regular single-link reads, strict JSON/schema/ID parsing and raw byte SHA-256; allow1..64 bounded declarations within64KiB, with no raw response/prompt/auth/absolute-path data.
- tuning_use_manifest is operator-declared metadata, not an authenticated event or complete usage history. Each statement binds case_id, experiment_id, run_id, frozen experiment-record digest and execution-record digest; preserve and canonically sort prior statements and deduplicate exact repeats without clocks or silent truncation.
- Add Root-only declare-tuning-use EXPERIMENT --run-id ID. Reuse current frozen-input rechecks, require the selected recorded execution to match frozen experiment/protocol/matrix/run identity, and emit JSON only to stdout. Read no raw answer or private provider state, execute no runtime, and write no source, old manifest, run or lifecycle record.
- If any currently selected case_id appears in the pinned declarations, freeze global holdout_status used_for_tuning in the new protocol and resolved record while preserving original case data. Keep original homogeneous manual-declaration validation; nonselected cases do not invalidate the selected roster. Reuse the existing shared comparison blocker unchanged.
- Store the selected path/digest and bounded declarations in the new experiment record only when selected. Let existing same-time3-record rederivation reject input or frozen-record drift before execution and during verify/compare; do not weaken current-source or current-runner checks or promise obsolete evidence acceptance.
- No input means no new fields or behavior: preserve same-time3-record bytes for both accepted cold and warm profiles, frozen benchmark copies, once-only execution and error/credential boundaries. A changed history version needs a new explicit pin and experiment ID, never an overwrite.
- Within one project, matching case_id conservatively carries the declaration across case versions. Unknown real use, missing prior history, identity renames, new IDs or independent holdout protection stay unknown; the feature neither discovers hidden history nor grants requalification or adoption authority.
- Parent owns high-risk Tier2 serial integration, actual CLI smoke, exact-target independent review, all focused/full validation, exact product acceptance and normal managed archive/local publication/retirement. Reuse the existing approved private b8ed2.0.15 runtime only in validation-child PATH; host installed bytes and all fixture guards remain unchanged.
- Goal is local accepted implementation with evidenced Issue children, not remote code publication. Keep old refusals and stopped ledgers, eight obligations, observed92 corrections/13 diagnoses/159 reviews/8 reconstructions/172 requests and unknown historical consumption; prospective count policy does not reset records or weaken effects.

## Tasks

- [ ] Confirm published-plan admission and inherited parent-direct context before product writes; keep current unknowns and original authority visible.
- [ ] Implement the complete stdout-only declaration producer and immutable pinned input, global selected-case invalidation and existing recheck integration without touching frozen corpus or shared tools.
- [ ] Exercise actual Codex/offline Go declaration-to-new-experiment verify/compare, assumption-breaking inputs, same-time cold/warm bytes, source/history isolation and existing normal/error/once-only behavior; update scoped consumer regressions and usage/changelog.
- [ ] Obtain genuine exact-target clearance and unchanged focused/full validation, retain and diagnose any formal failure through the installed gates, then accept only the exact reviewed product commit.
- [ ] Use canonical completion/archive and managed local publication/retirement; only after actual success update evidenced Issue children, retain whole incomplete conditions and continue the next authorized requirement.

## Validation Notes

- Accepted predecessor work538 product9e20d69c4d611275667ebba0c6d63881fa6b8e4e and canonical publicationc9c2814825fe41aefdad7756f1fcf7f8e95aef94 completed normal retirement. Exact fresh Issue15/17 readbacks retain whole incomplete criteria and historical tails. This is a distinct implementation requirement, not reopening or reconstructing accepted538.
- Actual post-retirement current-work returned select_next_authorized_requirement with no remaining538 tasks, passing safety facts,92 corrections/13 diagnoses/159 reviews/8 reconstructions/172 requests plus unknown history and eight deferred obligations; source537 remains replanned and its ledger stopped.
- Unnumbered observations are retained externally as next-holdout-existing-comparison-cli-observation.json and next-holdout-question-set-c9c2814.json.12 existing Root/shared comparison scenarios prove declaration-based refusal only;398 regenerated plan questions are a separate domain, not managed evaluation-case use or independent holdout.
- Parent decision audit remains local at .agent-artifacts/decision-audits/holdout-lifecycle-direction.md under advisory sealed referent projection350de137c2db8e4fcbf83d1c18006b50d1fa18d97802c3dedd089595b338f935. Corrected audit draft020690fc24fff2f696cbdf087a0e3235e2180bf42d7ac2a4ff5c0e41a120b3bb passed structural checks and closed advisory without independent semantic review; product review is still mandatory.
