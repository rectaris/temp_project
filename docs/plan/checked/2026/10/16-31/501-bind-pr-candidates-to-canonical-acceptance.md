# Bind exact PR candidates to canonical parent acceptance and fresh source

status: checked
primary_invariant: Formal verification requires the exact PR source, product scope and candidate pre/post blob/mode changes to match one genuinely accepted parent execution with maintained independent review and complete unchanged mandatory validation, plus a coherent fresh matching PR head and finding; verification grants no apply, lifecycle or publication authority.
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/502-repair-rendered-routing-in-bootstrap-fixtures.md
task_types:
  - template_workflow
  - planning_docs
  - security
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Accepted497 seals source/tools and validates read-only workflow inputs. Real PR24 candidate passed its selected checker but independent native quality review rejected three unrelated edits. Exact private receipt sha256:5c9c785bcdea9a5c0f358b2e3ba86f7dfcf39d5832bdc50c800fb923ab9f8d5e.","kind":"existing_mechanism"}
  - {"evidence":"Existing read_state, necessity_projection, necessity_accepted_history and necessity_require_completion verified actual normally published497 and its exact committed diff without write/completion authority. Proof sha256:7101d834916d1020a5ec29cc7c25b84a52e47aa7cf715454521d4c9afafcb559.","kind":"bounded_prototype"}
  - {"evidence":"The same real accepted497 and maintained native review verified from22approved read-only snapshot inputs totaling1971427bytes, preserving executable bits within the existing8MiB limit. Proof sha256:58f96ab856ca6216e3b5b0d340fa0d1678355be0954d92274349c578a101f627.","kind":"bounded_prototype"}
completion_conditions:
  - Reuse canonical accepted-history, clearing-review, registry and complete unchanged focused/authoritative validation predicates. Advisory or auxiliary clearance, unaccepted/incompatible executions and missing, stale or changed evidence never establish formal verification or new apply, lifecycle or publication authority.
  - Match original source, exact declared product scope, metadata-only plan authoring and every pre/post candidate blob/mode to the actual accepted product commit. Interpret patch data only in a new private inert Git index; never apply to either source or ignore unrelated accepted product changes.
  - Require coherent current repository/PR/head/finding/revision/target reconciliation before a verified result. Stale source, unsafe/private artifacts, policy/control mismatch and unknown or incomplete evidence refuse while preserving source, intake state, parent ledger and every original history.
  - Actual root, fresh generated and every supported updated consumer exercise the same sealed verification/refusal entrypoint and canonical-reader dependency closure, preserving project-owned product, policy, configuration, plan history and complete unchanged mandatory validation.
completion_witness_map:
  - {"condition_sha256":"sha256:3cc5d39b8953e3b67883ae6bda58da999de661011107a89ee8c71c6a675b6e33","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:c17b073fdbe488ffcd5d9509d157b4041c930963efa30ec5a55bff6b9235bc8e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:21fb6a942630684fe21eac4db4aedcf9347d8268dfa704a09bb6e973baf9d12f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:1e7ff043bfe35eb58cbaaf94d8c44a6b1471f92a249de66ec27798e6d274e1bf","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/pr-review-repair.py
  - template/.project-agent-workflow/scripts/pr-review-repair.py
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - scripts/project_workflow/pr_review_acceptance.py
  - template/.project-agent-workflow/scripts/pr_review_acceptance.py
  - scripts/project_workflow/copier_inventory.py
  - tests/validation_tools/pr_review_intake.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/pr-review-intake.py
  - scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_execution.py
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/worker_backends.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/500-connect-pr-judgment-to-isolated-repair.md
  - scripts/create-root-plan.py
  - scripts/plan-execution-state.py
  - docs/plan/checked/2026/10/16-31/497-admit-readonly-pr-repair-validation-inputs.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and installed verification binds only the exact immutable PR candidate to genuine canonical parent acceptance, maintained independent review and complete unchanged mandatory validation after fresh head/finding reconciliation; missing, stale, tampered or different evidence refuses without changing source, histories, authority or remote state.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:dc77183060b98e83ea89ef10c6fc5117149e4a04aee6cf41b8caa04b3aa324c7","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted497 product3447bad111bba8243acb4500a08faead8acef2c8 is normally published to refs/heads/dev at 3184c60ca314bacd79813af206f130c7001bd485 with its exact checkout and temporary branch absent. Preserve every prior stop, real native call, failed partial admission and unresolved requirement.
  - Publish this coherent checked authoring transaction before implementation in its separate exact plan-bound checkout. Owner approves the proposed development and one explicitly invoked local evaluation cycle, not a resident service, remote write, account/provider/runtime switch or payment.
  - An advisory candidate remains unaccepted until the existing parent canonical workflow independently accepts exactly that product. This adapter only verifies that already accepted historical decision against the same candidate and fresh source; it never manufactures or replaces that decision.
checked_summary_ja: PR候補の同一差分と正式受入記録を最新headの確認後に照合する

## Decisions

- Tier2 for a formal evidence/security boundary; use necessity-1 parent-direct with the canonical cumulative reviewer and continuation registries. Preserve every stopped history, actual call, refused partial admission and unknown consumption.
- Implement a complete read-only verification adapter, not a new formal controller: the existing parent workflow still performs and owns independent review, all mandatory validation, commit and implementation acceptance. A verification result grants no source apply, completion or remote authority.
- Require exact canonical accepted history, genuine maintained native review and current registry prefix, complete original mandatory witnesses, exact source/scope/preimage/postimage/mode mapping and a coherent fresh live PR observation. Refuse missing current target adoption rather than installing controls or inferring approval.
- Use only a fresh private inert Git index for interpreting patch data, with no original Git configuration, hooks, credentials, network or product-code execution. Compare all actual accepted product changes, not patch formatting or a matching filename.
- Keep the existing sealed bootstrap and8MiB closure limit; add the proven canonical control-reader dependency closure and preserve executable metadata while keeping copied code read-only. Bind current verifier code separately from historical generation provenance.
- The real PR24 candidate remains exactly retained, unapplied and independently rejected for unrelated changes. Use its actual negative CLI scenario; do not rerun inference, sanitize the patch or manufacture a successful formal PR receipt.
- Mirror implementation and specification and reuse existing fresh/all-supported Copier consumer callers. Keep operational once/restart serialization as the next separate approved slice, with no resident service.

## Tasks

- [x] Implement sealed verify-acceptance input and canonical historical-acceptance verification without creating review, validation, apply, lifecycle or publication authority.
- [x] Bind exact PR source, scope and candidate pre/post blobs and modes to the accepted product commit, allowing only exact parent plan-authoring metadata before the parent source head.
- [x] Require current coherent live PR/finding/head reconciliation and preserve every unsafe, missing, stale or rejected result without modifying source, intake state, parent ledger or histories.
- [x] Exercise meaningful positive canonical fixtures and actual data-only Git/refusal paths through root/fresh/all-supported updates; mirror specification and changelog and smoke the retained real rejected candidate.
- [x] Obtain exact-target independent clearing review and every unchanged focused/authoritative witness; commit and canonically accept only this scoped implementation.
- [x] Execute canonical completion/archive and managed local publication/retirement; retain the separate one-cycle operational implementation and all unapproved remote effects.

## Validation Notes

- Owner instruction: 提案の方針で進めよ。 Preserve the complete approved roadmap; this implementation links candidate evidence to existing formal parent acceptance, not operational service startup or remote effects.
- Full unnumbered audit sha256:7eeac54d8f13ec69070cd0b8c44b42dffbfab8624a70468588208547f12e3345 and exact real candidate, independent rejection, original native/runtime/registry evidence and bounded canonical-reader prototypes stay private under pr-acceptance-operating-20261027.
- The actual PR24 selected finding was independently valid against the explicit requirements, but the exact candidate was rejected for unrelated changes at original lines96,121,148, including a classification regression. The existing selected text checker passed; it is not complete project validation or formal clearance. No candidate was applied or written remotely.
- The public PR head lacks docs/agent/delegation-policy.json. Native hook/profile byte compatibility alone does not establish current adopted formal execution control. Refuse unavailable formal prerequisites; do not copy current controls into that PR or infer source adoption permission.
- The existing canonical completion check from the pre-existing source checkout correctly refused managed write authorization. The chosen adapter instead reuses existing genuinely read-only historical-evidence predicates; it neither reopens the accepted run nor bypasses completion or task-binding guards.
- Owner selected 明示CLIで1巡 for operational proof: the existing allowed bot and PR24, acquisition/judgment/unapplied output only. Preserve the completed private evaluation and avoid an implicit second inference, resident service, settings change, push, PR write or merge.
- Provisional authoring passed both unchanged root commands in its exact task's own locked environment after staging only this plan and the canonical index. Plan, index, HEAD and staged tree remained unchanged: lint outputsha256:ae9d1e431ff29176c92f00f60fe93fc24de243c3229a0c60d81b6ab33938ef90; smoke outputsha256:640c5500340a26f078800428dd4db78c9424c945069e022842f3e71612b8225d. Complete private captures remain in formal-candidate-binding/authoring-validation-01.json; these are authoring prerequisites, not product validation.
- Three pre-effect authoring input refusals are retained unchanged: feasibility length, requirement length and read-only/write-role overlap. The accepted fourth declaration satisfies the canonical field bounds and separates immutable context from the same explicitly writable paths; no requirement, acceptance, safety, source, scope, authority or validation was removed.
- Two genuine independent High findings were reproduced and corrected within the same read-only invariant: accepted-commit diffs now disable external/textconv drivers; the shared source reader refuses configured clean/process executors before whole-checkout status, including unselected tracked paths. Real root/generated marker regressions and sealed CLI checks passed; full focused/authoritative product validation remains required.
- Product review03 returned none, but its full original external transcript exceeded the unchanged1MiB canonical evidence bound. Collection refused, no receipt was admitted, and the exact reservation was settled as failed with evidence sha256:99f98dd4d560d22427501a4704fc93ddca4ac04721ac5c6adfab6767c41890a1. Keep the complete original evidence and two admitted High findings, three actual review requests and two completed corrections; do not trim evidence, raise bounds or infer clearance.
- Fresh independent review reading method: read the original admitted plan from its source commit, all ten required normative specifications directly, and the complete current scoped diff once. Read relevant dependency ranges as needed; do not repeatedly dump entire unrelated16000-line fixtures/controllers into the transcript. No normative source, changed hunk, safety condition or review criterion may be omitted or substituted. These append-only observations do not change the protected plan declaration or grant acceptance.
- Product review06 was genuinely admitted with no findings for target9831a9f6e58fd8b15c97340b0f6025a476b2dfab5ddb07673336c6518082e906. Focused validation then ran the complete401-test execution-state suite with exit0 and the complete692-test validation-tools suite with exit1; the required Copier command and both authoritative commands did not run. Original output digests are sha256:0d2da40c1ff90f6ca293402b82e09b721a94a95c8b53e05908293ff299e6cc0b and sha256:106a836ade2bd6ffd43fa6623381ff063e4f060709e578c2eea42b3fd3d89c29. Record this failure, not a passing prefix or narrowed replacement.
- The failed focused event is sha256:0ecd724a7fb6395f5014fe0e60381564267feb72597ddb399d79160357bc9d53 and the canonical state is diagnosis_required. After owner-lease expiry during the long read-only run, prepare resumed the exact original501 worktree, branch and parent owner without environment resync; the original failed report was admitted unchanged and no validation command was rerun.
- Unconfirmed parent diagnosis evidence sha256:36259c23b44f826a68a4f8a907c36ff93f740c12a6a06fdfab61f56be520c662: test_repair_bootstrap_ignores_worktree_tmpdir_and_refuses_linked_private_parent and test_repair_bootstrap_refuses_changed_tools_and_source_overlap_before_import both fail their initial pin-tools assertion. Both copy the raw managed template, which contains spec-index.yaml.jinja, while the installed sealed inventory requires the rendered spec-index.yaml. The setup supplies external-services.yaml but no rendered routing. This is a source-based hypothesis, not independent confirmation or repair classification.
- Preserve exact failed operation python3 tests/test-validation-tools.py, observed exit1, target9831a9f6e58fd8b15c97340b0f6025a476b2dfab5ddb07673336c6518082e906 and primary invariant sha256:0fc9077eef3f2091695b4a456db00d33e4c840507cd9369b35e6ea8a835afb0e. During diagnosis_required perform only bounded parent read-only reproduction and append-only diagnosis evidence; no product correction, worker, validation, apply, acceptance, archive or repair classification before one genuine independent confirmed diagnosis.
- The fresh post-failure native source diagnosis receipt sha256:7128a8c055c980273a9bf9de0a88f987c61827ce42200aacd9c2008842fba01d traced the missing rendered fixture input. Parent confirmation verified the complete original8741-byte capture ends in exactly those two failures, resolved the raw-template alternative against the Copier installation boundary, and recorded confirmed diagnosis event49542cdeb81d72bc846bdf87ce48045948ce1909f806346faec4c54eeb95e3eb. The source is now permanently repair_required at classification3fc72520f9372eb716d38f3ddad5c968646a3f72c3212a67ee4702890bace026, not reopened or accepted.
- Plan502 is the exact separately classified two-path fixture repair, with unchanged authoritative lint/smoke validation and one unchanged protected source invariant. Keep every original source declaration and frozen dirty product byte. Only its independently accepted exact product commit and unique checked archive may justify published501 reactivation and a fresh source HEAD, lifecycle and ledger; none of the old successful captures transfers as current proof.
- The separate exact authoring transaction for deferred501 and repair502 passed both unchanged mandatory commands in its own locked task environment: lint outputsha256:8b488047bf5b57a659167023cd8fcee9fb6682c870745c673e3346b4bd630ba2 and smoke outputsha256:922083ddbbf4ec24dbd129fde8578f2f13484eab6abce001aae8fb373fc6ddca. Plan/index/HEAD/staged tree and original stopped501 state/journal stayed unchanged during those commands; full private capture sha256:0fd1e884ef960a054c81af831183e4f277d7ca88ced33352628b3a9cd31f0b85. These are authoring prerequisites, not repair product or Source501 validation.
- Exact frozen Source501 product patchsha256:9831a9f6e58fd8b15c97340b0f6025a476b2dfab5ddb07673336c6518082e906, original file bytes/modes and stopped state/journal/event hashes remain privately preserved in recordsha256:173577547496648cc290c7f2e8cba480fdacdbb59d62c263b2bc8b38a5cdd459. Publishing the separate prerequisite grants no apply, correction, commit or resumption authority inside the stopped source run.
- Separately reviewed repair502 productd7230bf97b1f598a74b689af3591313232ec90ef passed its own complete unchanged focused and authoritative validation, was uniquely checked at docs/plan/checked/2026/10/16-31/502-repair-rendered-routing-in-bootstrap-fixtures.md and was normally published locally at ed7c376e4e04a6644ab01fadfd5dfeb93323b9c0 with its exact worktree/temporary branch absent. This activation changes only the permitted source lifecycle and exact checked prerequisite; all original protected requirements, scope, conditions, acceptance and validation remain unchanged.
- Keep the old Source501 repair_required ledger, journal, records, counters and unknowns intact. Integrate the accepted repair while preserving the frozen owned product, then admit a fresh source HEAD/lifecycle/ledger through checked_repair_resume. Obtain fresh exact-target independent clearance and rerun every original focused and authoritative command; do not reuse any older capture as current proof.
- Exact two-path activation metadata passed both unchanged mandatory commands in its own locked task environment: lint outputsha256:54c4e4d423985fb68d47cee5812548bf616097a16b1cb3efae7f2b0efcbc12ac and smoke outputsha256:a5c14f6e85d553b25556607c2bb37b81d7964d3fd48dc91edaa044fe5e779853. Plan/index/HEAD/staged content, old Source501 state/journal and accepted repair502 state stayed fixed during both commands; capturesha256:1035437813164ee7c2c1eaf486deb9dc7f1ad1214f5cc4bda64fe205390c5075 is only an activation authoring prerequisite, not source-product proof.
- The canonical pure lifecycle projection also verified every original protected source field, task and existing note against the original published source, allowing only this exact checked prerequisite and the permitted lifecycle transition; proofsha256:c35f1f6f6063481d36dab54aa10672e0a4062beb480519482a8a7b9e8411b0bf.
- Canonical checked_repair_resume admitted fresh genesis sha256:e09c0c01783eddc19d1b6845068f1c36f264147785c75ec040c1437b133ea14c at published sourceac96ce28dd7c603d83a8b8ade1dae9088a1e9f19. Fresh targetsha256:903223e0143beeaad7638e8944e81f1014bf995e2cb109a784af4e365e9d869d preserves all original owned product bytes/lines and modes, adding only exact accepted502 insertions; all old stopped state/journal/event hashes remain identical, proofsha256:cf16e4db2925cc4ca8e979aa99e64d454b18e7b45d1c3f79f6384a2721ad181c. The integration's only conflict was extra published notes against an empty stashed section; the exact owned autostash35bd42a4ec2def3bc600dfc7b6e6f1a399ff12e5 stays retained.
- In that fresh source, all five root/generated PR-candidate scenarios and all three original bootstrap security scenarios passed. A separate actual sealed CLI invocation refused the retained real PR24 candidate with unrelated accepted497 history, preserving request/intake/candidate/parent bytes and performing no new PR inference. These bounded runtime checks do not replace the three original complete focused commands or either mandatory authoritative command; those full stages have not run in this fresh execution.
- Fresh original-native review01 actually exited1 with "Selected model is at capacity. Please try a different model." No clearing verdict or receipt was admitted. Canonical review_failed with reasoncapacity settled the known failed reservation and established matching holdsha256:7daf1bf16c2979690b67169095a9588ee1f788c0def3a6398c19ba5e730afb38; it is not a product diagnosis or permission to switch model/provider/account/runtime/settings. Keep all nine dirty product paths unaccepted, uncommitted and preserved; do not perform formal validation, acceptance, archive, publication or retirement until actual original-route capacity evidence releases only that hold and a fresh unique independent review clears the exact target.
- Optional original structured-authoring correspondence is explicitly not_observed for the resumed review: its input schema cannot declare the legitimate checked predecessor and its body comparator does not project that lifecycle addition. Preserve the exact original input, unchanged requirements and canonical protected-source projection; never rewrite them, remove the repair prerequisite or claim unsupported correspondence. No mandatory gate was removed.
- Remaining operational orchestration is not implemented or admitted. The unnumbered private read-only audit identifies the existing coalesced acquisition and atomic storage, the current long-held intake lock and classification-before-terminal-report crash boundary, and a separate per-PR progress/serialization/reconciliation direction without another actual PR inference or remote effect. Actual existing report CLI exited0 with unchanged real state and advisory-only authority; further product work waits for this source's genuine acceptance and ordinary publication.
- A reviewed local improvement draft about duplicate-event checks occurring after reviewer-registry claims was prepared through template-feedback.py in agent_select_local mode at .agent-artifacts/template-feedback/native-review-duplicate-event-preflight-order.json. Template revision and attribution remain unknown; no tracked feedback record was persisted and the draft grants no continuation authority.
- Owner resumed with 提案の通り再開せよ。 The unchanged original gpt-5.6-sol high runtime/account/subscription route completed a constant-only availability turn with CAPACITY_AVAILABLE and exit0; the parent evidence-revalidated only its matching settled capacity hold, retaining the same genesis, original failed call, all cumulative observations and unknowns. No alternate model, account, settings, payment or second actual PR inference was used.
- Fresh source review02 observed a High race: canonical policy/history dependencies could become invalid during the live read while state bytes remained unchanged. Its full original transcript exceeded the existing evidence bound, so collection refused and no formal receipt was admitted. The parent retained it as advisory risk evidence, settled the unusable request as failed and reproduced four false-success cases through actual root/generated CLI policy/journal mutation.
- One same-invariant correction reruns the complete existing canonical proof and candidate mapping after the coherent live observation, requiring the same proof, state and mapping before success. Both meaningful regression cases and separate actual root/generated CLI successes passed without application or authority. Required specification and changelog changes are mirrored; no reader bound, control adoption or mandatory validation was weakened.
- Fresh independent native review03 cleared exact targetsha256:8a61f29c9db44cea9284f6a8b5211ff01d7767c808491b0e74dbb1100bc123e2 with maintained receiptsha256:888a6ad21b56bf7aa86665c390f2684e5fb50cbaccb46e610267dcf333bade9d. The same current execution then passed the complete403-test execution-state suite, complete692-test validation-tools suite and unchanged all-supported Copier update command; all three actual exit statuses were0.
- Both unchanged authoritative commands also exited0 in this exact task's locked environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Raw captures and immutable product/plan/index/HEAD proofs remain private under formal-candidate-binding-resumed-after-repair502/owner-resume-20261028-01. The parent canonically accepted only exact product commit8d859c82230137125d6a66295b573bfc778d4b7b after all five current full commands passed; no old stopped-source or separate-repair capture was relabelled.
- All old stopped501 state/journal bytes remain unchanged. The original rejected PR24 candidate remains retained and unapplied. Explicit local operational orchestration, per-PR serialization, durable progress and restart reconciliation remain the next required independently admitted implementation, not a completed feature or permission for resident or remote effects.
