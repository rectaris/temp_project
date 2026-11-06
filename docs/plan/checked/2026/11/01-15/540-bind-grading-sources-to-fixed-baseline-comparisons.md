# Bind grading sources to fixed baseline comparisons

status: checked
primary_invariant: An opt-in binary grading contract must link frozen expectations to verifier-owned observed source identities and withhold fixed-reference indices for differing or missing selected conditions, preserving legacy semantics, actual code provenance, immutable history, coverage, adoption and authority without invented grades, weights or authenticated-source claims.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - harness_evaluation
  - harness_profiles
  - template_workflow
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At accepted80dcc41c, ten real Root/shared CLI invocations from existing synthetic fixtures produced all five fixed-baseline indices, retained opaque reviewer provenance and reference bytes, made rubric mismatch undefined and refused an incorrect raw report SHA before stdout. No model/provider ran; next-canonical-existing-cli-80dcc41.json retains actual output.","kind":"bounded_prototype"}
  - {"evidence":"Independent validation already carries current verifier code_digest and sandbox_runner_digest; read-only validation also carries grader_digest. build_observation derives judgment provenance from checked validation. These facts can produce typed actual grading_identity rather than echoing a frozen expectation.","kind":"existing_mechanism"}
  - {"evidence":"Root _write_resolved already builds a named schema2 protocol and freezes the actual shared comparison_command digest; existing recheck_resolved rederives three records before run/verify/compare. Optional source metadata can use that path without editing case or historical bytes, launching a new scorer or changing backend APIs.","kind":"existing_mechanism"}
  - {"evidence":"The existing comparator validates raw cohorts, per-case acceptance/rubric/baseline and environment conditions, then calculates separate binary quality, elapsed, cost, intervention and completion indices. Extend its existing comparison conditions; Boolean required-check grading has no numeric criterion weights and the existing aggregate uniformly counts all cohort records.","kind":"existing_mechanism"}
  - {"evidence":"Both governing-source catalogs actually pin the Harness Evaluation policy, so the exact twelve-path scope includes their matching content_digest refresh. Existing actual installed Copier baseline consumers and the default registered evaluation/comparison/Profile suites are reusable; no new test file or registry is required.","kind":"existing_mechanism"}
completion_conditions:
  - grading_selection=builtin_binary freezes a bounded schema2 grading_contract with every case, verifier/runner/applicable read-only grader/comparison digests, Boolean acceptance, nonnumeric criterion weighting and uniform acceptance_pass_fraction. Invalid selection or identity refuses before output, with no source/history mutation, new grader or external authority.
  - Independent verifier-owned validation produces typed per-run grading_identity from its checked actual code/runner/read-only grader values, not from expected frozen metadata. Existing three-record rederivation rejects selected source/contract/protocol drift before runtime/auth/runs and during verify/compare; current source, evidence, once-only and safety checks remain intact.
  - Root/shared JSON/text retains all five raw metrics and matching indices. Different or missing selected contracts/observed identities yield undefined fixed-reference indices with reasons, not imputation. Malformed, contradictory or cross-case identities refuse before stdout; preserve coverage, bounds, critical failures and ordinary adoption.
  - Permanent Codex schema1 and offline-Go schema2 execution consumers opt in, freeze, run, independently verify, emit actual identities, save a real report and exercise matching plus changed/missing fixed-reference grading through real CLI calls. Retain failures and unknowns; no expected-record echo, mock wiring or source-text substitute.
  - No selection adds no grading fields. Same-time cold/warm protocol and matrix bytes stay original; new experiment differs only by mandatory actual comparison_command digest. Never fake old SHA equality. Preserve history, unchanged-input old JSON/text/paired/baseline outputs, tuning-use, cache, credentials, once-only and unknown grades/weights/truth.
  - Existing Profile adoption and rollback retain exact old comparison-report bindings; governing changes retain reassessment_required rather than automatic selection. Preserve project-owned selections, unrelated governing inputs and current permissions while refreshing only the two Harness Evaluation policy catalog digests.
  - Original real Copier passes fresh and all supported installed matching/mismatch/legacy consumers. Align Root/template policy and only its catalog content digests; preserve project-owned code/config/history/validation, unrelated governing inputs and selections. Keep evaluator Root-only and backend/control/external authority unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:2aa621fadf02e20db8170d4ded0e55dbd96600e1450b0d1e6569545c16377d31","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:c9109a7a4c35dab82d53fbd8c1a9c0342dcacb6b4b2b3dd31ffbba16f41356a8","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:eecb544f84ecfda52b113173791c1980c5ccbf16b44a6e824e4599761c37f6f6","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:846c3c7967d50f4b2b6f5b1d74f3f0351f8ac373b27d2c260bbb7f8fe0b6a6cf","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:d7add27fc423619202808325c06c7ae2fc11678d45f1c5e207c13cceef2a7a42","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:2927aede8b2067d559d6a45c3501bd6d84c40e7c743b947a114c48c602cc5a00","witness":"python3 tests/test-harness-profiles.py"}
  - {"condition_sha256":"sha256:7013d02c3819daa3952a123fde47f2019eab85357db7d380ba456168d297ab4b","witness":"tests/copier-update.sh"}
write_scope:
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_verification.py
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-agent-eval.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/agent-eval.py
  - scripts/compare-harness-runs.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_read_only.py
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - tests/test-harness-profiles.py
  - docs/plan/checked/2026/11/01-15/539-bind-declared-tuning-use-to-frozen-evaluations.md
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
  - docs/agent/SPEC_HARNESS_PROFILES.md
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 tests/test-harness-comparison.py
  - python3 tests/test-harness-profiles.py
  - tests/copier-update.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Complete opt-in frozen binary grading sources through independent Codex/offline-Go validation and actual identities to honest Root/shared fixed-reference JSON/text matching or incompatibility. Preserve legacy data/output, actual code provenance, immutable history, coverage, critical/adoption/Profile boundaries and authority; invent no grades, weights, authenticity or complete closure.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9ff2dcd5c1076d8d07f52ed406c24423b6170c5f5037d709de4fe0de4274873f","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
integration_gates:
  - Publish this checked product-changing plan through normal managed authoring before product edits; then admit fresh serial parent_direct execution with accepted539 lineage, original registry, current policy, genuine route, exact-target preflight and independent clearing review.
  - Preserve all seven completion conditions, one acceptance, four focused and two authoritative commands, old source/candidate/finding/stop history, observed94 corrections/13 diagnoses/161 reviews/8 reconstructions/174 requests plus unknown consumption and eight obligations; no count-only reset or legacy reopening.
  - Do not add another grader/score ledger/comparison engine, numeric scoring or arbitrary weights, installed evaluator, backend/control changes, provider/account/payment/endpoint/cgroup authority, refused-operation resend, host CLI change, runtime repin or remote push.
checked_summary_ja: 採点由来を固定基準比較の条件へ接続する

## Decisions

- grading_selection is an optional Root experiment input whose only value is builtin_binary. It requests recording of existing built-in pass/fail grading metadata, not a new scorer, numeric grade, weight choice or adoption authority. Absence adds no grading fields.
- grading_contract is one bounded frozen declaration with selected per-case verifier, sandbox runner and applicable read-only grader source identities, existing comparison digest and the existing Boolean acceptance and uniform cohort acceptance_pass_fraction rule. Treat numeric criterion weighting as not applicable to this selected Boolean rule, not an observed zero or proof about other rubrics.
- grading_identity is the per-run typed record derived from independently checked validation code/runner/read-only grader digests. Keep expected and observed instances separate; never copy frozen expected values to fabricate observed execution. File identities and arbitrary supplied records do not authenticate complete source/runtime closure or real-world truth.
- Apply optional contract support only to named schema2 protocol/report/observations. Reuse existing strict bounded readers, identifiers, evidence matching and source rechecks. Malformed or contradictory/cross-case selected metadata refuses before stdout; legitimate missing/legacy-side identity remains unknown and makes selected fixed-reference indices undefined.
- grading_contracts_match is the condition for defined selected fixed-reference indices: both declarations, case coverage and typed observed source identities must be present and equal under the same existing binary/aggregation rules. Keep raw observations and all five metric denominators visible; never parse reviewer_provenance text as scorer version, discard failures or change ordinary critical/adoption outcomes.
- Keep existing Root/shared ordinary, paired and legacy fixed-reference output bytes for the same old inputs. Preserve no-selection cold/warm protocol and matrix bytes and all historical files. In newly frozen experiment records update only the existing comparison_command digest to actual changed code; never fake old fingerprint equality or admit obsolete current-source evidence.
- Keep Root-only producer ownership and generic shared comparison. Update Root/template Harness Evaluation policy together, refresh only their registered content_digest values in the two existing catalogs and preserve unrelated governing inputs and project-owned Profile selection/reassessment behavior; add no registry or automatic selection.
- Parent owns serial high-risk Tier2 integration, actual real-CLI smoke, independent exact-target review, original focused/full checks, exact product acceptance and normal archive/local publication/retirement. Use the already approved private b8ed2.0.15 runtime only in validation-child PATH, leaving host bytes, fixtures and all guards unchanged.
- Local accepted code and evidenced Issue children are the goal, not remote code publication. Normal closure, publication/retirement, Issue exact readback and autonomous next-goal selection remain parent lifecycle operations outside the all-product-tasks-complete checklist; none may be skipped or reported before it happens.

## Tasks

- [x] Confirm published-plan and fresh parent-direct admission, accepted predecessor lineage and current unchanged authority before any product write.
- [x] Implement the complete optional freeze, independent observed-source transport and existing fixed-reference compatibility path across the exact twelve product paths without new grader, weights or control authority.
- [x] Exercise permanent actual Codex/offline-Go producer-to-reference consumers, Root/shared JSON/text normal and assumption-breaking cases, honest old-data/provenance compatibility, existing Profile bindings and real updated installed consumers; finish aligned policy/catalog/usage/changelog changes.
- [x] Obtain genuine exact-target clearance, every original focused and authoritative command and committed exact-product acceptance; retain any refusal or formal failure through the installed gates rather than narrowing the witness.

## Validation Notes

- Accepted predecessor539 product847cd7a6ef710524f7e6ef9ae3d1e556f40e084a and local publication80dcc41c6953c1b2376e759232ce24a1939b5d3f completed normal retirement; Issue15/17 exact readbacks retain whole incomplete conditions. This is a distinct grading-source compatibility requirement, not reopening accepted539 or any stopped run.
- Actual post-retirement current-work returned select_next_authorized_requirement with no remaining539 tasks, known94 corrections/13 diagnoses/161 reviews/8 reconstructions/174 requests, unknown historical consumption and eight retained obligations. Source537 remains replanned; 534/521/478 and their original evidence/unknown effects remain stopped or non-runnable under their own bindings.
- Unnumbered actual existing-CLI observations are retained externally as next-canonical-existing-cli-80dcc41.json, sha256:12c7c3717a47a576621c8ab44ef9e01d613f37fee7031a3eae05e109783802d9. Existing five binary indices and rubric/pin refusal already work; opaque reviewer provenance is retained but is not a typed grading-version comparison.
- The parent audit at .agent-artifacts/decision-audits/canonical-grading-direction.md has corrected digest sha256:010edaa937d83aa13c592d9c713e856e260789067678fa4908feb3b99c46fa03 and advisory referent projectiona33b784ec53509da44c6fcf98a97295f80c4b47b93215ce1d2caf9e6a88a7971. It closed advisory without independent semantic review; product review remains mandatory.
- Before plan admission the initial assumption of six entirely unchanged fresh default files was corrected against _write_resolved1527-1545: experiment already binds actual comparison code. The earlier audite96c7cf694ae05a95846104a7ec32c8c65ea09e095ee15df7d441929075c5671 is retained as a local snapshot and draft history. Only mandatory new-code provenance may differ; this was pre-plan design correction, not formal validation failure or authority to weaken source checks.
- Checked authoring with --scope-candidates passed against exact input sha256:fa2a14aaa430a1ddaf2063a54dc4b1a2e75c726618fc9bd457b3bed8bf78bf87 before normal locked write derived plan540. It binds one requirement and acceptance, twelve paths, seven ordered conditions and all four focused commands plus the unchanged authoritative pair; semantic witness sufficiency remains a parent/reviewer responsibility.
- The actual Root counterpart is a generic forwarding entrypoint whose module.main receives the same arguments; no new CLI option or wrapper edit is needed. Both policy/catalog counterparts are declared, both governing-source registrations are covered and existing installed-source inventory membership is present; effective dynamic consumers remain unknown, so the original full checks and actual installed consumers remain mandatory.
- An earlier authoring check refused a condition text over the existing400-byte bound before any plan write. The input was compacted without dropping requirements, and a dedicated Profile-preservation condition ensures that its declared witness is actually included in the generated focused list. The original refusal capture remains external; this is not a product validation failure, independent diagnosis or authority to bypass admission.
- First unpublished authoring lint exited1 after1641.52 seconds; the separate declared smoke did not start. The existing positive early-reference fixture copied the changed tracked index but omitted the present untracked540 file. Preserve original report/output digest sha256:6ed42e0ea9d5a9749c48e41e4b472968dd6a60e545a47179d7e9d0440328d0b7 and passive membership evidence sha256:b0f0ba9a270be657df0c9f2ae5cf702fd3309a59caa550b02e6b17bbbefcbb55 externally; no product run or formal validation failure is inferred.
- An independent built-in reviewer confirmed the source mechanism with parent-supplied membership acquisition; a separate read-only scout mapped the installed authoring/product boundary. Parent checked the primary failure and source predicate, retained the final authority interpretation and accepted only causal sufficiency. These auxiliary assessments are not named-profile execution, formal product receipts or authenticated provider/runtime provenance; no fictional540 genesis, product repair classification, old539 reopening or code/check change occurred.
- Under the same bound direct-authoring task, parent staged only the same intended plan/index bytes to make the existing fixture input coherent. The original positive-and-negative consumer then passed as exactly one targeted diagnostic in2.677 seconds, exit0; private report sha256:414bdd7d49347f3810f517b1b92c9c1edcea7e2d367972cb4290514a23f1f0f0. Full unchanged own-locked authoring lint/smoke remain required; this is no product-validation credit.
- A mechanical feasibility identifier was corrected from make_observation to the existing build_observation in both provisional plan and current input. Keep the original checked fa2a14aa input snapshot and write proof unchanged. This does not alter scope, requirements, acceptance, conditions, witnesses or authority; revalidate the corrected metadata without allocating a replacement plan, and publish authoring before implementation.
- The installed canonical parser/builder and render_plan accepted corrected input sha256:a183ab62c9a9b71d074ad1bf5d598ffc37cc3ae8eeb90e056ff1abfcf04a0040 for existing identifier540; the provisional body before Validation Notes matches exactly. Evidence sha256:bae3f9f8cd37db7e193d93b6474e72d9dd62a0dfb8d2eedeadc96bf505626ec5 records no replacement reservation. The earlier throwaway call passed integer540 to the observed string API and raised TypeError before comparison; both attempts remain external under sha256:cb36296c36faf3efda35a5ae01b467170786f2631983217c5b23d9e58b115928, without root-authoritative or product-validation credit.
- The separate second authoring capture completed the original own-locked scripts/lint-project-workflow.sh and tests/smoke.sh, both exit0, in1790.40 seconds total wall time. Report sha256:46a717290482037e9315f705ee3be7aa8f2294fbdf45b90d821f14145552be4b binds source80dcc41c and unchanged pre-validation plan/index bytes. Lint output sha256:699d09b98855793faa77d1a49a8aa5787e0209bb19f918a2628b76a60445621c and smoke output sha256:7f45dc508e2f50f2a70cf6faee8d864b8e57b82b65108f7e8e464b60c8c60b2a remain private. These appended factual notes grant no product-validation credit or future implementation acceptance.
- The validation-tools suite passed all755 cases, including the previously failing positive/negative fixture. Smoke retained its observed backend=fallback and BrokenPipeError fixture output while the declared command exited0; no warning was suppressed or reclassified as proof of actual installed feature consumers.
- A reviewed local-only template-feedback draft records this repeated authoring-input omission and the scoped staging workaround, checked digest sha256:1b194e0d5f27d9ce0de188b1c9c85aa86b43b981a8a8356deec1a23c6573066a. Template revision and generic-defect attribution remain unknown; no tracked feedback record, generic repair or policy change was made.
- Published authoring1592e9534cd435d360bee7489c86e61270367f87 was prepared as this exact plan-kind checkout with its own locked environment. Maintained current-work selected initialize_admitted_prospective_execution and retained all known/unknown counts and eight obligations. Fresh schema8 genesis sha256:e1304847f39d0d8da6264eb50abff3f71fb15aa9add40a4e8c09efb631e76393 uses original canonical reviewers, adopted policycf30a2b5 and unchanged controller2b212a2f; no legacy epoch, reset or old-run reopening occurred.
- The ordinary genuine native route completed exit0 in23.74 seconds with one tool read and zero inherited turns. Its verified manifest sha256:64aaa5e648ed55dff3372768d6fb8539ad92a144ae20f89cc89677fb1b260454 and fresh session sha256:7b8d9a4e7ea4c61b54f86be09e579b3ed3355d06a37b2d4c75b5b55df11a93ec were collected unadmitted, then parent executed the exact returned review-route-check command successfully. The initial execution gate also exited0 before the first substantive consumer-test diff; this is not product review or acceptance.
- An earlier read-only route preparation refused JSON product-input reporting before any process or state write. After reading its exact route-only restrictions, parent used the supported narrower text probe with no product/private evidence inputs; preserve both preparation results separately. No backend fallback, model/configuration change, scope broadening, refused runtime resend or authority bypass occurred.
- The complete twelve-path candidate is sha256:4318905284a5382e050bdd9efe10ea74b675961088e34ac89ad72e6614bc0250. Actual standalone smoke02 passed28 CLI calls through Codex-fixture schema1 and offline-Go schema2 producers and both public comparator surfaces; the seven selected grading-boundary consumers and the actual Root Copier consumer also passed. These are bounded actual-path and diagnostic observations, not formal full-validation or product-acceptance credit.
- Actual old/current freeze APIs at one fixed time preserved cold/warm protocol and matrix bytes. New experiment bytes differed only by the mandatory actual comparison_command digest. Twelve Root/shared JSON/text comparisons against the accepted source preserved ordinary, paired and fixed-reference output bytes. Reports remain external as plan540-legacy-frozen-record-smoke-02.json and plan540-legacy-comparison-cli-smoke-01.json. An earlier throwaway warm snapshot omitted the required worker_backends source dependency and failed before comparison; the corrected throwaway source set passed without any product change.
- Exact-target adversarial preflight was admitted and the initial actual implementation correction was closed. Native review01 completed process exit0 but its1114441-byte transcript exceeded the unchanged1048576-byte evidence bound; its final response also supplied no source-review verdict. Native review02 completed process exit0 with940089 transcript bytes but its final message did not start with REVIEW-VERDICT. Both attempts were retained unchanged and settled as review_failed, not as clearing reviews, product failures or erased consumption.
- Each native attempt observed one compaction and then treated parent lifecycle work as its own task. The cause of role loss is unresolved. No transcript was trimmed, verdict invented, controller changed, permission broadened, runtime/account switched or formal validation started. The same product target and all original acceptance, scope, safety, Profile and external-effect boundaries remain binding.
- Source-review handoff: an invocation delegated to review this candidate is the independent read-only reviewer, not the parent implementation session. Its job is the complete twelve-path source review and the required REVIEW-VERDICT; it must not restore or complete the parent workflow, run repository commands or infer missing validation. The parent alone owns review admission, every original focused/full command, commit acceptance, archive, publication and retirement. This restates the existing ownership boundary and changes no requirement or authority.
- A reviewed local-only feedback draft records the generic collector diagnostic masking the underlying evidence predicate, checked digest sha256:80a958cc16c582d99d8fe16d8a7d956af780b3ef6fb04ffaadb120fe6433f551. Template revision, generic-defect attribution and the compaction/role-loss cause remain unknown; no tracked feedback record or generic repair was made.
- Native review03 completed a genuine independent source-only review with REVIEW-VERDICT none. Its exact returned parent admission command succeeded against the complete unchanged candidate and canonical reviewer registry; admitted receipt digest sha256:26add6b3dd8eed4940f2881eddf6ee2a318ff66e66718325a973ba9fc69a19a5. The first two unusable requests remain retained separately, not retroactively cleared or erased.
- All four original focused commands passed in this task's own locked environment: python3 tests/test-agent-eval.py ran154 tests, python3 tests/test-harness-comparison.py ran110, python3 tests/test-harness-profiles.py ran18, and tests/copier-update.sh passed actual Root, fresh and every supported updated grading-source consumer. The parent admitted validation540-focused-01/report.json, sha256:dd15056a52ad112e0d3cde348c48504463cb8e0ecf637594c197717c508bac47.
- Both unchanged authoritative commands passed and were admitted: scripts/lint-project-workflow.sh output sha256:8033f6f839f63005bb65b82d7f66704bd4aeeddf16ad0f15764acdd9f0161de3 and tests/smoke.sh output sha256:f443a26ea0147b0a78e6dfc7100106947cf59f4f3e1828d820bef4d8af03a410. Report validation540-authoritative-01/report.json has sha256:699314994f2f0ed95a5ecbfaea0c404fa3b360f519000e7eb55c932563fc1075. Existing expected negative-fixture diagnostics and smoke backend=fallback remain observed, not suppressed or recast as live-provider proof.
- The first throwaway validation launcher refused before creating its capture directory or starting any declared command because the parent copied a63-character runtime pin with one missing b. The actual executable still matched the original owner-bound64-character receipt. Only the throwaway literal was corrected; the approved runtime, host CLI, guards, product code and all declared commands stayed unchanged. Preserve plan540-validation-launch-precondition-failure-01.json; this was not a failed declared product-validation command or a runtime repin.
- Product commit d38700d79f99f6fe5782999818ce78562cd6c21f contains exactly the independently reviewed twelve-path patch and was accepted through implementation_accepted after every original validation. All seven conditions and the single acceptance retain their original witnesses. Canonical archive and normal local publication/retirement must still succeed, followed by fresh evidenced Issue updates; no code push, live evaluation-provider effect, numerical rubric, complete dependency closure, authenticated record truth or independent holdout protection is claimed.
