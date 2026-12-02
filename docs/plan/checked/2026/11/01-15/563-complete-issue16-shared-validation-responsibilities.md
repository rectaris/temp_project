# Complete original Issue16 responsibility ownership and shared Root validation cutover

status: checked
primary_invariant: Each shared Root validation contract has one explicit stdlib-only implementation owner used by both checkers and inert declaration readers, without executable-entrypoint imports, changed validation decisions, failure precedence, safety, required validation or generated consumer behavior.
task_types:
  - template_workflow
  - planning_docs
  - security
  - user_communication
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Whole277-source parent assessment4c3e0a30 binds243 guarded Python observations,196 byte-distinct header reads and34 shell/hook reads; whole relative graph42 edges/3217 unresolved. Both shared-code callers and the inert selector are source-confirmed; no runtime closure is inferred.","kind":"existing_mechanism"}
  - {"evidence":"Root policy207-375/1180-1310/1327-1370 and90-106/1621-1944 contain complete shared declarations/prose/MCP semantics; both executable checkers consume them. Ordinary package modules and existing stdlib-leaf enforcement permit one coherent cutover, not per-function modules.","kind":"mechanical_transformation"}
  - {"evidence":"Root create-root-plan.py:15-19 supplies the established isolated/importlib package bootstrap. Runner123-154 already protects all scripts; actual necessity control9695-9738 excludes these checkers. No controller, adoption, new dependency, registry or guard policy change is required.","kind":"existing_mechanism"}
  - {"evidence":"Existing validation_tools plan/changes tests exercise real checker and inert-selection consumers; Root SOURCE_REQUIRED drives compile inventory. Root-only helpers have no generated runtime caller; preserve original full Copier and lint/smoke rather than add unused template copies.","kind":"existing_mechanism"}
completion_conditions:
  - Retain the whole-script responsibility and split/keep assessment with explicit unknowns. Place both entire shared contracts at one Root owner each; migrate both checker consumers and remove old whole-entrypoint execution, duplicate definitions and compatibility re-exports.
  - Migrate the existing AST-only path-registration reader and actual fixture/test consumers to the new declaration owners without executing inspected code. Keep current selection, declared mandatory checks, CLI modes, decisions, diagnostics and refusal ordering.
  - Document representative instruction/routing and MCP changes with their exact implementation, callers, original specifications and existing checks. Extend only the existing two selected modules stdlib-only declaration boundary; invent no whole-project forbidden-import policy.
  - The original complete required Copier fresh/update fixture preserves generated consumers, project-owned code, configuration, policy, history and validation without hand-copy repair; Root-only helpers are not fabricated as generated runtime dependencies.
  - Exercise the same normal/refusal cases before and after through actual changed entrypoints. Preserve required stdout, stderr, exit and first-failure behavior; observe actual shared code and module origin in cold, cached, other-cwd and supported isolated contexts, not just static filenames.
  - Register both Root-only shared modules through SOURCE_REQUIRED and its derived Python inventory. Preserve all original complete Root/template/source checks without inventing a generated counterpart, ownership rule, registry or unused installed-copy entry.
completion_witness_map:
  - {"condition_sha256":"sha256:b0fe60ed016cb6609d1ed1161d923140cefd433e099751f8cdd091a9282ff1af","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:270e488ab62798804bedfbae69f98319d9632533e8cc3898ed92be87ad8d683b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:32c353a008a8d2e16a14ee5321dc2ab4aff4be868660a9fd7d0f47f77f5e2608","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:0d1c3ac8904c7bf8731b9ce598a3b96ce16383d407320bc687d5b73aca9275bc","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:abfaeb464ee76f4e6c9080bf02f13e63594b4365f22f3b3d8dff44b2f586a16f","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b32638075c53c4d8f530cd07313afad1390e8be4d35701fc3f17f3558560fd75","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/decision_reuse_contract.py
  - scripts/project_workflow/mcp_scenarios.py
  - scripts/check-root-agent-policy.py
  - scripts/check-copier-template.py
  - scripts/validate-changes.py
  - scripts/project_workflow/copier_inventory.py
  - tests/validation_tools/plan.py
  - tests/validation_tools/changes.py
  - references/template-development.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - docs/plan/backlog/559-add-opt-in-retained-event-source-locations.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - tests/copier-update.sh --require-copier
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 対象スクリプト群について、責務の混在や依存関係を確認し、分割対象と現状維持の判断理由が説明できる。
  - 分割した責務の配置先、実行入口との関係、共通処理への依存が明確である。
  - 代表的な修正や機能追加について、読むべき実装、仕様、実行すべき検証を特定でき、無関係な責務の実装全体を読む必要がないことを確認できる。
  - 今後の処理追加に使う配置方針と依存関係のルールが文書化されている。
  - 既存の挙動と安全境界が維持され、生成用テンプレートを含む既存の必須検証が通る。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:143aaf36e4575c3ac594a19e9ec7ab45d3f9758283fff9ae26b6872d00d09212","stage":"focused","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"acceptance_sha256":"sha256:2d5966b8b4e7cd820ee13aa67b5d548aceec987bedf94172a3cb3a1f37fd5b8f","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:41d9028ec3783ed1d4681502489ed906ba44ea1f3258308f0892d06cbeb6c509","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:03689ae5dd0b632019223f1720420ad5b9916b10e43d0be45a608e6243ae6b3e","stage":"focused","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"acceptance_sha256":"sha256:16e942868b227895bbac167c526dd3b5cc7193e6e5967a1c01bb28c21e6118ed","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: Issue16の全対象整理に基づき共用検査の責務と利用側を一括して移行する

## Decisions

- Tier2/ClassB, ordinary risk/ambiguity, parent-direct serial implementation with ten exact paths. Preserve all five original Issue16 acceptance items verbatim and whole277-source split/keep assessment4c3e0a30; no per-function/line-count target, new analyzer, cache, registry, framework or general forbidden-import policy.
- Move complete existing decision-reuse/assumption declarations and pure instruction/prose/owner-reference logic into scripts/project_workflow/decision_reuse_contract.py; move complete MCP_SCENARIO_IDS and pure exact-shape/identity/evaluation/blank-binding logic into scripts/project_workflow/mcp_scenarios.py. Retain original values, semantic kinds and action results; no provider or execution authority.
- Both checkers use ordinary explicit package imports of these Root-only modules. Keep ROOT/read/fail, document/fixture I/O, argument modes, check order and failure decisions at current entrypoint owners. Remove both old whole-policy dynamic execution paths and old shared definitions, migrate every actual caller without compatibility re-exports or duplicate maintained copies.
- Migrate the selectors existing data-only fixed-declaration reader to exact new ownership while keeping REQUIRED_ROOT_FILES at Root policy; never import selected code to discover registrations or weaken unknown correspondence/full checks. Update actual test fixtures/callers and SOURCE_REQUIRED only where needed; SOURCE_PYTHON_COMPILE remains derived.
- Reuse the established own-script-directory normal-package bootstrap where isolated/importlib consumers need it. Observe actual selected code/origins in cold, existing-cache, other-cwd and supported isolated cases; metadata and stdlib declarations alone do not prove runtime origin, cache isolation or complete dependency closure.
- The two modules/checkers are Root tooling, not generated runtime. Do not create fake template counterparts or unused overlay entries. Preserve generated code and all original copy/update validation. Existing all-scripts worker protection and actual adopted necessity control closure remain unchanged; no controller/adoption or group/guard permission change.
- Keep cohesive existing shell projections/operation contracts, evaluation phases, lifecycle/authority owners, observation/report boundaries, active hook bridges, optional tools and frozen benchmark fixtures at their existing owners with recorded reasons. Preserve all unknown absolute/dynamic/context/cache relations and prior security/startup findings instead of treating this cutover as their repair.
- Add only genuine uncertain consumer-boundary regression coverage in existing domains; remove incidental count/wording assertions encountered rather than repin them. A no-unrelated-entrypoint-execution regression measures a real effect, not function forwarding. Use actual CLI same-case smoke and representative source/spec/check observations, not test counts or file movement, for original acceptance.
- After real smoke update existing development reference with whole responsibility groups, root/generated ownership, explicit dependency direction and two representative maintenance routes, then changelog. Independent exact-final-product clearance, all declared focused and original mandatory suites in this checkout own locked environment remain mandatory; formal failure enters diagnosis_required before classification.
- Reuse accepted current-work/necessity policy and canonical reviewer registry with cumulative and unknown history. Original559 candidate/Medium/state/journal/index,542 refusal,478 refusal and all retained stopped work stay unchanged. New names/plans do not resume them or replenish authority. No push, PR, release, deployment, provider/account/config/credential/payment change, scope reduction or control adoption.
- Main owns requirements, source judgment, naming/audit, admission, code, actual smoke, review/validation acceptance, commits, lifecycle, exact-source publication/retirement and Issue reflection. Orca bounded read-only coordinator delivered no accepted findings/worker_done; own tab closed and original PID absent, while stop_unverified and profile/provider/child uncertainty remain retained.

## Tasks

- [x] Restore this published plan, all five unchanged original Issue16 acceptance items, whole277-source responsibility/keep-split evidence and actual authoring publication/retirement receipts. Verify the exact source, ten write paths, explicit unknowns and retained stopped obligations before implementation; do not repeat completed authoring, allocate another identifier or reopen old work.
- [x] Prepare the exact plan checkout, existing accepted parent-direct execution policy/control, canonical reviewer registry and new external private state. Check installed effect-facing admission before product writes. Freeze actual same-case original checker/selector observations, source identity and known semantic limits; resolve any necessary file or caller gap through supported checked scope revision before editing.
- [x] Implement both complete shared contracts and all checker, inert-selector, inventory and real fixture/test consumers in one coherent cutover. Preserve original values, I/O/fail callbacks, check order, argument modes, supported isolated/package behavior, unknowns and authority. Remove old entrypoint loaders/definitions/re-exports; enforce only the two explicitly agreed stdlib source-import boundaries through the existing checker.
- [x] Exercise actual changed entrypoints with matched normal and refusal cases, output/status/first-failure equivalence, sibling-entrypoint non-execution, inert declaration selection and actual source/code-owner identity in cold/cache/cwd/isolated contexts. Trace representative instruction/routing and MCP changes to implementation, callers, original specs and declared checks; do not infer runtime closure or maintenance savings from syntax/metadata.
- [x] After changed-path smoke update existing development reference and changelog for the whole assessed groups and future placement rules, intentional Root-only modules and maintained generated runtime. Obtain genuine exact-final-target independent clearance and run every full focused and unchanged mandatory command in this tasks own locked environment; keep actual failures/diagnosis and all original consumer/preservation conditions.
- [x] Commit and accept only the exact independently cleared and validated product; complete/archive and managed-publish to exact source branch, retire this tasks checkout/branch/record, then prove published runtime/restoration and reflect only genuinely met whole original Issue16 conditions. Keep any unproven original condition open with its evidence, and keep Issue33 effects separate; no tiny auxiliary checkbox substitutes for the required outcome.

## Validation Notes

- All five original acceptance texts, completion conditions, witness mapping, ten product paths and original commands remain unchanged. The whole277 baseline assessment covers all declared source groups, with split/keep reasons and unresolved absolute/dynamic/context relations preserved; lexical42-edge/no-cycle evidence is only its explicit relative subgraph, not complete runtime closure.
- Complete decision/instruction/prose and MCP scenario contracts now have two stdlib-only Root owners. Both checker consumers, inert fixed-declaration readers, inventory and real test consumers migrated together; old whole-Root-entrypoint loaders, shared definitions and compatibility exports were removed. The new modules are intentionally Root-only; generated runtime was not copied or replaced.
- Original fourteen CLI and four runtime observations remain immutable. The first comparison oracle mistakenly assumed identical combined-fault precedence: original Root checks instruction before MCP, whereas Copier checks MCP first. The actual original ten observations were retained and only the four not-yet-run cases were completed; no original program output was replayed or relabelled.
- Final target `sha256:9928a38f30883e62d2549667be01c303311c0d5d315392f10e4d3df61f6456e8`: actual fourteen CLI cases preserve exit, stderr and stdout bytes except exactly two declared source-inventory additions. Original check precedence remains unchanged. The actual unrelated-entrypoint canary changes from executed to not executed, including both shared-contract consumers.
- Actual cold, populated-cache, different-cwd and supported isolated-Root contexts each exercised fourteen semantic functions whose executed code equals the current-source compile result and whose file/spec origins select the two own modules. Actual observed source identity coverage is two callers plus two owners; original I/O callback markers cover the six instrumented entry functions in every executed consumer, not uninstrumented pure subhelpers. Both consumers share each observed owner namespace; isolated Copier and hostile/thread/forged-bytecode/race/whole-runtime guarantees are not inferred.
- First genuine review found Medium cached foreign/stale ownership and Low sibling-canary coverage. Retained twelve original/cutover counterfactuals justify fixed package/module-origin checks, standard reload only for already-cached modules, cleared removed bindings and one retained namespace. No new cache, registry, custom compiler/loader or duplicate semantic owner was introduced.
- Second genuine review found Medium eager initialization before early CLI and static rejection. Five actual program cases reproduced it, including forbidden-source execution. The second same-scope correction binds ordinary modules only at actual semantic use, after original early/required/static checks; all five corrected cases preserve their intended statuses without executing the marker, six actual cache consumers still refuse, and eight real consumer regression methods pass. Both bounded corrections and ignored local decision audits remain retained.
- A failed first review preparation lacked one raw before-evidence binding; it was settled without a model dispatch, refund or reset. Dedicated preflight bound that original failure output before the next reservation. Final preflight binds all thirteen original/current authoring and proof inputs, with unchanged genesis `9c9f0b1b`, policy and invariant.
- Fresh native review3 of the exact final ten-path diff reports `REVIEW-VERDICT: none`; actual process exit0 in469.897s. Schema2 receipt binds the final target/specifications, reservation41ee382a and fresh sessionbc0aed9c with inherited0, and main admitted it once into the existing canonical registry. Reviewer ran no repository programs/validation and wrote no files; main owns runtime proof and acceptance. Requested profile is not a resolved-provider-model claim.
- Final own locked-environment focused results: full `python3 tests/test-validation-tools.py`778 tests0; Root `--include-holdout`0; actual `tests/copier-update.sh --require-copier` fresh/supported updates0; full Copier checker0. Actual3763.829s period and all output digests are bound to final9928/gen9c9 in the admitted focused report. Earlier7dc focused success is retained only for that superseded target.
- Both unchanged mandatory commands then pass on final9928: `scripts/lint-project-workflow.sh`0 (including778 semantic and85 verifier tests) and `tests/smoke.sh`0, actual2741.358s total. Smoke reports `backend=fallback`, not live provider validation. Copier fixture-local VIRTUAL_ENV notices are preserved; no warning-free claim or weaker suite was substituted.
- Main accepted committed product `a31eff00439a653352b81990c790a9fe4d234394` after every original condition was mapped to actual whole-source, representative-route, current-code/behavior, independent-review and full-consumer witnesses; canonical completion eligibility returns0. Existing `references/template-development.md` and `CHANGELOG.md` were updated after actual changed-path smoke. No source outside the ten product paths was committed.
- A later full reading of Issue16 and checked508/509 corrects an earlier parent aggregate: the three unchecked2026-10-28 PR43 examples are historical and have later accepted local fixes, not three newly unresolved private defects. Exact old evidence and the mistaken aggregate remain immutable, with append-only parent clarification085d4180; no redundant security implementation was started. Stable trusted runtime/exclusive-child-custody and all broader unknowns remain unchanged.
- Lifecycle bytes in this checkout are provisional delivery metadata until managed publication succeeds. These checkboxes do not independently witness publication, retirement, published runtime/restoration or GitHub synchronization; main must observe and retain those separate effects before reporting completion or checking the original Issue. No future success, commit, remote CI, maintenance-time saving or Issue33 effect is inferred here.
- Evidence remains private under the existing external `issue-orca-development-20261107/native-diagnosis-delivery-private/plan563-private` run, including original/current captures, native-review3 receipt, final focused/authoritative reports and parent original-five-condition acceptance004bbf56. Missing externally ingested transcript/hook sources remain explicit in capture manifests. Main owns all writes; native helpers were read-only, the earlier failed Orca coordinator delivered no accepted output, and its finished owned tab was closed. No new agent tab, old stopped-run reopening, remote push, provider/account/payment/config/credential change or control adoption occurred.
