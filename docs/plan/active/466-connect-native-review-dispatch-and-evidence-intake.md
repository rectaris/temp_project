# Connect existing native review preparation to exact-state dispatch and evidence intake

status: in_progress
primary_invariant: Only actual native results bound to the same maintained execution, purpose, canonical packet, reservation and target reach the existing parent-owned admission path; preparation and private artifacts grant no new execution, diagnosis, acceptance or external-effect authority.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - skill_authoring
  - task_worktrees
  - external_services
  - referent_first
  - japanese_prose
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"At published ad84ea8629eaeb56d05af313eb5356938a051bb0 the actual locked runner help advertises prepare-native-review as formatting only, with no dispatch/intake command. baseline-observations.json preserves actual exit0 and output digest; current authenticated Issue37 remains unchanged since2026-10-15T17:13:06Z.","kind":"existing_mechanism"}
  - {"evidence":"Existing native_review_inputs.prepare validates adopted schema8 current state, explicit lifecycle path identity, reservation, target/specs and retained references, then emits the unchanged eight-field ReviewPacket without executing a model. Accepted465 actual native v11 proves that packet reaches hooks and canonical review intake; do not reimplement accepted #33.","kind":"existing_mechanism"}
  - {"evidence":"The unchanged canonical controller already provides route packet/check, actual manifest turn-zero/verdict/registry review intake and exact failed-target independent diagnosis. Its adopted closure excludes the runner and preparation module, permitting a thin shared extension without controller adoption, policy or ledger changes.","kind":"existing_mechanism"}
  - {"evidence":"Existing parent_authority.write_new and canonical atomic_write_private_bytes provide exclusive owned0600 first creation. lifecycle_identity_digest binds run and resolved path, not file existence. Current old0664/missing authoring evidence remains untouched; original path must be supplied when no stored preimage exists.","kind":"existing_mechanism"}
completion_conditions:
  - Normal review, route check and failure diagnosis use exact maintained references and existing canonical packets, preserve default read-only preparation and reject guessed lifecycle snapshots.
  - An explicit parent-owned native call through the existing ordinary read-only route records its real outcome without automatic retries, account/backend changes or preparation-as-execution claims.
  - Actual runtime manifest and receipt comparison binds the exact packet, target, reservation, purpose and reviewer session before the parent invokes unchanged canonical admission; stale, missing, unsafe or mismatched evidence cannot become success.
  - New private evidence is exclusively created owned0600 with content identity through existing safe writers; original bytes/modes remain unchanged and credentials or private bodies are not needlessly reproduced.
  - Thin mirrored entrypoints, modules and usage guidance reach fresh and updated consumers through the existing aligned inventories, while preserving all adopted controls and observing actual manual work and late validation outcomes.
  - Root and generated operational/skill guidance preserves the governing policy, holdout checks and unchanged authority boundaries.
completion_witness_map:
  - {"condition_sha256":"sha256:ea8eba8f35d4ee0c6f2c22161c471820474f5b5501ad2a17aa8835de4be0da6e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:fa1100cda3f47ca48e0cb27719ac5d34e06faaf01f89de51cc56eee12fe075ae","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:4079c699f8a4b6f5746d55448564444dbd59eb57d3df961e4a5e844fea827532","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:dc6784827d2fbe23a490e28810a0a3e26ca68923a78fa5a950b0175635181036","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:d0af0e2cda56541a72e20f999ba92e51e6f104f7c5dcd2b1f79d67d6b03e9bbe","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:b78afb31c24f69c5003b924a14f78ab5b86f71cf472ca24cc1742c88d0a0ee50","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
write_scope:
  - scripts/project_workflow/native_review_inputs.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - scripts/project_workflow/native_review_execution.py
  - template/.project-agent-workflow/scripts/native_review_execution.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py
  - tests/validation_tools/native_review_inputs.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/plan-execution-state.py
  - scripts/project_workflow/parent_authority.py
  - scripts/project_workflow/repair_validation.py
  - scripts/run-read-only-worker.py
  - scripts/check-external-service-policy.py
  - scripts/check-agent-log-manifest.py
  - scripts/check-root-agent-policy.py
  - template/.project-agent-workflow/hooks/agent_log_event.py
  - template/.project-agent-workflow/scripts/agent_log_manifest.py
  - copier.yml
  - template/.project-agent-workflow/ownership.yaml
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - tests/copier-update.sh
  - tests/test-plan-execution-state.py
  - tests/validation_tools/support.py
  - docs/plan/checked/2026/10/16-31/465-derive-advisory-scope-from-existing-registrations.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
  - .codex/skills/natural-japanese/SKILL.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 通常レビューと失敗診断で、正確な保存状態から入力を生成し、既存の正式経路で結果を照合できる。
  - 不存在・古い参照・不適切な所有／権限・別対象・欠落証拠を有効な成功へ変換しない。
  - パス推測と送信スクリプトの書き直しを減らし、処理の重複と必要な手動作業を観測する。
  - 新規証拠の安全な作成と、旧証拠の非改変を区別し、認証情報や私的本文を不要に複製しない。
  - #33で既に実装・受入済みの機能を再実装せず、診断中の停止や独立受入のgateを迂回しない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:b2f9a0e1fa952dc360f290b144b2bacc02f127064242ba9c23f9ac0b8ae5c56d","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:f297b8fecabe6bbef581349a9c2919e128353427db8cd5552697c1daed168e88","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:352c6e3fa2ee66b508738af1a8aa51f1f2724f5d57d7dc99aa20c4afe74aae26","authoritative_only_reason":"Only complete final declared operations and actual native/consumer traces establish end-to-end manual burden and late failures; narrower preparation or static output cannot establish dispatch and intake outcomes.","stage":"authoritative","witness":"scripts/lint-project-workflow.sh"}
  - {"acceptance_sha256":"sha256:9143cd46e4360b56f33270f089f50fa953e14ab5b4dd48b485df44ebcee084cc","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:c0fabd8ed97d5a93f79bff12aad66824d2340035064fd87722a4572645c84394","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 保存状態に束縛したnative呼出しと結果照合を既存経路へ接続する。

## Decisions

- Implement Tier2 serial parent-direct under adopted necessity-1 and unchanged controller60761972217e4aa8686213d2fa00bef02d474fe6; retain accepted465, original canonical reviewer registry, every actual request/finding/stop and unknown consumption. No writable helper or new authority.
- Keep existing read-only preparation and canonical eight-field packet; add thin purpose-explicit runner entrypoints and one mirrored common module for actual native dispatch and result comparison. Do not add a controller, ledger, reviewer framework, retry loop or implicit acceptance.
- Resolve maintained state/manifest/receipt references through existing readers. Require explicit original lifecycle path when only its digest is stored; validate identity without inventing file existence. Distinguish active review, unchecked route and exact failed-target diagnosis through existing gates.
- Use the unchanged ordinary native profile/model policy, external-service admission and readonly sandbox. Retain actual refusals/failures and unsupported provenance; no account/backend fallback, installation, new auth or payment. Only the parent invokes canonical receipt/diagnosis admission.
- Create new private request/process/receipt artifacts exclusively owned0600 using existing writers and bind their contents. Never chmod/copy old unsuitable originals to promote them; do not duplicate credentials or private evidence bodies.
- Exercise normal and diagnostic canonical consumers, stale/unsafe/missing/wrong-purpose counterexamples, genuine native effects and exact-source fresh/update consumers. Keep all original acceptance and unchanged focused/mandatory validation; record actual manual steps and costs, not unsupported comparative efficiency.

## Tasks

- [ ] Implement bounded purpose-aware exact-state preparation and thin mirrored native dispatch/result-intake entrypoints without changing adopted controls or acceptance authority.
- [ ] Prove actual CLI behavior, normal/diagnosis consumer boundaries, no invalid-evidence promotion, safe new private creation and unchanged old originals; exercise genuine native execution and exact-source fresh/update consumers.
- [ ] Obtain genuine exact-final-target native independent review in the original canonical registry, then run all declared focused and unchanged mandatory validation in this task worktree own locked environment.
- [ ] Record all five original acceptance outcomes and actual manual work/late failures, commit exact reviewed scope, complete/archive and managed-publish locally with checkout and branch removed; continue the next normally startable authorized feature.

## Validation Notes

- Authority is the current owner directive continuing the original sequence after accepted and locally published464/465; it grants no new external destination, payment, backend or controller adoption.
- Issue37 source is authenticated2026-10-15T17:13:06Z and its five acceptance texts are retained verbatim. Old issue statements about stopped #33 remain historical; accepted #33/#32/#39/#40 unit1 are not reopened or rebuilt.
- The advisory referent contract and full audit stay outside active plan. A successful readonly helper was partially accepted after source checks; its legacy focused-before-review claim was rejected for schema8. Another source selection was refused for private configuration before native dispatch and was not retried or rerouted; the parent investigated permitted source directly.
- All author-task private evidence, including this fresh declaration, is created0600 from the start. No old unsuitable declaration was copied or chmodded into admissibility. Missing lifecycle preimages and provider-resolved provenance remain explicit unknowns.
- Current-work verified accepted465 with no hold and next_action select_next_authorized_requirement. Carry known cumulative review34/request38/correction26/diagnosis3/reconstruction2 and unknown historical consumption through the existing next-plan admission.
- Read the complete applicable v1.4.5 migration guardian before disposable Copier copy/update operations. Do not modify ownership/copy protection or validators merely because advice lists them. No push, PR, merge, release, public link change or external issue write.
- Authoring-only validation: the own locked environment passed unchanged lint in825.234s and smoke in144.283s after staging the already-authored plan/index pair. The first authoring lint exited1 because its fixture copied the modified tracked index but omitted the new untracked466 plan. Independent source diagnosis confirmed that exact cause and no source defect was established; source code, requirements and validation commands were unchanged.
- That authoring diagnosis used a fresh readonly native session `sha256:9aba97620ea19033fe1c9a94f1ada0a208df9b1a6e8796661658d0fb1dd795ef`. Its process, manifest, actual failure and readonly membership facts remain in the author-task artifacts; it is advisory authoring evidence, not a canonical product review/diagnosis receipt. Accepted465, its ledger and the canonical registry were not changed.
- Authoring captures bind provisional plan `sha256:d23850ed427ec118df29a07c576a2f3f3c736f7fd6f5d86c3ed65d9cbb7d9b33`; only these Validation Notes were appended afterward. The original failure, local stop, independent diagnosis, unchanged-byte staging disposition and passing captures are retained. No Plan466 product implementation, product review or formal product validation has run before plan publication.
- After managed author publication, restore `.agent-artifacts/retired-tasks/direct-issue37-review-dispatch-author-20261018/` for `issue37/authoring-input-v3.json`, the full audit/evidence and `referent-contracts/issue37-native-dispatch/contract.json`. Do not relabel planning diagnostics as implementation proof or initialize a replacement for any stopped execution.
