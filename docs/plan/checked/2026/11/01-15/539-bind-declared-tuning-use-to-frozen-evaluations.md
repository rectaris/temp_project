# Bind declared tuning use to frozen evaluations

status: checked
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

- [x] Confirm published-plan admission and inherited parent-direct context before product writes; keep current unknowns and original authority visible.
- [x] Implement the complete stdout-only declaration producer and immutable pinned input, global selected-case invalidation and existing recheck integration without touching frozen corpus or shared tools.
- [x] Exercise actual Codex/offline Go declaration-to-new-experiment verify/compare, assumption-breaking inputs, same-time cold/warm bytes, source/history isolation and existing normal/error/once-only behavior; update scoped consumer regressions and usage/changelog.
- [x] Obtain genuine exact-target clearance and unchanged focused/full validation, retain and diagnose any formal failure through the installed gates, then accept only the exact reviewed product commit.
- [x] Use canonical completion/archive and managed local publication/retirement; only after actual success update evidenced Issue children, retain whole incomplete conditions and continue the next authorized requirement.

## Validation Notes

- Accepted predecessor work538 product9e20d69c4d611275667ebba0c6d63881fa6b8e4e and canonical publicationc9c2814825fe41aefdad7756f1fcf7f8e95aef94 completed normal retirement. Exact fresh Issue15/17 readbacks retain whole incomplete criteria and historical tails. This is a distinct implementation requirement, not reopening or reconstructing accepted538.
- Actual post-retirement current-work returned select_next_authorized_requirement with no remaining538 tasks, passing safety facts,92 corrections/13 diagnoses/159 reviews/8 reconstructions/172 requests plus unknown history and eight deferred obligations; source537 remains replanned and its ledger stopped.
- Unnumbered observations are retained externally as next-holdout-existing-comparison-cli-observation.json and next-holdout-question-set-c9c2814.json.12 existing Root/shared comparison scenarios prove declaration-based refusal only;398 regenerated plan questions are a separate domain, not managed evaluation-case use or independent holdout.
- Parent decision audit remains local at .agent-artifacts/decision-audits/holdout-lifecycle-direction.md under advisory sealed referent projection350de137c2db8e4fcbf83d1c18006b50d1fa18d97802c3dedd089595b338f935. Corrected audit draft020690fc24fff2f696cbdf087a0e3235e2180bf42d7ac2a4ff5c0e41a120b3bb passed structural checks and closed advisory without independent semantic review; product review is still mandatory.
- Canonical authoring cf30a2b5386b3c824907f1f7b919af7880d5e8b8 was locally published and its direct-task checkout/branch retired before implementation. The advisory audit is preserved at /home/rectaris/tmp/gakumasu-project/temp_project/.agent-artifacts/retired-tasks/direct-author-holdout-lifecycle-20261106/decision-audits/holdout-lifecycle-direction.md; no independent semantic review or controller authority is claimed for it.
- Supported parent-direct admission bound genesis sha256:79d05dd3bbfadea5b76fcc99f666903ecc8d09a8a59d5bee8d9336718b62be3c and inherited92 corrections/13 diagnoses/159 reviews/8 reconstructions/172 requests plus unknown history and eight obligations without a legacy epoch. Fresh genuine native route01 exited0 and its returned route-check command was admitted before the installed initial execution gate and substantive product write.
- An attempted continuation record against an empty product diff refused without an event. The installed execution check explicitly supports initial zero-diff work; after that gate passed, the first substantive consumer test reproduced the absent input as actual resolve exit1 with unknown tuning_use. It passed after the implementation. The parent then used normal changed-target continuation/start/completion operations; no placeholder seed diff, new controller or invented validation credit was used.
- Final six-path candidate sha256:c5904073d035d795562de32460648f5766a814466478f026aa688837b3208b57 completed one parent implementation episode. Six actual boundary regressions passed: any selected case, maximal nonmatching declarations, invalid/duplicate/65-entry data, symlink/hardlink/drift/byte bounds, malformed-value-safe errors, and cross-case execution refusal without stdout/history mutation. Source and actual captured output references are retained in plan539-initial-implementation-change-evidence.json under the existing external issue-orca-development-20261030 evidence directory.
- Actual consumer03 exercised original withheld resolve/run/verify/compare, declaration, immutable separate pin and new used_for_tuning resolve/run/verify/compare for Codex CLI and offline Go SDK, with the real Bubblewrap/private API/loopback fixture rather than a live provider. Prior declarations extended without loss, missing identities refused, and a changed pinned file refused before missing runtime/auth or runs creation while frozen records stayed unchanged. The report keeps real use and independent holdout protection unproven.
- Consumer01's output label overclaimed original comparison although that call had not run; its raw output is retained but is not the complete-path witness. Consumers02/03 actually invoke original comparison and assert withheld-before/used-after; only final-source03 supplies the complete-path evidence. This preparation mistake is neither a formal diagnosis nor erased by subsequent success.
- The same-time original cold and warm experiment/protocol/matrix files all remained byte-identical in the final source. Existing early selection ran its four default diagnostics successfully, including compile and Python lint, while all six correspondence paths remained uncovered. These are diagnostics/smoke, not either declared focused command, authoritative success, independent product clearance or acceptance.
- Native review01 of c5904073d035d795562de32460648f5766a814466478f026aa688837b3208b57 returned Medium: the focused witness did not exercise successful declaration production through a fresh frozen evaluation for either execution schema. The parent admitted that finding and opened one bounded same-plan correction without changing product scope, acceptance, validation authority or the producer implementation.
- Correction02 adds permanent positive consumers for Codex schema1 and offline Go schema2. Both passed actual declaration, repeated-call idempotence, exact provenance digests, preservation of distinct prior assertions, immutable selected history and old artifacts, fresh run/verify/compare and the existing holdout_used_for_tuning blocker. Actual dual-backend consumer04 and all six hostile/negative consumers also passed after the fixture-selection change; full outputs are retained externally as plan539-declared-use-positive-consumers-01.log, plan539-declared-use-consumer-04.log and plan539-declared-use-edge-consumers-03.log. These checks do not grant formal validation or acceptance credit; corrected-target review and unchanged focused/full commands remain required.
- Corrected six-path target sha256:f88090554761e8b178340725521fe569183875ae3072e25cf83948400314ea49 received genuine native review02 with no findings; the parent admitted receipt sha256:ed24a71d41842cd7634f69158f581659acb690e221438c94e3a9b1b8541c1bf1 without resetting the first finding, two corrections or cumulative history. All six same-time default cold/warm files were again byte-identical after correction02.
- Both original focused commands passed unchanged in this exact task worktree: python3 tests/test-agent-eval.py ran152 tests successfully with output sha256:b0dbe7a17b8c63ed785f3bae59afd15b59967271b0d9a3f8adf6ba617d532aad; tests/copier-update.sh completed real fresh generation and supported disposable updates with output sha256:e80511bdb7b5eac3eced3d1f4b1e92ce20978cd50385be2348713c38c2b22d9c. The bounded report is validation539/focused_validation/report.json in the retained external evidence directory. Authoritative validation, exact product acceptance and normal publication/retirement are still required.
- Both unchanged authoritative commands passed and their bounded capture was admitted: scripts/lint-project-workflow.sh output sha256:9f42a5f79daa3741ece2013350dfc6db1d4610d69dda7544ddb1bfc6bc6408c8 and tests/smoke.sh output sha256:f0d4f207f9ce52092ff8358fad2baa9cbd51211a32163177711aa21c33a2ede9. Product commit847cd7a6ef710524f7e6ef9ae3d1e556f40e084a contains only the reviewed six paths, and the parent accepted that exact commit against targetf88090554761e8b178340725521fe569183875ae3072e25cf83948400314ea49 with one admitted focused and one authoritative suite.
- The final lifecycle checkbox is handed to canonical closure with these provisional local lifecycle bytes; it is not evidence that publication, retirement or Issue reporting already occurred. Those post-acceptance effects remain outstanding at this note and must succeed before the parent reports the task complete. The admitted product acceptance and six completion conditions do not depend on pretending those future effects already happened. No remote push, live evaluation-provider call, host CLI change, cgroup authority or independent holdout truth is claimed.
- Canonical complete-plan.sh and finalize-active-plan.sh each exited0 after implementation acceptance and produced this checked archive with the normal index updates. Isolated local-goal publication preflight returned not_required; this is not a new validation witness. Actual publication/retirement and Issue readback must still settle before the parent reports complete.
- The locally authored closure-task wording exposed a readiness-versus-future-effects obstacle. Reviewed bounded evidence produced only .agent-artifacts/template-feedback/plan539-lifecycle-checklist-readiness.json through the normal draft command, checked digest sha256:720f19fec6fa7dce9ec70c2f8424dc79cac0e85d5f817930146fb8962d402afe. Attribution and template revision remain unknown; no tracked record, controller change, accepted general repair or efficiency improvement is claimed.
