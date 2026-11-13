# Retain known declared tuning use across exact-content case ID renames

status: checked
primary_invariant: A known declared tuning-use association survives metadata-only case-ID changes when all four frozen input digests are equal, with strict source-bound optional metadata and existing holdout rejection; preserve immutable cases/history, legacy unknowns, source rechecks, actual provenance and authority without claiming authentic use or independent history.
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
  - {"evidence":"Three real current resolve calls0: same-ID declared use gives used_for_tuning; metadata-only renamed case and absent selected history give declared not_used. All task, acceptance, fixture-tree and validation-command digests are identical. Actual receipt ab9629bdd00ded6fac796cddbc07d06d58531d3c08f7646b6da974933694d1a1; no model ran.","kind":"reproduced_defect"}
  - {"evidence":"Existing offline declare_tuning_use rechecks original frozen context and execution identity before emitting a pinned immutable union. Parsed and frozen coding/read-only cases already carry all four input digests. Reuse that original source, strict bounded declaration parsing and three-record rederivation; no new registry or runtime is needed.","kind":"existing_mechanism"}
  - {"evidence":"Three actual isolated comparator calls0 preserve existing holdout_used_for_tuning rejection only for the used status; synthetic recommendations stay insufficient_evidence. Receipt282b973b2cd1faf91279a0f4ac35daa95fb29a9af91a9fb747760ea4babf5938. Shared comparator, backend and installed template need no changes.","kind":"existing_mechanism"}
completion_conditions:
  - An optional case_content_identity holds exactly four original frozen task, acceptance, fixture-tree and validation-command SHA-256 values. The existing offline producer derives them from its rechecked original case/run, not a future case. Malformed content refuses before output; absent legacy metadata remains unknown and readable.
  - Keep conservative same-ID matching and also carry selected declared use across an ID-only rename when all four input digests match, producing used_for_tuning and the existing rejection. Preserve cases, prior declarations, frozen records, source/pin rechecks and legacy no-selection behavior with honest actual code provenance; missing identity never proves independence.
  - Existing Codex/offline-Go fixture paths emit from retained runs, pin separate manifests, resolve/run/verify/compare renamed identical inputs and retain holdout rejection. Exercise changed/malformed/missing content and source drift. No live provider, new grader/backend/controller, authority, payment or old stopped-operation replay occurs.
  - The unchanged complete Copier suite passes Root, fresh and all supported update paths with project-owned code, policy, configuration, plan history and validation preserved. Keep evaluator Root-only, generic comparator and template unchanged, no new module/inventory or external effect.
completion_witness_map:
  - {"condition_sha256":"sha256:936528c705f264fe5d38274ebe13642c2412f2afa5407c94fe02d0088ba50d6d","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:05b6d86f7c2884bf28e7c669b36549ce015d695430fbb0ad53a5c5ff083a16f4","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:7e6fb7e3f4ab7100c1d7920eb1c8d38b089948713c12fdeaf3c6a9a0c05c8fc6","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:915968f76cbac41d332d234fb49c5355d765e28355bec99f7b464974ede8a9c1","witness":"tests/copier-update.sh --require-copier"}
write_scope:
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
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/project_workflow/agent_eval_read_only.py
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - scripts/check-copier-template.py
  - tests/copier-update.sh
  - docs/plan/checked/2026/11/01-15/539-bind-declared-tuning-use-to-frozen-evaluations.md
  - docs/plan/checked/2026/11/01-15/540-bind-grading-sources-to-fixed-baseline-comparisons.md
  - docs/plan/checked/2026/11/01-15/565-align-fixed-go-chat-completions-endpoint.md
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
focused_validation:
  - python3 tests/test-agent-eval.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Carry known declared use from its checked original frozen inputs to a byte-identical metadata-renamed case through the existing producer, pin/freeze/recheck and comparison rejection. Preserve legacy/history/source truth limits and authority. Actual local consumers, genuine exact-target review and all focused/lint/smoke pass before accepted local commit/publication/retirement; no whole-Issue claim.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:48ad00b7ee97d87355c4a7f36986cb82c68f2712cb2df8b7b8024bb329c4b023","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 同じ入力の利用申告をcase ID変更後へ引き継ぐ

## Decisions

- Tier2 high-risk/low-ambiguity serial parent_direct, one indivisible known-use/content binding invariant, one acceptance and five exact existing Root-only product paths. Preserve accepted565 lineage, original canonical reviewer registry, known110 corrections/15 diagnoses/201 formal reviews/8 reconstructions/224 requests, unknown history and all eight obligations; no legacy reset or writable delegated worker.
- case_content_identity means only the optional record of four original frozen input SHA values attached to an operator declaration, never authenticated use, semantic equivalence, complete history or independent status. Preserve declared_only=true and old metadata omissions; derive new emissions only from original rechecked context.
- Reuse existing schema1 bounded declaration shape with a strict optional four-digest object per use. Retain existing ID matching across versions; additionally compare all four input values for selected content. No manual alias registry, new artifact discovery, missing-data imputation, fallback or new comparator/schema family.
- Preserve original source/frozen/run identity checks, declared unions/deduplication and prior immutable artifacts. A legitimate source-code provenance change stays actual, never a forged old SHA; an old record that cannot pass current rechecks is not accepted through another path.
- Use meaningful behavior regressions and existing actual Codex/offline-Go fixture consumers; no new fixed benchmark cases, model evaluation or copied-source/wiring tests. Reuse unchanged full evaluation and complete actual Copier witnesses, original own-task locked lint/smoke and genuine independent native clearance.
- Evaluator tooling/docs are explicitly Root-only with existing registrations; no template counterpart is introduced. Generic shared comparison and its installed delivery/authority remain unchanged; do not expand scope from diagnostic candidates.
- Main owns interpretation, all integration, validation acceptance, exact reviewed product commit and canonical acceptance. Tasks end with actual implementation acceptance. Completion/archive, closing commit, managed local dev publication, exact checkout/branch retirement and fresh exact-effect Issue reflection are separate mandatory parent closure operations, never checked as future facts.
- Keep all original Issue46/15 conditions, including actual tuning use, complete history, missing-history refusal and protected independent holdout. This component is only the necessary stable-input link. Reassess and implement remaining grounded requirements afterward; no code push, controller adoption, provider/account/model/payment change or held service operation replay.

## Tasks

- [x] Publish the checked authoring plan/index and retire that direct task; prepare this exact plan checkout, restore original adopted history and admit genuine native route/execution authority before product writes.
- [x] Implement strict optional original-input metadata in existing declaration validation/emission and known-use matching; cover renamed equal inputs, unequal/malformed/legacy data, source rechecks and immutable history in the existing actual consumer suite.
- [x] Run bounded real local smoke through original/renamed declarations and existing holdout rejection, retain honest no-selection/provenance behavior, then update usage/changelog without new cases, modules, template evaluator or authority.
- [x] Obtain exact-target genuine independent clearance, every declared focused and unchanged authoritative command in the own locked environment, then commit only that reviewed product scope and record actual committed implementation acceptance.

## Validation Notes

- Current owner directs autonomous original-Issue development under the existing Orca run, exact evidence-bound checks/closure and closed finished role tabs. No additional provider evaluation, code push, control adoption or requirement deletion is inferred.
- Actual original-ID/history and isolated guard captures remain in go-current-endpoint-private/issue46-original-id-and-history-probe-1. These are synthetic and declared-only; the original fixed cases and all owned fixture-root cleanup were verified, and no real historical use was fabricated.
- Full decision audit and advisory referent contract are local ignored artifacts under this authoring task. The record and condition are proposed/inferred; actual use, complete coverage and operational independence stay explicitly unknown. Advisory checks provide no independent semantic or product review credit.
- Ruff textDocument/references is already unavailable (-32601) in this repository; bounded literal mapping found only the existing Root CLI wrapper and definitions/execution callers. Signatures and CLI wrapper need no change; update actual consumers without aliases.
- Two draft-registration refusals were literal definition/concrete-text mismatches before any product or numbered-plan effect; exact sealed text was restored with semantic facts unchanged. Preserve those captures; no formal validation failure, diagnosis, reset or product success is inferred.
- Orca task_fe84d2555626 tracks the original holdout boundary under run26c86e4b5a0b. No new visible agent tab or writable helper was opened. Completed Issue47 mapping checked only its original first marker; the other two and parent full conditions remain open.

- Actual authoring capture dd5ada017cbcf440c5e7a072896fc7a54db51cf9b44438dc41b60d6e0ae4e768 ran the original plans-only gate, scripts/lint-project-workflow.sh and tests/smoke.sh in this direct task's own locked environment, all exit0. Main matched all nine stdout/stderr/log digests and the unchanged pre-notes plan f352ade90ebe0e0a8a38609276b94fea3b202aee88a6de6c448eed059644308c; log digests are e7b846e77c7b588f0a1a7c303ee7b4ea2359bd6a3c8518e986f28d8e891ab183, cabcf6ba3ab9ded08478fd00182e064bb55237dc91c522103c02ebff52e19207 and 8fe7eb3f85121f9565431de84ee7c877e652465f664554117c931fe654d12b88. Expected negative-fixture diagnostics, fixture environment warnings and smoke backend=fallback remain visible; external transcript and Codex hook sources are missing, not reconstructed.
- The existing read-only parser conflates metadata case_id with its separately declared fixed task_id. An actual bounded resolve probe accepted the original case and rejected its metadata-only alias, exit0 and exit1 respectively; parent receipt85ed708ff1d8958299de44c9a65d8eaa62db147a4ef25716c1d65075c5f6c81f retains the exact refusal.
- Within the already declared definitions path, validate metadata case_id against the definition location while selecting the original frozen task assets, manifest, protected sources and read_only.task_id through the separately validated task_id. Keep the existing closed TASK_SOURCES allowlist, source pins, synthetic-only bundles and no-write authority. Select trace schema2/3 and the fixed manifest from the actual task_id; a metadata alias must neither bypass reviewer-trace requirements nor admit an unapproved task.
- Execution and verification already consume frozen read_only.task_id, so this method requires no sixth product path or new task bundle. Parent method review78cce734a084f29210f1f4e891e5113d1e303f6efd4baf8968bde9e83ff7f9e7 preserves all five paths, the invariant, completion/acceptance conditions, safety and validation authority; actual renamed Codex and offline-Go consumers remain required.
- These are post-validation authoring journal notes, not product or review acceptance. Canonical checked input35bc4a472de825ba5d2eca6ed227682cf72a7282557e68e5544b95f9e657866b and every substantive plan field/task remain unchanged. Run the narrow completion gate, commit only this plan/index and normally publish/retire this direct task before creating the separate implementation checkout, genesis and genuine native route. The isolated local-goal publication preflight returned not_required/exit0; no code push or model experiment is authorized.
- Genuine original-account native route dispatch/collection/admission and the pre-product execution gate returned0 under schema8 genesis7983b07a6c5b0c4a87e8efbadf895d5c13974ddb16a6757f92758318a39a5afe, adopted controller2b212a2 and original policy/registry. All prior known/unknown consumption and stopped obligations remain; the route is not product clearance or observed provider-resolved model identity.
- The first additional local-smoke invocation supplied unsupported test-name arguments; the existing whole-file entrypoint refused before build_suite, exit1, output35c7eba5d17d0c8a128f9bab7d14e43dc36909eedf62ba762aee65acd9527088. Parent retained invocation-refusalb85067bf38587b2b943929ec7c237672d4d69d842897202259fe004964881afe without changing that entrypoint, a mandatory command, code scope or any execution history.
- Ordinary unittest loading of the same eight existing consumer methods then ran all eight without skips/expected failures, exit0. Capture10e4b3fd3bb81add819958b619e9ae37ffd36ef5c875c70408b54999dcfbffeb and complete output3cbf5291cc965e32f4521701844a59e1859e83d17180d9351e412d0d2fc996fb prove four-input equality/mismatch, legacy/name conservatism, malformed/duplicate declarations, input pin refusal, actual fake-Codex and offline-Go renamed run/declaration/verify/compare, immutable history and aliased reviewer-trace missing-telemetry rejection. This is additional local smoke, not the unchanged full focused command, authoritative validation, actual provider use or whole-Issue acceptance.
- Two native-review preparation refusals occurred before inference: missing reservation3976ebb73648f67f6c48effb09044f88a8844fbe3b17433d48112902ebba6cb0, then group-writable own input42f14b3db24c7a20a2c659e69c8da0826c39472540130ad1e08426e7732ccfc8. The parent recorded assessment8558735cf73e3665a05989fd91dea55a6dc733c9965897c73a684ea5606a4ab1 and reservation2831def43968fbc061f2a821563e769745f93a1834c88432641d68e788397e2d. Only this new owned input was tightened0664 to0600 with identical35bc4a47 bytes; old542 and all stopped sources remain unchanged. Reuse of the same unstarted reservation/dispatch did not reset a review or create a successful inference claim.
- Genuine native product R1 then returned REVIEW-VERDICT:none for exact five-file targetf41a45c74aebd12b4d7638f82a37e97bfb51137cfa1df546f507deaccc1821b9. Primary transcript final line473, actual manifest and receipt were collected and admitted through the unchanged controller and original reviewer registry. Parent clearance d1d2aafd796e07250039fd3e38b4b5b5a0f34351bb37e1dff447815a7c10df4c binds reviewer session7d944b021a692149ed3d966205fbc0ac66eaf3f6b480f4c31258f73d0ec05518, the original genesis and all eleven specifications. Reviewer write_scope was empty and code/tests were not executed by that helper; not_observed identity fields are retained without a named-profile or provider-resolved-model claim.
- Complete original focused capturef3b2b33abf5fb95baddfc56e7e86c9eff73d58cc9d22921c6ab470fd5047911a returned0 for python3 tests/test-agent-eval.py, all173 tests, and tests/copier-update.sh --require-copier, actual Root/fresh/all seven supported update consumers. Full outputs9520bb79eaaeb3524313657e64a49d2aefc1259c3fe94ffe4aaf62e54dcbec5f and20ab23c0138d07771fe5ebdc4a0b654b99d96755c5ddebcc3149997a649b6444 and all six stream hashes were independently checked; focused_validation was canonically recorded0.
- Unchanged authoritative capturefde8ea377e74072e4158c4365ee1097898e799ebe655fa2285b35f06265b78ab returned0 for scripts/lint-project-workflow.sh and tests/smoke.sh in this exact task checkout's locked environment and same cleared target. Full outputs28136d5d0a97875fa3ff6609746482f26a12277a7cc1bcf3b5cf3b85979be669 and4258deb76a205877d8c7427c9abaf4e169e4a16921be0656304e2f80d502fb2e and all six stream hashes matched; authoritative_validation was recorded0. Expected negative security/policy fixtures, fixture-only VIRTUAL_ENV warnings and smoke backend=fallback remain visible, not suppressed. Parent validation captures explicitly lack external transcript/Codex hook sources; the independent review has its own actual primary transcript.
- Parent all-original-validation proofb8f2da87ef339c6a5f7c9f46d5e0bdbd18211a52a21bccec3653cecd757acbfb precedes the product commit. The unchanged canonical source reader rederived the exact target and all specification bindings before staging. Only the five declared product paths were staged and committed as b624cee37f875b76cff83d3958723a4802bee2e8; no lifecycle file was in that commit. The original controller accepted that actual committed source via implementation_accepted0; acceptance proof09ee78137ccd2c266bb2b720b8a0ddb1a840a9597fb0d28bd44aaad480446c96 retains every actual command result and the empty-write-scope independent helper.
- The four original task texts are unchanged and checked only through actual implementation acceptance. Separate parent completion/archive, closing commit, managed local dev publication and exact task checkout/branch retirement are still pending at this journal entry and gain no future-fact credit from those task markers. No code push, current-account/model/provider change, live model evaluation, shared scope change or new visible agent tab occurred.
- Original Issue46/15 requirements remain intact: declared-input continuity is implemented, not authentic tuning-use tracking, complete history, missing-history proof or protected independent holdout. While full checks ran, separate read-only Issue44 work mapped accepted cache behavior and checked only its original second marker; resource enforcement/final integration and the parent remain open. Source-location and existing delegation observations do not complete cgroup support or expand this five-file product scope.
