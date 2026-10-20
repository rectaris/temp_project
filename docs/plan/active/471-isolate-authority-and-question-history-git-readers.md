# Isolate authority and question-history Git readers

status: in_progress
primary_invariant: Immutable authority and committed-question history reads use trusted noncredential offline Git and owned bounded capture without changing history semantics, accepted control identity, normal writers or remaining whole-audit obligations.
task_types:
  - planning_docs
  - template_workflow
  - security
  - read_only_delegation
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained actual question-set CLI at source1be54b8 selected caller-PATH fake Git and passed a nonsecret GH_TOKEN canary; normal committed low/ordinary/high fixture exited0. Read existing evidence; do not repeat the unchanged before probe.","kind":"reproduced_defect"}
  - {"evidence":"Accepted process_runtime.capture provides explicit environment, per-stream bounds and group termination before leader reaping. Parent traced authority immutable calls and question history/batch/ancestry. Native repo_explorer and change_reviewer actually started with configured models/read-only runtime; this is not a product receipt.","kind":"existing_mechanism"}
completion_conditions:
  - Actual authority and history readers select system Git, omit caller credentials/PATH/config/loader overrides, disable replace/lazy-fetch and global/system configuration, and retain failed/missing-object refusal without invoking a repository filter or a remote helper.
  - Within explicit query budgets, authority inventory/identity/ancestry and history first-addition/labels/batch stdin/oversized exclusion retain results; ancestor0/1 remain distinct from errors. Reports above64KiB work; metadata over64MiB and query deadlines refuse without a partial report.
  - Authority keeps60seconds/32MiB per stream. History uses a300second whole-query deadline including stdin staging,64MiB metadata streams and size-derived admitted blob budgets. Owned groups terminate before leader reaping on success, failure, acquisition error or limit; existing capture defaults remain unchanged.
  - Fresh and ordinary disposable-updated installed authority consumers execute the delivered current companion without post-install repairs, preserving project-owned product/config/policy/history. Root-only question-set remains root-only; current inventory and alignment checks pass.
  - Existing deterministic checker enforces root/flat runtime and authority alignment and current source/generated registration, with no new parallel registry or policy/controller-adoption change.
completion_witness_map:
  - {"condition_sha256":"sha256:aa599704787b2fa48d50f866c153866ff725198bc854b595f487b2fec09e7b31","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:a60d942ebc3c3c378cba1c4ad10bb8f6cb4d3145ea0b790ea8b4202fdebed28e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:7b02a79ca3f4915149abcced77f85c2330a84225b8b9361ea96d4b9ff12e2933","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:6daeddb2b99fca0007341f937dc5094431b2ffc0968f11b08547865ac20f2a17","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:15ac3c87bad3c5cce8d8fb53ae000f43293c84174d43f5db03a388045a0980c0","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/process_runtime.py
  - template/.project-agent-workflow/scripts/process_runtime.py
  - scripts/project_workflow/parent_authority.py
  - template/.project-agent-workflow/scripts/parent_authority.py
  - scripts/build-plan-question-set.py
  - tests/validation_tools/process_runtime.py
  - tests/validation_tools/parent_authority.py
  - tests/validation_tools/question_set.py
  - scripts/validate-changes.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - CHANGELOG.md
  - tests/fixtures/question-set/construction-protocol.md
preservation_scope:
  - none
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/472-bundle-offline-feature-fixture-runtime.md
  - docs/plan/checked/2026/10/16-31/473-enforce-native-authority-delivery-alignment.md
context_files:
  - docs/plan/checked/2026/10/16-31/468-separate-noncredential-local-policy-children.md
  - docs/plan/checked/2026/10/16-31/469-match-native-metadata-responses-to-fresh-requests.md
  - docs/plan/checked/2026/10/16-31/470-associate-failed-ci-runs-with-selected-pull-requests.md
  - scripts/project_workflow/publication_preflight.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/copier-update.sh
  - copier.yml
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
  - 認証不要のauthority/history Git読取りを共通の明示環境と有限captureへ移し、caller PATHと不要な認証設定を受け取らず、暗黙fetch、置換、外部実行へ進まない。正規writerとworktree比較の別用途は維持する。
  - 実authorityと質問集合CLIの履歴、ancestryの0/1、batch入力、oversized計画除外を維持する。historyは入力準備込み300秒、metadata64MiB、blob本文は事前size照会から導く上限を明示し、超過を部分成功にしない。64KiB超の正当な集合も確認する。
  - rootとtemplateを同時に改修し、新規生成と通常の使い捨て更新のinstalled consumerで動作と製品・設定・policy・計画履歴の保持を確認する。残る全N/UとCopier診断失敗は未完のまま引き継ぐ。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:9018620ec3ff8d7c028859655706fd6f1aa421e5725a27ea784c92d9a6570308","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:8641e664becc5627319a7016f97a39ce6fd302b1c2345f2debfa08ebfc084ea5","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:1010eeccfe5ed26c341821e313924e38e548515a22723637a2ad647016790ee3","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: authorityと質問集合のGit読取りを分離する。

## Decisions

- Use the owner-approved pinned-control caller-maintenance procedure715-738 with parent-owned actual evidence. Keep original accepted467 execution/pointer/ledger/journal/reviewer registry/adoption pin and all observed/unknown history unchanged; create no replacement ledger or synthetic receipt.
- Local managed publication only. No push, PR/Issue mutation, merge, payment, authentication/account/permission change, other-project update or controller adoption. Actual refusals stop affected operations; never resend unsettled effects or switch backend/model/account.
- Reuse process_runtime for explicit trusted offline Git query context and owned capture; migrate all immutable authority/history calls including direct ancestry. Keep authority60seconds/32MiB; history metadata has an explicit64MiB query bound and300second whole-query deadline, with oversized-output/deadline refusal, never a partial report. Remove obsolete subprocess paths.
- Keep authority immutable queries distinct from worktree normalization, ignore semantics and authenticated/intentional writers. No new whole-repository filter refusal for metadata/object reads. Disable implicit fetch/replacements/global-system config and interactive credential acquisition in this noncredential context.
- Preserve first-addition/labels/source, ancestor0/1 versus errors and exact batch stdin. Explicitly bound metadata/history output to64MiB per stream and the whole query to300seconds including tempfile stdin staging; this tightens the previous unbounded intermediate capture and child-only timeout boundary. Document the limits in the root-only construction protocol and test actual oversize/deadline refusal. Size-check blobs first and derive each admitted batch output budget from its declared sizes plus actual Git framing; oversized plans remain excluded, not a smaller aggregate batch cap.
- Load the delivered sibling runtime through existing managed-module conventions in root and flat layouts; preserve own source/required counterpart inventory and existing actual fixture producers. This unit does not finish the later startup/import audit.
- Obtain new independent exact-target native profile source clearance and execute all focused/authoritative commands in the own task locked environment before product acceptance. The availability probe is not final product review; retain explorer scope deviation and refused empty patch without retry.
- Use explicit obsolete/current source commits and actual fresh/disposable-update installed authority consumers. Initialize synthetic fixture Git with a credential-free canonical origin so a real installed identity/inventory operation reaches current code; never repair installed managed files or depend on dirty-source deltas.
- Keep every remaining audit N/U required: other metadata/worktree/writer callers, local children/sandbox/UV/Orca, startup/import/hooks/distribution, all test producers/embedded launches, optional configured CLI unknowns, final pinned closure and known all-scenario Copier update diagnostic. Plan470 is already accepted1be54b8; do not reimplement it.

## Tasks

- [ ] Add shared explicit immutable Git context and migrate authority/history callers with preserved limits, errors, batch and ancestry meaning.
- [ ] Add deterministic consumer-visible normal/hostile-environment, missing-object/refusal, bounded cleanup and history-boundary coverage in existing domains; keep intentional fixture writers separate.
- [ ] Exercise actual fresh and disposable-updated installed authority consumers, preservation bytes and unchanged source/generated/overlay registrations; inspect existing early correspondence without resending the known failed all-scenario update.
- [ ] Update audit/changelog with the exact changed/unchanged callers and all retained obligations; independently review exact final diff, execute focused/full checks, commit, complete/archive and managed-publish with actual task/branch absence.

## Validation Notes

- Baseline1be54b8 contains accepted4685340837/archive56a069d,4692132f4b/archive9b38375,470860857b/archive1be54b8. Retained direct authoring task was normally resumed after inactive lease and no pending journal; uv locked --check reported no changes.
- Original current-work still refers to accepted467 and has empty remaining_tasks; whole-audit completion does not follow. Known cumulative43reviews/49requests/35corrections/3diagnoses/2reconstructions and historical unknowns remain unchanged.
- Native0.162.1 actual CLI invoked existing profiles through native spawn_agent; runtime records report repo_explorer gpt-5.6-luna/low and change_reviewer gpt-5.6-sol/high, read-only/never. Explorer attempted an empty patch refused by pre-tool guard and ran extra git status; retain both and accept no blanket conformance or formal receipt. Parent verified source/runtime originals; provider-resolved model remains unobserved.
- Known469 early alignment0/update1 is retained. Exact historical shell scenario remains unobserved; current source348 is the first unguarded non-Git-copy validator invocation. No unchanged all-scenario rerun or failure waiver was performed.
- Original parent transcript/hook sources for this outer task are unavailable; actual native root/child transcript originals and bounded process outputs are retained in authoring evidence. Local-only evidence contains no real credential material.
- Initial native plan assessment: admission slice had no finding; dependency slice raised High on unbounded intermediate history versus finite capture, Medium on300second timeout staging, and Medium on absent canonical fixture origin. Keep actual results. This provisional revision explicitly selects fail-closed query budgets and documents their behavioral boundary; no product, historical accepted plan or owner requirement is changed.
- The initial deferral was for the independent copied-tool fixture preparation472. Its producer omitted the new runtime in an actual83-case candidate diagnostic; preserve that failure and the separate obsolete-clock-subcase finding.472 is now checked and locally managed-published as product1a08f2b90f15f8f3c013292bcabbb71bd5b471c6/archive3471b26956deb4dd826cebb54cab34db15678c37, with its exact task/branch removed.
- The second deferral was for473's missing static alignment enforcement, confirmed by independent preliminary review and actual aligned0/drifted0 whole-checker evidence. Its independently cleared four-file preparation is now product7a8777e89e4c006b545b3406c13c16c43ef9ecb6: actual changed private whole CLI coherent0/drift1, final focused0, own unchanged lint/smoke with599 tests OK and full563-case parser coverage. This resolves only that prerequisite, not471 acceptance.
- Normalize both predecessor paths to their actual checked archives under ordinary Rules149-152 before activation. Publish this in_progress state atomically with473's checked archival transaction; these authored bytes stay provisional, and the canonical source keeps471 deferred until that publication. No471 product work resumes before the normal managed publication succeeds.
- Normal manager inspect of the original471 task reports current_tip=accepted_tip=1b1966aa4c321703516df71176b37af5aa099247, the same boundary-parent-native-20261020 owner with inactive lease, and no pending resume. Renew that exact task through supported resume, preserve its actual dirty bytes before refreshing accepted prerequisite source, and rewrite no existing commit. Do not reset, clean, remove or recreate the retained candidate.
- Every original471 requirement, thirteen paths, acceptance/completion digest, witness, full validation, task and observed/unknown history stays intact. This is normal continuation, not a successor, descope, scope reservation or new execution ledger. The candidate remains unaccepted and unadopted and still requires its own exact-final native source clearance, actual installed-consumer proof and all declared focused/full validation.
