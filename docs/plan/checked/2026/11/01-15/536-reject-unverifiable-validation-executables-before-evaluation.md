# Reject unverifiable validation executables before evaluation

status: checked
primary_invariant: Before evaluation acquires runtime or credentials or creates runs, reuse the independent verifier trust predicate on all frozen validation executable names; preserve frozen inputs, resolve portability, valid execution/verification, once-only behavior, original validation and every historical, security and external-effect boundary.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"agent_eval_verification.require_validation_executables already rejects slash-named and unavailable system executables through the verifier trusted mount/path predicate. Reuse it without changing verification or introducing a second checker.","kind":"existing_mechanism"}
  - {"evidence":"run_experiment rechecks frozen selected inputs/configurations and loads its runner before bwrap, credentials, runtime and runs creation. CLI imports both modules; a lazy import at this completed execution API point avoids circular module initialization.","kind":"existing_mechanism"}
  - {"evidence":"Unnumbered actual CLI probe using existing fake Codex and real Bubblewrap observed resolve0/run0 with4 execution records, then verify1 for ./check.sh; frozen3 records and verification output stayed unchanged. This is not real-provider or cost evidence.","kind":"bounded_prototype"}
  - {"evidence":"evals/README declares root-only tooling, existing TOOL_SOURCES includes both modules, and known CLI/direct API callers and immutable benchmark copy were mapped. Full test-agent-eval.py covers Codex and offline Go run/verify/compare; keep benchmark/template bytes unchanged.","kind":"existing_mechanism"}
completion_conditions:
  - Actual run CLI rejects slash-named and unavailable trusted-system validation executables before missing bwrap/Codex/auth can matter, preserves frozen records and creates no runs, while the complete existing evaluation suite proves valid fake-Codex and offline Go run/verify/compare behavior.
completion_witness_map:
  - {"condition_sha256":"sha256:0b94a43e842e081a9146719c040ce6daabe552d318000c0b9da84dc6c4be1460","witness":"python3 tests/test-agent-eval.py"}
write_scope:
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
  - docs/plan/checked/2026/11/01-15/535-complete-conditional-case-median-intervals-with-governing-pins.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Before runtime/credential acquisition or runs creation, reject validation executables the existing verifier cannot trust; reuse its predicate and preserve resolve/frozen bytes, valid run/verify/compare, once-only behavior, verifier policy, backend, benchmark/template, permissions, history and every mandatory validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:53b5671887a5eca8d9c88046ac337b334b0470df6bbe22ee8d5933045dba359d","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 検証できない評価をモデル実行前に拒否する

## Decisions

- Reuse require_validation_executables after frozen/configuration rechecks and load_runner, before bwrap, credentials, runtime or runs. Lazily import verification inside the completed execution API and translate only VerificationError into existing ExecutionError. Leave verifier policy/recheck and all backend authorization precedence unchanged.
- Change only the four declared root-only paths. Do not alter generic template, frozen benchmark source copies, schemas, comparison owner, manifests, provider/account/payment settings or execution-controller adoption. Existing source membership already includes both modules; retain unknown scope-candidate correspondence.
- Migrate the current late-path consumer test to the earlier rejection contract, without dropping path protection. Prove path and unavailable-name refusal with missing runtime/auth, no runs and frozen-byte preservation; keep a genuine failing-before/passing-after witness and actual changed CLI smoke. Run the whole existing evaluator suite.
- Parent owns serial managed authoring/publication, adopted-controller execution, independent exact-target clearing review, original focused and lint/smoke in its own locked task environment, acceptance, completion/archive and publication/retirement. No helper implementation or visible tab is needed for this single bounded slice.
- Preserve source534 replanned, source521 diagnosis, source478 retained_non_runnable and refused-operation non-retry, all eight obligations and cumulative known/unknown history. Reflect only accepted limited Issue15/17 evidence; cgroup/cache, holdout, live comparison and practical effect stay incomplete.

## Tasks

- [x] Publish the checked implementation plan through its exact managed authoring task, then prepare and admit the serial parent-direct product execution with a genuine review route.
- [x] Reproduce the consumer regression before correction, reuse the verifier predicate before runtime acquisition, update root-only usage/changelog, and exercise actual changed CLI plus the complete declared suite.
- [x] Obtain exact-target independent clearance and unchanged mandatory validation, commit/accept only the reviewed four-path product, then complete/archive/publish/retire normally and reflect proven Issue evidence.

## Validation Notes

- Decision audit and feasibility stayed unnumbered. Parent directly reviewed current execution/verifier/caller/source-membership and existing fake-runtime fixtures; actual late-refusal probe observed four completed execution records before verify refused the slash-named validator. No live provider comparison or cost was measured.
- Previous535 accepted publication cc006765b7d77af2a02dafc2106c8eb86b1616de retired its exact task checkout/branch and maintained current-work selects the next authorized requirement with old obligations retained. Issues15/17 were exact-readback updated without closing whole conditions.
- This authoring task uses its own locked Python3.13.2 environment. An initial --allowed-root argument incorrectly named a repository path; the existing placement check refused before task creation. Source was read and the installed private default was used; no permission or repository-path mode was changed.
- First unpublished authoring lint exited1 after1554.17 seconds; smoke did not start. Of755 validation-tools cases, changes.py307 failed the positive fixture because the tracked provisional index was copied but the untracked536 plan was absent. Keep the original tool-rendered failure sha256:6c706b54686d80218c57814bc3d9f60fc7f1155a40d850a1316eed0f30b17652 and selected primary OMP entry3fdc3734. Separate raw process streams and stable whole-live-session acquisition remain unavailable; the latter refused input-changed.
- A bounded independent built-in reviewer confirmed the source mechanism at changes.py272-298 and distinguished authoring from published implementation at workflow188-189/205-206. Runtime checksums/status were parent supplied, not independently OS-authenticated. The named native capability resolution started no process; this auxiliary source assessment is not named-profile execution or a formal product receipt. Parent retained the authority interpretation and did not initialize a fictitious536 execution, reopen accepted535, classify a product repair or change code/validators.
- Under the original authoring task, the parent staged only the same intended plan/index bytes so the existing tracked-name overlay can include the plan. After that actual input-membership change, the original positive/negative consumer passed as one targeted diagnostic in2.307 seconds. No fixture, check, requirement, write scope or validation authority was weakened. Full unchanged own-locked lint/smoke must still pass before authoring publication; product implementation remains unstarted until normal published-plan admission.
- On resume, the subsequent authoring capture had only a partial lint log, no terminal report and no smoke output. Its retained bytes are sha256:de8e591c785b8216678ce3964a697a44d751a67c6370983ac33b825626fc04f6; the exit status and interruption cause remain unknown. A bounded task-cwd process snapshot found no remaining task process. The same managed authoring task/owner was resumed without environment changes. Preserve both the earlier diagnosed failure and this incomplete attempt; rerun the unchanged required pair into a separate exclusive capture before publication, with no product-validation credit or new536 product genesis.
- The exclusive resumed authoring capture completed the unchanged own-locked pair: scripts/lint-project-workflow.sh exit0 and tests/smoke.sh exit0, combined wall1653.19 seconds. Report sha256:ada8677675f734c88460fae49e2774c9ea7581e9231b5649e4005e5e669ff624 binds both output digests and the pre-validation plan/index bytes. The original137 evaluator tests passed; smoke environment/fixture warnings remain recorded. This authoring proof neither counts as536 product validation nor changes either prior attempt's outcome.
- Authoring commit742208334681ae12b1614ec500a09a050788c153 was published to local dev with its exact checkout/temporary branch removed. An initial shortened accepted-commit argument was refused; the same exact full object id was then admitted. Product work started only in the newly prepared536 checkout, with a fresh schema8 genesis and genuine native route admitted before its first product edit.
- Initial empty-target assessment was refused without a journal event. After the route/execution gate permitted the initial consumer-test diff, the same source/requirement assessment was admitted against that actual target before code correction. The original suite rejects CLI selectors; that diagnostic invocation tested no consumer and is not regression evidence. A separate import-loader diagnostic then observed both real consumer failures: missing bwrap and missing Codex masked the invalid validators. Those same two tests passed after the six-line predicate reuse.
- Independent actual CLI smoke exercised path refusal with absent runtime, an unavailable validator in a later frozen case with absent runtime, and that later-case refusal with missing Codex/auth. All three resolved0/run1, preserved the exact three frozen records and created no runs. Output sha256:db736135ef27106a835563e304bb92d9eb9190d13616c14cacf24418f74d7635. No live model or cost was measured.
- Final four-path target sha256:db06a7827419d4b615f289e2beee58207d2ebbc10a3097a6434dd24b34e652b2 received one genuine independent native REVIEW-VERDICT:none, separately admitted by the unchanged controller with canonical reviewer uniqueness. The reviewer read source only and ran no project code. Auxiliary authoring source assessment remains advisory and is not a second formal product review.
- The exact-target focused capture passed all138 evaluator tests, including valid fake-Codex and offline Go run/verify/compare, in224.286892847 seconds; report sha256:62e20e482b0b3aaef5cf3b45528b6cafbb84551bd3a84fd9bac48aee9bd59b0f. The original own-locked lint/smoke both passed in1675.115992962 seconds; report sha256:15040dbaf1596b3e5286ce5a956be42f4352dc9be629a21e4dd45b35b2e50c1f. Both captures bind this genesis and target. Smoke backend=fallback and fixture/environment warnings remain recorded, not suppressed.
- Product a80b54981becbbbd450d315260ce4601a294ad3a contains only the reviewed four-path diff and was canonically accepted. One actual correction start/completion and one formal product review are recorded; no formal failed validation, diagnosis or reconstruction occurred in this536 product run. The earlier authoring failure/incomplete attempt and non-effecting command preparation errors remain separate.
- Completion preparation preserves every requirement, original validation, root-only boundary, old534/521/478 stops, eight obligations and known/unknown history. Normal completion/archive/publication/retirement and exact-readback Issue15/17 reflection are the final parent operations; their actual publication and remote observations are reported separately, not inferred from this preparation. No push, account/provider/payment change, endpoint probe or controller adoption is authorized by this acceptance.
