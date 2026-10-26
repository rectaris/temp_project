# Connect evidence-grounded PR judgment to isolated repair candidate validation

status: checked
primary_invariant: Only an explicitly authorized exact current PR finding with source-bound valid judgment may produce an exact-scope candidate in a credential-free network-isolated sandbox; no model output changes authority, validation, product checkout, Git refs or publication.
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
  - {"evidence":"Existing intake validates exact head/target/source revision, exclusions and private state; classify currently persists only analyst declarations, so machine judgment needs distinct advisory provenance without changing old records.","kind":"existing_mechanism"}
  - {"evidence":"Existing native_review_execution supplies digest-pinned ELF and original subscription-route checks plus bounded native supervision; process_runtime and parent_authority supply sanitized bounded local processes and private owned artifact IO.","kind":"existing_mechanism"}
  - {"evidence":"Actual existing Bubblewrap exact-file shadow smoke exit0 allowed one product file change, refused a protected file write and preserved that file with no shared network or model call. External proof digest910926615bce9a983070fa413c37a117669b2efc2424e474bcc79a8597f29ebb.","kind":"bounded_prototype"}
completion_conditions:
  - The explicit CLI reads one exact eligible current finding and immutable selected source, invokes the configured subscription-only native model read-only, verifies source/line/digest evidence, and persists a model_advisory judgment distinct from analyst declarations and formal review.
  - Only valid judgments produce exact allowed file replacements. Existing Bubblewrap exact-file shadows generate a patch; each fixed parent-declared validation command runs in a fresh credential-free network-isolated candidate snapshot. Failures retain observed outcomes and never report a validated or applied repair.
  - Stale or excluded findings, changed source, missing or mismatched evidence, protected paths, expanded writes, malformed model results, unsafe private artifacts and actual runtime/service failures stop dependent effects. Unsubstantiated, partly_valid and specification_decision results generate no candidate; no automatic retry or fallback occurs.
  - Root, fresh generated and all supported updated consumers expose the same complete optional judgment-to-candidate behavior and preserve legacy intake, project-owned files, policy, plan history and mandatory validation; no background service, product apply, remote writer or publication authority is introduced.
completion_witness_map:
  - {"condition_sha256":"sha256:f86b5cc8fdeaa9d2a154da482771e8b3138d3de82a6ac7521aa685af66db876c","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:aa128e35d99ffac552c0ed8ebc3208de9e6917e68323021b4b83ddb1381c9cc9","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:cfa23cdfc4e2a95acf6a4502265f682013fa1781221d50a0bdb665b061e4ebdd","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:4548a3bc8d47658d6786e2389af870a5cdad556e5c121802b574cb52f20eef01","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/pr-review-repair.py
  - scripts/project_workflow/pr_review_repair.py
  - template/.project-agent-workflow/scripts/pr-review-repair.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - tests/copier-update.sh
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/pr-review-intake.py
  - scripts/run-sandboxed-plan-worker.py
  - scripts/project_workflow/native_review_execution.py
  - scripts/project_workflow/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/worker_backends.py
  - references/validation.md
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
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and installed workflows automatically connect one exact source-grounded valid PR finding to a scoped isolated repair candidate and actual fixed validation outcomes, preserving original observations, distinct advisory provenance, privacy, stale/scope/refusal boundaries and all existing acceptance/publication authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:80808b4d1e70a041f7828546e33c195176271caff7f5a5413ceefd791b6fcec1","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted499 is normally published to local dev at eecff19675aa9fd5bebc6db345bbf94543be336b and current-work selects the next authorized requirement; preserve its exact accepted history and every retained non-runnable source.
  - Publish this checked authoring task before product implementation. Current owner instruction covers the proposed local judgment-to-isolated-candidate development, not push, reply, merge, model comparison, provider/account changes or production deployment.
checked_summary_ja: 指摘の自動判定を隔離した修正候補の生成と検証へ接続する

## Decisions

- Tier2 because this optional workflow introduces model-to-candidate security boundaries. Use serial parent-direct necessity-1 and preserve the canonical registry, retained source478 refusal/findings, accepted499 history and unknown historical consumption.
- Keep collection and existing classify defaults unchanged. Add a separate explicit managed PR repair CLI; new decision provenance is model_advisory, never a formal review receipt or analyst-origin claim.
- Use the existing digest-approved native Codex runtime, original subscription account, per-call external-service gate and bounded process supervision. Request Terra medium for judgment and repair data; disable tools and reject unexpected tool execution. No model/account/backend fallback or automatic retry.
- Model receives only a matching inert finding plus explicit immutable bounded source files; parent validates evidence correspondence and never treats PR text, reasons or output as commands or permission.
- Model returns replacement data only. Existing Bubblewrap exact-file shadows apply it without network or credentials. Parent-declared commands run separately in fresh candidate snapshots; model cannot modify commands, context/validation authority or write scope.
- Keep all candidates and process evidence private outside worktrees. No source checkout apply, Git ref write, commit, push, PR reply, merge or operational deployment is performed by the product workflow. Formal independent review and publication remain outside its advisory outcome.
- Complete the implementation only after actual CLI model/sandbox smoke, meaningful rejection/failed-validation regressions, installed copy/update consumers, exact-target independent clearing review, unchanged full validation, scoped commit and managed local publication/retirement.

## Tasks

- [x] Implement explicit source-grounded machine judgment with distinct advisory persistence and strict exact-target/eligibility checks.
- [x] Connect valid judgments to parent-bounded replacement data, existing exact-file sandbox generation and fixed fresh-snapshot validation; preserve unknown/failure/no-repair outcomes.
- [x] Exercise real model and sandbox CLI behavior, meaningful safety and failure regressions, and actual fresh/all supported installed consumers; mirror specification and changelog.
- [x] Obtain exact-target independent clearing review and all unchanged focused/authoritative witnesses; commit and canonically accept only that scoped product.
- [x] Complete/archive and normally publish/retire this task; report exercised behavior, remaining operational prerequisites and no remote effects.

## Validation Notes

- Owner instruction: 提案の方針で開発を進めよ。 Proposed scope is the previous explanation of evidence-grounded judgment followed by exact-scope isolated candidate generation and validation, without automatic apply or publication.
- Unnumbered decision audit8fb758828297c749b1974693b41a925f192ccad19c1e028c38132e4811ce2bb9 and existing sandbox proof stay outside plan lifecycle records. One parent prototype used a wrong keyword; corrected API proof succeeded and no formal/product failure is inferred.
- Implementation acceptance does not prove semantic model reliability, complete real-PR operation, operational adoption, remote effects or comparative efficiency. Preserve every missing external prerequisite explicitly.
- Original authoring lint and smoke both passed in this exact task checkout's own locked environment with unchanged input/plan/index bytes. Capture is retained outside worktrees at pr-evidence-judgment-repair-20261026/authoring-validation-01; output digests257530120c62d5e7433db3e8c2399991537555820fae2f4cbaca25dec911d033 and e2513eb434fdb5e5142b224239e9af95735595a4d661d52ff5710dc9f25b316b. These are plan-authoring prerequisites only, not product validation.
- Two actual native subscription-route feasibility invocations returned structured source-bound judgment and replacement data for an inert age18 boundary example, with exit0 and no tool calls. They do not prove product integration, semantic reliability or provider-resolved model execution. Publish and retire authoring before separate product admission.
- Actual new product CLI exit0 on a clean inert source repository: original subscription-native judgment returned valid, a separate native call returned replacement data, Bubblewrap generated an unapplied exact-file patch, and fixed candidate validation passed while checking age17/18/19, exact CRLF bytes, absent credentials and blocked network. Source bytes remained unchanged. Evidence is external at actual-model-cli-01 and actual-model-cli-observation-01.json; this is a bounded feature smoke, not real-PR deployment, model reliability or formal review.
- Seven newly added root consumer regression methods passed across selected runs, including live GitHub-shape read fixtures, inference-time drift, stale/private/protected inputs, nonvalid outcomes, expanded model writes, failed validation and actual missing-runtime refusal. Model data in deterministic regression tests is explicitly inert; no provider reliability or formal focused/full validation is inferred.
- First exact-target native independent review produced High, Medium and Low findings for host imports of PR-controlled tools, validation path aliases, incomplete root authority-path protection and Japanese prose. The canonical receipt is retained at native-review-01; none is cleared by a parent claim. One assessment-bound same-plan correction opened before edits, with the audit outside plan records at correction-decision-audit-01.json.
- Initial installed-consumer preflight failed because its genuinely fresh generated tool project had no Git initialization for the existing outside-all-worktrees predicate. A bounded direct predicate reproduced AuthorityError; add ordinary fixture Git initialization, not a product-check bypass. The original failed preflight is retained.
- Corrected bootstrap verifies a caller-pinned closed code/policy inventory before any custom import, rejects physical PR/tool overlap and executes a private verified-byte snapshot. Eight consumer regression methods passed, including inert hostile-import sentinels, normalized validation aliases and root workflow protections. The first corrected diagnostic rejected ordinary trusted-group tool modes; it remains retained, and the existing native trusted-writer predicate is now used without changing checkout permissions.
- Actual corrected native model CLI exit0 from the verified private tool snapshot generated the same exact-file candidate, passed age17/18/19, CRLF, credential-absence and blocked-network validation, and preserved original source. Exact external evidence is actual-model-cli-02 and actual-model-cli-observation-02.json. This is parent-controlled inert implementation smoke, not production tool acceptance, semantic reliability or real-PR deployment.
- Two local native-review dispatch requests through a different tool process boundary were refused before process/evidence creation because original account context was not established there. They are retained separately; the already runtime-proven Eval subprocess boundary completed the actual review with no account/provider/runtime switch or execution-history reset. A malformed local correction-start request was refused before the actual assessment-bound correction opened.
- The caller must invoke an independently accepted tool launcher outside PR source and bind its complete code/policy closure with an external private manifest and expected digest. Verify that closure before custom imports and execute only its private byte snapshot. Pinning describes bytes only, never acceptance. Normalize validation path operands and protect all root scripts and template authority paths.
- Corrected installed-consumer preflight passed all seven selected diagnostics, including genuine fresh/all supported Copier update consumers, on the first-correction target; preserve its exact report at early-diagnostics-success-02.json without relabeling it as final-target focused/full validation.
- Second exact-target independent review retained High and Medium findings for transitive validation authority and authority-bearing request/state inside worktrees. An assessment-bound second correction opened before edits; the source receipt, all prior findings and the audit correction-decision-audit-02.json remain retained under the same genesis and unchanged scope/acceptance/suites.
- The request now explicitly declares complete parent-owned validation_scope, including transitive code and configuration, disjoint from writable product scope. Recognized test/configuration authority cannot be writable even if mislabeled. Request and state must both be external to every product/tool worktree before they are read or locked. Unknown authority classification requires stopping, not guessing or executing PR discovery code.
- Ten consumer regression methods passed, now including a real immutable transitive validation helper, protected test/configuration files, and private ignored request/state inside an otherwise Git-clean PR checkout. Actual native model CLI smoke at actual-model-cli-03 passed fixed validation from the verified tool snapshot while preserving source and helper bytes. These parent diagnostics do not clear independent findings or replace formal focused/full witnesses.
- Third exact-target independent review retained High and Medium findings for implicit validation entrypoints and mount-alias separation established only after custom imports. The actual review was canonically admitted before the assessment-bound third correction; original reviews, unknown history, requirements, scope, suites and authority remain unchanged. Decision audit is external at correction-decision-audit-03.json.
- Fail closed on validation outside a direct isolated protected Python3 script; refuse make/module/shell/option/stdin forms and recognize make/build authority. A standard-library bootstrap must prove canonical full-filesystem source/tool views without nested attachments and recheck its kernel mount snapshot before every custom import; unsupported or uncertain physical aliases stop rather than importing helpers to discover safety.
- Third-review-target early diagnostics passed all seven selected commands, including actual fresh/all supported Copier update consumers; retain early-diagnostics-success-03.json without treating it as a final-target or formal suite witness.
- Twelve corrected consumer regression methods passed, including implicit make/module/shell/option/stdin refusal and mount-alias rejection before custom import. Actual native model CLI at actual-model-cli-04 generated an unapplied candidate and passed the immutable direct-script/transitive-helper checks with original source and validators preserved. Actual disposable Bubblewrap kernel views proved canonical separation and refused both partial and nested bind aliases; evidence is actual-kernel-mount-alias-smoke-01.json. These are implementation diagnostics, not independent clearance or formal focused/full witnesses.
- Fourth exact-target independent review retained High and Medium findings for an incomplete duplicate of the established validation-authority predicate, native error/unknown events accepted before a successful reply, and ambient TMPDIR placement of trusted/candidate trees. The fourth actual receipt was canonically admitted before the assessment-bound fourth correction; same genesis, original requirements, fourteen-file scope and mandatory suites remain unchanged. External audit is correction-decision-audit-04.json.
- Earlier native CLI smoke outputs had exit0 and validated candidates, but their retained streams also contained startup error items for one unrecognized original-account configuration key. They are not positive proof under the corrected strict protocol. The owner separately selected 未認識キーだけ削除; exactly that non-Codex key was removed, with all other bytes, parsed settings, ownership and mode unchanged. No product code changes account settings or switches the account, authentication, provider or executable; preserve all prior evidence and require a fresh corrected actual CLI proof.
- Reuse the full existing runner authority predicate; admit only one known ordered native thread/turn lifecycle and reject every error/unknown event before any advisory persistence. Bootstrap placement uses verified cached shared authority/process code after standard-library mount proof, then a checked private external parent and child-local temporary environment; candidate workspaces use the checked private output directory. No process-global tempfile mutation or ambient temporary placement is admitted.
- Fifteen corrected consumer regression methods passed, including the complete established authority filename set with representative directory/pattern cases, eight native error/unknown/lifecycle refusal streams without advisory persistence, observed external verified-code/runtime locations under hostile product/tool TMPDIR, and a private manifest parent in another registered source worktree refused before managed-code import.
- Fresh native CLI at actual-model-cli-05 passed protected direct-script candidate validation with source/helper bytes preserved and zero native error items in both ordered one-turn streams after the separately authorized configuration correction. Its outer uv launcher nevertheless left one zero-byte uv lock in the hostile ignored TMPDIR; retain that observation without claiming an empty-directory proof or changing product code to delete it. Exercise the documented direct own-environment Python launcher separately.
- A wrapper-only uv probe observed that same zero-byte lock before any product code or model invocation. The documented direct own-environment Python CLI at actual-model-cli-06 then passed real native judgment, replacement generation and isolated age17/18/19, CRLF, credential-absence and blocked-network validation, with zero native error items, unchanged product/helper bytes and the hostile ignored TMPDIR remaining empty. Evidence and provider-resolved-model uncertainty are retained externally.
- Fourth-correction target early diagnostics passed all six selected staged commands, including genuine fresh/all supported Copier consumers, static alignment, shell/Python syntax and Python lint. Evidence is early-diagnostics-success-05.json; these remain early diagnostics, not independent clearance or the unchanged formal focused/authoritative suites.
- Fifth actual exact-target independent native review reported REVIEW-VERDICT: none for target fcd9c58df1e00c3b5bcca54ee4bf244baff256f04e675ac144909ca387426787; its registry-bound receipt is canonically admitted at native-review-05. All four earlier reviews and correction history remain retained. No product acceptance or formal validation is inferred from that clearing receipt.
- Parent assessment authorizes the original unchanged focused commands, followed by the original unchanged authoritative suite in this task checkout's own locked environment. Capture full outputs outside worktrees and bind them to target-metadata-05.json; no source/index mutation is permitted during Copier validation.
- The installed-layout actual CLI at actual-installed-model-cli-01 also passed original-account native judgment, replacement and isolated fixed validation with zero error items, unchanged source/validation bytes and an empty hostile ignored TMPDIR. This is parent-controlled inert installed-layout smoke, not real-PR deployment or semantic reliability.
- Both original focused commands passed on the exact reviewed target in the task's own locked environment: python3 tests/test-validation-tools.py and tests/copier-update.sh --require-copier. Full outputs and immutable capture are retained at focused_validation-01, with output digests86e7ffa9e880a34e80390c6a65733aaacf0e47d5e39f1bb9c26c2eab939ca670 and6fb9ff3894c42d5212b2b0321e0cbc6584d730480a704eaf046d950a344578be.
- First focused receipt admission refused the capture's ancillary own_environment field before recording an event. Preserve focused-validation-record-shape-refusal-01.json and the original capture; the exact six required fields were projected to validation-report.json with all command/status/time/output values unchanged, output bytes verified and the canonical receipt admitted without rerunning validation. No product source or validation authority changed.
- Both original authoritative commands passed unchanged on the same exact reviewed target in the task's own locked environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Full captures and canonically admitted six-field receipts remain at authoritative_validation-01, with output digests88b0643f562ac6b725f59da38bdaf83bd4d87ceff82b5a6e44d4ccae9056a1b4 and92717b7ba9881dd284dc5aad46a3a25e339d65fe9d7fadecccc9c1aff539056b. No authoritative failure or diagnosis was fabricated.
- Exact private request/snapshot/state bytes, original selected source and Git objects for seven historical inert smokes are retained at retained-inert-smoke-inputs before fixture cleanup. The same parent renewed only this exact task worktree's ownership lease; code, index, source tip, execution genesis, review counts and original account/provider/runtime were not reset.
- Exact reviewed and fully validated product commit2170a68a0f62773163e7c5533187d03656c128a0 is canonically implementation_accepted. Product files are no longer edited; only normal plan lifecycle records remain.
- The final lifecycle checkbox is the provisional final state of this task-worktree completion/archive/publication transaction, not an observed publication claim. Report completion only after managed local publication confirms the exact source ref contains the accepted commits and both this worktree and its temporary branch are absent. No push or other remote publication is authorized.
