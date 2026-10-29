# Close runtime-alias and probe-lifetime gaps in current scope diagnostics

status: checked
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/507-restore-current-scope-diagnostic-nonexecution.md
replan_contract: docs/plan/replanned/contracts/507-scope-runtime-alias-and-probe-lifetime.json
successor_plans:
  - docs/plan/active/508-close-scope-runtime-alias-and-probe-lifetime-gaps.md
inherited_acceptance_digests:
  - sha256:9c092f7e81924dee0716f6893c9d6dc146846350436c664df4c1f5f031a893d9
  - sha256:78eb5c6569c3bdf1413ba0309d9b588d0cfaeb272f25a5ebc55fc47763860109
  - sha256:0f84be8731d7ab9ef6248d4e74b812b5ef140c125b90fa79ed0de484a579160a
integration_source_ids:
  - 507
primary_invariant: The current source scope diagnostic observes declared files only as bounded data, never executes inspected source or leaves an owned diagnostic group alive, and grants no authority; unrelated private authoring, safety and validation contracts remain unchanged.
task_types:
  - template_workflow
  - planning_docs
  - security
  - task_worktrees
  - external_services
review_class: B
human_design_required: no
human_approval_status: approved
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Frozen private258 and public479 each execute a declared hardlinked future yaml.py dependency, wait beyond 32.5 seconds for a stopped probe, and create Root command-directory bytecode without -B. All three native Medium findings are independently reproduced; public43 is draft and acceptance is held.","kind":"reproduced_defect"}
  - {"evidence":"Offline identity-guard fixture03 blocks Python hardlinks, runtime symlinks and sourceless-bytecode hardlinks before marker execution, while a disjoint runtime and ordinary source observation still work. Inspected bytes are unchanged. This is mechanism feasibility, not product or controller acceptance.","kind":"bounded_prototype"}
  - {"evidence":"Offline atomic GNU libc pidfd_spawn fixture03 observes one normal exit twice, reaps a stopped child in 0.155 seconds without numeric signals, rejects SA_NOCLDWAIT, and returns no child on exec failure or FD exhaustion. This avoids the spawn/open PID reuse gap and raw clone/Python callbacks. Full product and minimum-environment behavior remain to prove.","kind":"bounded_prototype"}
  - {"evidence":"A copied current Root entrypoint setting sys.dont_write_bytecode before local imports exits zero in ordinary and diagnostic checks without -B or inherited suppression, with no command-directory bytecode. This path was absent from Plan507 scope; preserve all three acceptance texts and the complete dirty set through normal schema4 promotion.","kind":"bounded_prototype"}
completion_conditions:
  - Current Root and generated diagnostics use the accepted bounded isolated nonexecution and owned-child-lifetime boundary, retain declared syntax/static-graph observations and honest unknowns, and neither execute inspected source nor grant authority.
  - Current private structured and legacy authoring, ordinary checks, digest-only output, structural refusals and check-only shell behavior remain intact; diagnostic use does not mutate input or command-directory bytes.
  - Actual fresh and updated Copier consumers exercise the corrected installed diagnostic contract without weakening or losing project-owned artifacts, policy, configuration, plan history or validation.
completion_witness_map:
  - {"condition_sha256":"sha256:ea1696b741aee50463009943733c5335aac7485b63ec1adf5c090c9a124ce268","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:1d19648c12b37445bf447f18aa2ecd0b22b1ea69960d9a29aed56f18ed0142ef","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:0db02e5a5274709eee1c2993c4d4b7f2d2fda4b4d8d60c634097d583cbca6ae5","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/plan_scope_candidates.py
  - template/.project-agent-workflow/scripts/plan_scope_candidates.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - scripts/create-root-plan.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - tests/validation_tools/plan_authoring.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - scripts/project_workflow/worktree_guard.py
  - docs/agent/git-retirement.yaml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Actual current-source Root and generated check CLIs keep declared observations and unknowns while refusing runtime/data overlap or unavailable child observation before helper launch, bounding records/output/framing and cleaning the owned group on success or failure; declared source is not executed and no authority is granted.
  - Existing private structured/legacy authoring, write and check defaults, raw-input digest-only output, structural refusals and generated check-only shell behavior are preserved, with no declared-input mutation or command-directory bytecode from diagnostics.
  - The corrected semantics pass on real fresh Copier output and supported updated consumers with complete existing delivery and retained project-owned code, configuration, policy, plan history and unchanged validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9c092f7e81924dee0716f6893c9d6dc146846350436c664df4c1f5f031a893d9","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:78eb5c6569c3bdf1413ba0309d9b588d0cfaeb272f25a5ebc55fc47763860109","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:0f84be8731d7ab9ef6248d4e74b812b5ef140c125b90fa79ed0de484a579160a","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Preserve and prove all three exact inherited Plan507 acceptance items together through this product-changing successor and its unchanged declared focused and authoritative validation.
checked_summary_ja: スコープ診断の実行基盤との重複拒否とprobeの終了管理を修正し、Root入口がbytecodeを書かないようにした。

## Decisions

- Reconstruct only the disproved port-only scope/method boundary of Plan507. Keep its exact primary invariant, three acceptance texts in source order and completion conditions. Broaden the semantic focused witness from its class selector to the supported full tests/test-validation-tools.py suite; keep the real Copier focused command and both authoritative commands unchanged. Retain target258, native session01/event131 and all actual results; no count ceiling or reset is introduced.
- Normally stop Plan507 for scope drift only after its already-started validation settles and any diagnosis gate is resolved. Use approved7501-identical installed schema4 reconstruction, one shared ID reservation and one parent_direct product-changing successor with the exact full dirty product set promoted unchanged. Commit only journal-declared lifecycle operations and normally publish with retained task worktree before successor implementation.
- Within the same existing isolated helper, guard future runtime opens/imports/execution against declared data physical identity, including runtime symlink and sourceless-bytecode aliases. Preserve bounded no-follow source reads, static observations, optional YAML behavior and honest unknowns. Keep the independently selected trusted-bootstrap/stable-runtime precondition; do not claim a full runtime closure or OS sandbox.
- Use the standard GNU libc pidfd_spawn/pidfd_send_signal APIs and actual waitid(P_PIDFD) for atomic fixed-probe custody, two non-reaping observations and bounded FD-based termination/reaping under the shared deadline. Missing Linux/native capability refuses before the diagnostic helper, never downgrades to unsafe numeric signals or raw clone. Ordinary/digest-only authoring remains independent of this optional diagnostic runtime requirement.
- Include scripts/create-root-plan.py explicitly and suppress its bytecode writes before local imports. Verify the actual Root command without -B or inherited cache suppression; do not hide the existing ordinary/diagnostic defect behind a test launch flag. Preserve arguments, check/write defaults, private authoring, raw digest-only behavior and generated check-only shell semantics.
- Keep Root/template counterparts semantically aligned, use current delivery/parity/inventory registrations, and extend only consumer-visible counterexamples. The existing actual fresh/update common hook is retained or extended within its declared path, never replaced with a mock echo or copied-source test.
- Use the explicit first-implementation owner path with original approved7501 parent controls. Candidate runtime is for declared offline fixtures only before independent exact-target source review, unchanged focused/mandatory validation and normal local publication. Do not fabricate legacy/schema8 genesis, product receipts or missing historical evidence; never operate source478.
- Completion is accepted local integration into the exact private refs/heads/dev through the retained task custody and normal publication, followed by normal Tier2 lifecycle closeout. No private-dev remote push, main merge, release, credentials/CI authority change or operational controller adoption. Public43 correction is a separate scoped publication with fresh exact-source acceptance and publication gates.
- Keep Issue16 current private/public quality acceptance unchecked while any finding remains. Preserve old acceptance as limited historical evidence. Continue this confirmed safety fix before the separately retained checker responsibility-extraction goal; whole Issues16/18/23 remain open.

## Tasks

- [x] Close physical runtime/data alias execution in the existing Root/template isolated helper while preserving bounded observations, static graph behavior, optional metadata semantics and private-only authoring.
- [x] Make trusted probe acquisition/observation/teardown bounded and PID-reuse-safe on the supported runtime, retaining actual SA_NOCLDWAIT refusal before helper launch and success/failure owned-group cleanup.
- [x] Prevent plain Root entrypoint bytecode writes, retain generated check-only behavior, and add plausible consumer-visible counterexamples plus actual fresh/update installed exercises without weakening original cases.
- [x] Align existing runtime/ownership documentation and changelog, then obtain fresh independent exact-target source assessment and execute unchanged focused and mandatory witnesses in this retained task own locked environment.
- [x] Commit only the accepted in-scope product; normally publish into the exact private local source and retire this task through the managed path; normally complete/archive the same Tier2 successor and accurately update current Issue16 evidence.

## Validation Notes

- Original Plan507 target258 remains unaccepted: native source assessment01 found three Medium issues; main reproduced each in private and public479. Retain exact original patch, source plan, source receipt, registry event131, old ordinary-shadow comparison, prototype03 NameError and every later outcome. PR43 current quality hold does not erase historical CI/source evidence.
- Identity guard fixture03 and PIDfd fixture02 are local disposable mechanism proofs, not controller adoption, full source review, complete runtime closure, real Copier proof or acceptance. PIDfd symbols and os.waitid idtype3 were actually exercised on the current Linux/Python runtime, including wrong-child and kernel SA_NOCLDWAIT counterexamples.
- Root bytecode prototype02 uses copied code and plain Python for both ordinary/diagnostic commands. Both exit zero with no .pyc and no inherited or explicit suppression; only the copied entrypoint changed. The real Root entrypoint requires the new exact write_scope entry before any repository edit.
- Schema4 owner_continuation_authorization records the owner exact autonomous-next-goal instruction. It authorizes requirement-preserving successors, not merging, operational adoption, external authority expansion, old stopped-run reopening or erasing unknown consumption.
- Normal structural authoring and immutable parent reconstruction gates remain authoritative. Any advisory scope projection is data only; candidate policy/diagnostic code never authorizes itself. Current public479 three findings remain unresolved and cannot supply a new blanket source clearance.
- Run both declared focused commands and unchanged scripts/lint-project-workflow.sh plus tests/smoke.sh via the task own uv run --locked environment. An authoritative failure first records diagnosis_required and permits only its existing bounded independent-confirmed diagnosis route before classification.
- Authoring input02 was structurally refused because scripts/create-root-plan.py was both context-only and writable. Input03 moves that path only into the proposed write scope; the source plan bytes and its original read-only context remain unchanged. Preserve the refusal and unknown captured process exit; no mandatory validation failed.
- The atomic spawn fixture03 also proves exec failure and FD exhaustion return no child handle and leave no child. The supplied native API is declared in the installed Linux bits/spawn_ext.h:38-51; current CI uses ubuntu-latest for minimum Python3.11 and normal Python3.12. No minimum libc/version support is inferred from symbols, and future actual compatibility validation remains required.
- The source frozen target258 completed early diagnostics, focused authoring/real Copier and both unchanged mandatory commands with exit0. These results remain historical for the rejected target and do not clear any of the three actual Medium findings or substitute for this successor exact-target proof.
- Pure successor metadata preflight04 refused the source class-selector command although ordinary authoring accepted it. Use the existing full validation-tools suite as the stronger focused witness under the unchanged parser, not a parser edit, skipped test or reduced requirement. Preserve that preflight refusal separately from the five successful source commands; no authoritative failure occurred.

- Checked input05 binds the unchanged requirement/scope/condition correspondence and stronger full-suite semantic witness; reconstruction adds the required parent-direct lineage. Offline scope projection03 reviewed all 30 rows on the identical eleven write paths and observed product bytes, without granting authority or new acceptance.
- Carry the prior Plan507 actual source assessment with three unresolved Medium findings and canonical registry event131 into this same work lineage. Preserve all reproductions, validation, failed authoring/capture attempts and unknown earlier consumption. This successor is required by a missing Root entrypoint and a supported validation method, not a counter reset.

- Parent accepted exact current target `sha256:073ba8a58eb97db45cb26962f08b794cd637030bb7b5c24b79e0480966af2bb6` at source4324, without changing any of the three inherited acceptance items, completion conditions, witness maps, validation authority or eleven-path write ceiling. Ten product paths changed; the existing real fresh/update Copier regression hook already exercised the expanded cases and needed no no-op edit.
- Retain rejected targets258, f24,8800 and194c, source507 review131 and source508 reviews132-134, every original failure/refusal, correction, actual consumption and unknown earlier history. Full validation passing on a rejected target never cleared its actual execution markers. Same-scope corrections close thread-local descriptor acquisition, bounded helper observation, exact group/session signalling, suffix-independent known executable/cache roles, lazy metadata hooks, cold child imports and actual exit-callback imports. No count reset or operation on source478 occurred.
- The final helper uses built-in _thread/posix/sys to activate its existing physical-identity guard before site or file-backed dependencies, then restores optional runtime site support. Parent bootstrap argv and stdin JSON bind the same checked scope. Rendering restores its previous guard state, retaining bootstrap protection for ordinary atexit callbacks without changing directly loaded renderer state or adding global serialization. Independently trusted stable Python startup/helper remains required; full interpreter/native closure and cross-file race isolation are not claimed.
- Actual native source assessment05 session `01a185c3-8324-7ae0-a8e7-aaa650a3b066`, receipt `sha256:2fae246b5a08ecd5516a049fa5764fba35c00ad2aadb55c100f9591b61e8db29`, reports no High/Medium/Low finding and is admitted once at canonical event136. Failed source attempt04 session `01a185be-33fc-7251-92d3-348ed46eec69` retains its input_too_large exit1 and event135, not a review. Parent separately admitted lossless duplicate-library representation below the unchanged input bound, retaining all scope, canonical patch and normative context. Native model/profile execution identities remain not_observed beyond configured/pinned metadata.
- On this exact target, all five commands exited0 through the original task own uv run --locked environment: early validate-changes --early --all --json, full python3 tests/test-validation-tools.py, actual tests/copier-update.sh --require-copier, unchanged scripts/lint-project-workflow.sh and tests/smoke.sh. The first two acceptance items bind the complete semantic suite; the third binds actual fresh/update Copier. No authoritative failure or weakened suite occurred.
- Additional actual current-source smoke passes fifteen consumer methods plus four Root/generated ordinary/diagnostic CLI scenarios, retaining the two-line source/import observation, no executed inspected marker and unchanged input/data. Thirteen corrected consumer methods pass on installed Python3.11.12 on this same host; available optional YAML remains covered. These results do not claim other-host libc support or current remote CI.
- Accepted product commit `f244d904199ff0572c56a015df637ed378a6b06b` matches the reviewed canonical patch and was normally published to exact local refs/heads/dev. The retained source507 task worktree and temporary branch are removed; ignored evidence was relocated by the normal manager. Before retirement, exact complete Git-local transition-journal bytes were preserved externally as digest `sha256:960691941bdbd2f23ed76753260b4a219944ab4ab9e37322abf2124a26ad3452`; no historical journal or authority was rewritten.
- Issue16 current-local nonexecution checkbox and scoped private acceptance evidence were updated through the existing authorized write gate and exact readback. Public43 quality remains unchecked; the Issue stays open because responsibility relocation, agreed boundary enforcement and representative-change maintainability are unfinished. This product is not pushed remotely, merged to main, released or adopted as a controller. Separate public43 adaptation must preserve its seven public-only ordinary tests and obtain its own checked scope, review, validation and publication gates.
- Raw source/validation/attempt records remain private under ~/.local/state/project-agent-workflow/executions/pr-505-506-publication-20261028, including current508-parent-product-acceptance21.json, current508-product-validation-results04.json and the exact source receipts. The main API tool transcript is primary observed evidence; no exported full transcript or newly established hook source is fabricated. Preliminary capability CLI usage exit2 and the later capture-wrapper unknown exit remain explicit in external records and are not review evidence. This fresh existing-Plan508 task uses unchanged complete/finalize and normal publication only for accepted-result recording, not a new numbered plan or product execution.
- The first lifecycle-only direct attempt froze patch4d97 and failed mandatory lint exit1 at the immutable checked_summary_ja boundary. diagnosis_required was recorded before further lifecycle work; one bounded original --verify reproduction returned the same error. Fresh independent diagnosis session01a18604-1f22-7ac0-83e1-c39a8a5c7227, receipt sha256:80eaef6e5b7546c2975a2e09b1e14c7f0330158621e20b291191a7f146de3388, canonical event137, confirms exactly that protected-successor invariant. Parent classified the unnumbered lifecycle attempt repair_required and kept it stopped with its complete rejected patch and actual failure. This fresh normally bound508 checkout retains the original checked_summary_ja and every other protected field, carrying only permitted task/append-only-note transitions into ordinary completion. No verifier, immutable contract, source requirement, product acceptance, validation authority or old stopped run is changed or reopened; no lifecycle-only numbered repair is padded with unrelated implementation.
