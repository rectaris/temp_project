# Associate failed CI runs with selected pull requests

status: in_progress
primary_invariant: Preparation may mark a failed-run context ready only when the actual requested pull request and selected run correspond within the existing repository; retain distinct explicit/automatic/fallback HEAD semantics, authenticated patch-only execution, history and all remaining caller obligations.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - task_worktrees
  - external_services
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual root/template preparation at source9b38375 ran via Node24.14.1: event-only manual inputs refused before API calls; labeled synthetic action-input bridges accepted a wrong-PR explicit run and fallback303. Automatic older101 kept fetched PR SHA. Twelve offline CLI probes; no real service/account or hosted workflow proof.","kind":"existing_mechanism"}
  - {"evidence":"GitHub v7 action declares node20 but no PR/run inputs; workflow inputs use github.event.inputs. Current REST docs describe read-only getWorkflowRun and run/PR/repository fields. Existing generated-CI tests, local capture, Copier inventory/overlay and early registry are reusable. Hosted node20/selected old API/account remain unobserved.","kind":"existing_mechanism"}
completion_conditions:
  - Actual manual workflow event inputs, not undeclared action-input environment bridges, reach the root and template preparation consumers; a valid explicit older same-PR failed CI run becomes ready after its current metadata is resolved. Local Node children run without real credentials or Git/auth tools.
  - Preparation refuses malformed, mismatched or wrong-type requested/returned IDs, wrong repository/head repository, wrong PR association and non-CI/non-PR/noncompleted/nonfailure run metadata, and never publishes successful readiness after an API failure or missing evidence.
  - Actual explicit and automatic selection accepts eligible older same-PR failures without current-HEAD equality; bounded fallback selects only an eligible selected-PR current-HEAD failure among its existing thirty results and never substitutes another PR, old SHA or an unverified selection.
  - Actual fresh enabled and disposable-updated Copier projects execute installed preparation through the same credential-free Node CLI scenarios and preserve pre-existing product, configuration, policy and plan-history bytes without post-install managed-code repair or dirty-source-only update assumptions.
  - Existing root/template workflow inventory, conditional installed workflow registration, current overlay membership and enforced patch-only/read-permission/prompt/dependency protections still pass the unchanged distribution checker.
completion_witness_map:
  - {"condition_sha256":"sha256:30ec87e496f4a1e12ad5ac2a98eb0511f2b971b0e434f6454bc6d6a55734b78a","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e674da21a751f12ea5b26ee3797b0071f74154bc42e3d27132f524c5774054ca","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e2e6ba0dcbc77b635384d0eb4bb541987f4ff6e144e1eb4ed8c39492b86c635a","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:fc9b8c496f39d248809764f4e096e94ae5b08882890741ecc2f02007ce09852b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:c19da06c0de52ae3a77378482f10e3f545a8430ca2796cb7a0f397e4b9b5f3e1","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - .github/workflows/codex-ci-autofix.yml
  - template/.github/workflows/codex-ci-autofix.yml.jinja
  - tests/validation_tools/generated.py
  - scripts/validate-changes.py
  - docs/agent/CODEX_CI_AUTOFIX.md
  - template/.project-agent-workflow/docs/agent/CODEX_CI_AUTOFIX.md
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - CHANGELOG.md
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/469-match-native-metadata-responses-to-fresh-requests.md
  - docs/plan/checked/2026/10/16-31/468-separate-noncredential-local-policy-children.md
  - docs/plan/checked/2026/10/16-31/467-check-github-publication-prerequisites-before-implementation.md
  - .github/codex/prompts/ci-autofix.md
  - template/.github/codex/prompts/ci-autofix.md
  - scripts/project_workflow/process_runtime.py
  - template/.project-agent-workflow/scripts/process_runtime.py
  - tests/validation_tools/support.py
  - tests/test-validation-tools.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/copier-update.sh
  - tests/smoke.sh
  - copier.yml
  - template/.project-agent-workflow/scripts/validate-changes.py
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
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 手動入力をworkflow eventから読み、要求したPR・明示runの返却IDと同repo・対象PR・failed CI/PR-eventの対応を確認してからreadyにする。不足・不整合・別対象のmetadataを成功として受理せず、実Node CLIと実prepare本文で確認する。
  - 同PRの古い明示runと、PRが進んだ自動triggerを維持する。ID省略は既存の30件内でcurrent HEADかつ対象PRのrunだけを選び、別PRの同branch/SHAや古いrunで代用しない。
  - root・template・新規生成・使い捨て更新の実workflow本文で同じ照合が動き、既存の製品・設定・方針・計画履歴を保持する。認証情報や実サービスを試験の前提にしない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9a7847769f711677d825980441816468f0969458840834c356ee7476b24fddf5","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:9088474f15c03261e4ac870367177eae0360d9822d4c042bc80dd197d37b116f","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:5737184a4bc61f91e261946adf2ed92c0fc8f6debe20a407053023a5ef4625c7","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: CIの失敗runを対象PRと照合する。

## Decisions

- Use the published owner-approved pinned-control caller-maintenance procedure with parent-owned actual evidence. Preserve accepted467 original execution/pointer/journal/reviewer registry/adoption pin, observed history and unknown consumption; no replacement execution ledger/controller or synthetic native receipt.
- Keep the target local managed publication only. No remote push, PR/Issue mutation, merge, payment, account/permission change, other-project update or operational adoption. Actual refusals stop only their affected operation; never resend an unsettled effect or use another backend/account/model to bypass it.
- Read manual string inputs from context.payload.inputs, normalize only valid positive safe numeric identities, and remove the undeclared core.getInput input path rather than add an environment bridge. Verify returned PR number and explicitly looked-up run ID against the actual request.
- Use one small inline run-eligibility helper in both workflow sources for the shared same-repository/head-repository, selected-PR, CI, pull_request, completed/failure and valid-ID conditions. Explicit selection performs one existing-permission repository-scoped getWorkflowRun; automatic uses its trusted payload and fallback its returned list, not redundant lookups.
- Keep explicit older same-PR runs and automatic triggers after PR advance supported. Apply current-HEAD equality only to the existing bounded thirty-item fallback, now requiring actual selected-PR association. Do not add pagination, retry, another authorization source or a generic protocol controller.
- Preserve authenticated GitHub/OpenAI context, permissions, jobs, patch-only mode, checkout/prompt/dependency guards and artifact-only effects outside preparation. Load no helper from untrusted PR code before target admission; local synthetic Node fixtures receive no real credentials, account HOME or NODE_OPTIONS.
- Reuse existing GeneratedCiTest and accepted local-process primitives for actual Node CLI execution of each real preparation body with synthetic services. Do not pin source/helper spelling or merely echo forwarded inputs. Keep existing optional Node availability behavior outside this focused feature; actual acceptance requires observed non-skipped CI cases on the explicitly selected existing runtime, with hosted node20/profile/account behavior unclaimed.
- Construct ordinary actual Copier fresh/update fixtures with explicit obsolete/current source commits, complete current inventory in both baselines and no post-install managed-code copies. Preserve project-owned product/config/policy/history bytes and default-disabled plus legacy-direct_push patch-only delivery. Register the missing generated CI manual exactly once in the existing update-source inventory; do not add duplicate workflow membership.
- Register both workflow paths with the existing root early behavioral caller map; the existing generated test domain and inventories already cover their own paths. Do not add a second registry or root-only test commands to the differently purposed generated selector. Keep unknown correspondence explicit and all focused/full commands unchanged.
- Retain the actual469 early update diagnostic stop (static0/update1; exact shell scenario unknown) without retrying or waiving that unchanged failed operation. Record permitted print-only selection and separately execute declared focused/full witnesses; the Git-family correction and successful whole-scenario update diagnostic remain whole-task obligations before overall completion.
- Update both CI manuals, the source-evidenced audit and changelog. Record accepted local469 product/archive, corrected manual input evidence and every changed/unchanged CI selection role without claiming whole Git/subprocess/startup/test-producer coverage.
- Parent owns every product write, exact-target independent review acceptance, all own locked focused/formal results, normal commits, complete/finalize/archive and managed publication. Candidate code stays in declared offline fixtures before clearing review and unchanged full validation; preserve all failed attempts/findings beside subsequent evidence.

## Tasks

- [ ] Update root/template preparation together: bind actual manual event inputs and requested/returned PR/run identities, introduce the narrow shared eligibility helper and migrate explicit/automatic/fallback consumers without changing each branch HEAD rule or authenticated patch-only jobs.
- [ ] Extend existing GeneratedCiTest with actual credential-free Node CLI execution of real preparation bodies for normal manual/automatic/fallback traffic and hostile input/metadata/API cases. Prove no false readiness and correct selected PR/run/SHA, with no Git/auth tools or real service requirement and no incidental source/wording assertions.
- [ ] Exercise normal Copier fresh-current and explicit-obsolete-to-current updated installed workflows, including normal and wrong-target cases, preserve product/configuration/policy/history bytes and avoid dirty-source-dependent commits or managed-code target repairs.
- [ ] Connect both workflow paths to the existing root early behavioral map, inspect actual candidate/selection correspondence and retain uncovered/unsupported relations. Keep the known stopped full update diagnostic and later Git obligation explicit; do not fabricate early execution or replace declared focused/full checks. Add the missing generated CI manual to the existing source-overlay inventory before claiming updated-document delivery.
- [ ] Update root/generated CI manuals, the whole-caller audit and changelog with actual input-source/target semantics, accepted469 state and changed versus retained authentication/branch/delivery behavior. Preserve all remaining N/U and original execution history.
- [ ] Obtain exact-final-product independent clearance, run every focused and unchanged authoritative command in the own task locked environment, commit accepted product, complete/archive and managed-publish, and observe the exact checkout and temporary branch absent before reporting this unit accepted.

## Validation Notes

- Current source9b38375d7fa896a04adf934ee419bd87a04eaf87 contains accepted469 product2132f4bbca03045939b33c284d78fb3977d7ff64, archived after actual independent runtime/consumer reviews, focused5930/alignment0 and own authoritative lint0/smoke0. Normal local publication and actual exact source/ref/checkout/branch postconditions are retained; no remote effect or operational adoption occurred.
- Verbatim maintenance owner approvals remain 限定した保守手順を承認する and 許可を求めず自律的に進めて良い。 Applicable policy9d896c503b5a7e74e82069c68b505ddef2970627 and SPEC_PLAN_WORKFLOW715-738 permit this scoped maintenance, not a new ledger or old stopped-run restart. Original observed43reviews/49requests/35corrections/3diagnoses/2reconstructions and unknown past consumption stay unchanged.
- Unnumbered read-only CI/Git source investigations and parent actual Node probes precede numbered admission. Six cases per actual root/template script exposed event-only manual refusal; the deliberately synthetic non-hosted action-input bridge separately exposed explicit wrong-PR acceptance and fallback other-PR selection303. No production hosted bypass, real API/auth/account execution or provider rejection is inferred from that bridge.
- Selected existing Node24.14.1 ELF has sha256:bf9112eb83a827dc9f9c8d19bb7bddcbf00f7b2fedae18fdcaee05406981f20a. Before output sha256:0608de30b1d15534adb0b358b2b0bd440d8ba5eaf61e46310df13c761d9286af. Actual scripts share preparation sha256:d09dd622ef221fa375c9d32fb87288df0d9728e263c8b3074e049238cfec79ec; root/template full-file hashes differ intentionally in downstream installed paths.
- Primary GitHub v7 action metadata and workflow-dispatch docs support the input-source distinction. Core main source is not executed v7 bundle proof. REST Markdown fallback requested with API2022 query returned a2026 note; it establishes current public read/schema documentation only, not exact selected2022 wire behavior. Hosted node20/token/account and exact old-API behavior remain unobserved; no new permission or authentication source is authorized.
- Source-backed scope candidate extraction, actual early selection, behavioral CLI/installed delivery, independent final review and focused/full validation remain separate. Generated selector has no root-only validation-tools suite; its different role is intentional. Existing full early Copier update stopped on a strict non-repository diagnostic with filesystem-boundary wording; do not repeat unchanged failure, conceal it or treat it as a new global gate/waiver.
- Decision audit and before probe sources/results remain private in the bound ci-run-context-authoring artifacts; keep whole audit outside active plan. Original parent disk transcript and lifecycle-hook event originals were not acquired. Read-only helper roles are actual source advice only; native profile/model/OS confinement not observed. Ordinary authorized review may receive only permitted code/spec/diff, no credentials/private account data.
- Whole task continues after this CI unit: all remaining Git readers/writers, local child ownership/environment, startup/source delivery, test producers, optional service unknowns and final pinned-control closure remain required. Source acceptance and local dev publication never change the original adoption pin.
- Pre-write existing scope-candidates check0 reserved470 at inpute6e0980. Parent verified the actual inventory and its only-listed-files copy/stage loop: generated CI manual is absent, so add that exact inventory file as ninth scope path and recheck the same binding before plan/product writes. Generated selector416-447 explicitly lacks root-only suites; keep that intentional counterpart difference. Move helper-sharing structure to decisions/source review; completion branch predicate now states only behavior its command can witness. Retain original audit/input/check bytes and all unknown dynamic membership.
