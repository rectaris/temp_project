# Bind exact PR candidates to canonical parent acceptance and fresh source

status: in_progress
primary_invariant: Formal verification requires the exact PR source, product scope and candidate pre/post blob/mode changes to match one genuinely accepted parent execution with maintained independent review and complete unchanged mandatory validation, plus a coherent fresh matching PR head and finding; verification grants no apply, lifecycle or publication authority.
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

- [ ] Implement sealed verify-acceptance input and canonical historical-acceptance verification without creating review, validation, apply, lifecycle or publication authority.
- [ ] Bind exact PR source, scope and candidate pre/post blobs and modes to the accepted product commit, allowing only exact parent plan-authoring metadata before the parent source head.
- [ ] Require current coherent live PR/finding/head reconciliation and preserve every unsafe, missing, stale or rejected result without modifying source, intake state, parent ledger or histories.
- [ ] Exercise meaningful positive canonical fixtures and actual data-only Git/refusal paths through root/fresh/all-supported updates; mirror specification and changelog and smoke the retained real rejected candidate.
- [ ] Obtain exact-target independent clearing review and every unchanged focused/authoritative witness; commit and canonically accept only this scoped implementation.
- [ ] Execute canonical completion/archive and managed local publication/retirement; retain the separate one-cycle operational implementation and all unapproved remote effects.

## Validation Notes

- Owner instruction: 提案の方針で進めよ。 Preserve the complete approved roadmap; this implementation links candidate evidence to existing formal parent acceptance, not operational service startup or remote effects.
- Full unnumbered audit sha256:7eeac54d8f13ec69070cd0b8c44b42dffbfab8624a70468588208547f12e3345 and exact real candidate, independent rejection, original native/runtime/registry evidence and bounded canonical-reader prototypes stay private under pr-acceptance-operating-20261027.
- The actual PR24 selected finding was independently valid against the explicit requirements, but the exact candidate was rejected for unrelated changes at original lines96,121,148, including a classification regression. The existing selected text checker passed; it is not complete project validation or formal clearance. No candidate was applied or written remotely.
- The public PR head lacks docs/agent/delegation-policy.json. Native hook/profile byte compatibility alone does not establish current adopted formal execution control. Refuse unavailable formal prerequisites; do not copy current controls into that PR or infer source adoption permission.
- The existing canonical completion check from the pre-existing source checkout correctly refused managed write authorization. The chosen adapter instead reuses existing genuinely read-only historical-evidence predicates; it neither reopens the accepted run nor bypasses completion or task-binding guards.
- Owner selected 明示CLIで1巡 for operational proof: the existing allowed bot and PR24, acquisition/judgment/unapplied output only. Preserve the completed private evaluation and avoid an implicit second inference, resident service, settings change, push, PR write or merge.
- Provisional authoring passed both unchanged root commands in its exact task's own locked environment after staging only this plan and the canonical index. Plan, index, HEAD and staged tree remained unchanged: lint outputsha256:ae9d1e431ff29176c92f00f60fe93fc24de243c3229a0c60d81b6ab33938ef90; smoke outputsha256:640c5500340a26f078800428dd4db78c9424c945069e022842f3e71612b8225d. Complete private captures remain in formal-candidate-binding/authoring-validation-01.json; these are authoring prerequisites, not product validation.
- Three pre-effect authoring input refusals are retained unchanged: feasibility length, requirement length and read-only/write-role overlap. The accepted fourth declaration satisfies the canonical field bounds and separates immutable context from the same explicitly writable paths; no requirement, acceptance, safety, source, scope, authority or validation was removed.
