# Enforce current serial plan scope in supported pre-tool file edits

status: replanned
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
  - read_only_delegation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual registered hook in a normally owned active serial fixture admits a proposed two-unlisted-path patch although scope is only allowed.txt; the unowned-primary control blocks. Proposed effects never ran; protected fixture bytes stayed unchanged. Observation sha256:77b85ffc3d02eb8597c05439622273246b0c396f2a338c74bc384efcec7318a0.","kind":"reproduced_defect"}
  - {"evidence":"Existing source-published frozen C supplies old/new exact scope and original/promoted custody through real disposable schema4 publication/new admission; stopped/unpublished authority refuses, old state/journal/pin stay unchanged and neither proposed file is created. Observation sha256:ea3e32def57f92392b9126a6a11dc35adb8425e0e6f1122e19e7931ec5889f18.","kind":"bounded_prototype"}
completion_conditions:
  - Root and generated hardening hooks retain the exact correspondence enforced by the existing registered template checker.
  - Existing supported edit target/envelope, task/session, direct and grouped hook protocols retain their actual normal/refusal behavior.
  - An adopted serial hook refuses every unlisted, mixed, moved or escaped product target and unknown/stale/wrong-bound authority before any proposed edit; valid current scoped targets remain permitted.
  - The same two necessary paths remain unpermitted under stopped or unpublished authority, then become permitted only after unchanged-requirement verified reconstruction publication and fresh supported admission; old bytes and legitimate lifecycle paths remain intact.
  - Real Root, fresh generated and every supported updated installed hook/C consumer enforces the bounded serial decision while preserving project-owned product, policy, configuration, history and original validation.
completion_witness_map:
  - {"condition_sha256":"sha256:e9dcf5c4654b2cbebaf336670b389257e84bae80d306d0ea2bde1010d14a7abe","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:b75c0e692b429412316ad6cb844536b11e1f42bc1a28014338879205ffc09fe8","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:d5c70eafa08113096393a4eba3524b40a3a0a7396991441c60f3f30fd4a7bdf4","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:e9bb2b8d99374c57426c6721c163b0aca6a599219a57cf006f68b136ecfbdeeb","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:a2c5eb97e3a44747fdca7ce690f3c45d090df5f72b24c6e2d80040f1b1c0ff09","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - .project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/plan-execution-state.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/parallel-plan-state.py
  - scripts/restructure-plan.py
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/security_rules.py
  - template/.project-agent-workflow/scripts/tool_command_context.py
  - tests/test-hooks.py
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-hooks.py
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Supported adopted serial pre-tool file edits use existing canonical current execution and exact original/promoted task custody to reject unlisted or uncertain targets without manufacturing permission; valid current scope is permitted.
  - Requirement-preserving formally published scope revision admits the two exact additional targets only through fresh supported authority, preserving original stopped state/journal/findings/known and unknown history.
  - Existing direct, legacy/unadopted, grouped and validated serial lifecycle authority remains governed by its original protocol; the new caller changes no frozen controller/guard, adoption, owner/account, permission or payment authority.
  - The existing checker-enforced root/template hook correspondence remains intact without a new module, controller, approval ledger, validation allowlist or command matcher.
  - Actual Root/fresh/all supported updated hook consumers run normal and refusal cases with unchanged project-owned product, policy, configuration, plan history and mandatory validation behavior.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:23cb32ef4c51360a3a34cc648a2c524afa3c0add0480ce38d9857e5ee94ed682","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:16b513f0bfe73de70c978d30fe03292d850ac2a17f795d282d440f2c6b67d42f","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:ad3cc04a57ad7ac7848246f25d793bd7c44452c34850905043756b6d8ac0ead7","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:db727649fde4e2a0810796c7c929ae0afcf6ac45eb0b906d093da47f91d1daf6","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:fdb99c9821fd763c04e1fcb5178e61fde8a3a8e6fe65238686fdf2dc57768151","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/572-enforce-current-serial-plan-scope-before-file-edits.md
replan_contract: docs/plan/replanned/contracts/572-serial-file-edit-installed-consumer-inputs.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
inherited_acceptance_digests:
  - sha256:23cb32ef4c51360a3a34cc648a2c524afa3c0add0480ce38d9857e5ee94ed682
  - sha256:16b513f0bfe73de70c978d30fe03292d850ac2a17f795d282d440f2c6b67d42f
  - sha256:ad3cc04a57ad7ac7848246f25d793bd7c44452c34850905043756b6d8ac0ead7
  - sha256:db727649fde4e2a0810796c7c929ae0afcf6ac45eb0b906d093da47f91d1daf6
  - sha256:fdb99c9821fd763c04e1fcb5178e61fde8a3a8e6fe65238686fdf2dc57768151
checked_summary_ja: 逐次計画の編集前に正式な変更範囲を照合する

## Decisions

- Tier2/classA/high-risk/low-ambiguity parent-direct implementation only. Use the normal prepare-parent-direct admission and original native read-only independent review. No writable worker, frozen C/guard/control/policy/pin change, new owner decision, model/profile/account/provider, rights/payment or code push.
- Extend only the existing mirrored pre-tool caller with private logic; keep file_edit_refusal and its actual target parser. Reuse safe Git and verified original task/source ref to load the source-published adopted C bytes with its real physical C path, then existing pin/context/canonical pointer/state/task/execution/scope checks. No helper module, cache, advisory-as-authority or second controller/ledger.
- Check each actual lexical and resolved file/move endpoint, not only its existing parent directory. Missing, ambiguous, cross-task or out-of-scope targets refuse before the proposed edit; unknown never grants. Necessity or unpublished revision is not current write authority.
- Retain explicit direct/legacy/unadopted and verified grouped protocols without implying new serial guarantees. Reuse existing enrolled-member authority, not directory existence. Permit only existing canonically validated lifecycle paths under their existing state/task authority after product permission closes; do not block legitimate authoring/replan/accepted closure.
- Use existing governed fixture/actual C, guard, reconstruction and immutable original task selector. Add optional exact extra-scope paths to the existing promotion fixture with unchanged default behavior. New regressions exercise actual hook decisions and post-revision allowed file effects; never mock authority or apply proposed unlisted edits before denial.
- Register explicit Root/installed branch argv for new cases in Root/fresh/all-seven existing update lanes; keep all original assertions/consumers. No set positional reset, opaque forwarded argv, validator extension, profile substitution, generated-output repair or live downstream update. Read the full existing migration guardian before any v1.4.5 step.
- Keep original artifact presence unknown; two needed scope paths do not prove both historical files were absent. The hook decision is not atomic protection throughout a later external tool write, arbitrary command/filesystem interception, semantic truth, owner identity or all-effect coverage. Keep original55/56/57/40 residual conditions open unless independently proven.
- Run declared static-first full focused commands, genuine current-target original pinned native clearing review/canonical registry, then both unchanged original authoritative commands in this task own locked environment. Record an actual formal failure before diagnosis/correction; retain every failed target/finding/unknown without resetting old executions.
- Accept and scoped-commit only the exact cleared five-path product. Preserve the protected summary through the existing provisional completion/archive/publication transaction. Inspect and use the immutable original task selector after any promotion, normal-publish from surviving source cwd, require exact checkout/branch retirement and maintained source restoration before reporting success.
- Use fresh configured exact-effect GitHub gates/server readback for proven original55/40 subfacts only. Do not tick/close unmet whole conditions or treat prototype/helper/plan publication as Issue achievement. Preserve accepted571, source561 and478 stops, findings and known/unknown history.

## Tasks

- [ ] Implement the bounded supported serial file-edit target/current-authority checks in the existing mirrored hooks without changing frozen control or existing nonserial/lifecycle protocols.
- [ ] Add actual unlisted/mixed/move/escape/changed-authority refusal and valid-target behavior, plus the unchanged-requirement two-path formal publication/new-admission path with original stopped bytes and custody preserved.
- [ ] Register real Root/fresh/seven-updated installed consumers with explicit argv and all original preservation checks; run the declared static-first full focused commands on the exact candidate.
- [ ] Document bounded guarantees and unknowns, obtain genuine exact-target native independent clearance, run both original authoritative commands unchanged in the owned locked environment and canonically accept only that product.
- [ ] Scoped-commit, prepare provisional ordinary closure without summary changes, normally publish and retire the exact task, verify maintained source restoration and reflect only proven original Issue conditions through exact gates/readback before any success report.

## Validation Notes

- Parent decision audit and advisory referent contract are outside active plans; observation sha256:c5897d17193a5aa17b6782b46440529cc0e08789384c13377f8982111729be46. Offline fixture/prototype evidence proves only feasibility, not genuine review, new source authority, product acceptance or Issue completion.
- Actual source baseline is accepted local dev73fbe78322fe7557dad3f932835bd6bec8475fa1. Plan571 product eaa62374b947f3e8b5e1892865143350eb3be02f and original561/478 stopped history remain untouched; no new execution or budget exists for these authoring bytes.
- Authoring is confined to its exact task checkout and remains provisional until normal source publication. Implementation starts only from the published active plan, its separately prepared exact checkout and fresh supported parent-direct admission/route/gate.
- Both original authoritative commands and all original conditions remain unchanged. Use only own uv run --locked environment; retained approved2.0.15 may be selected only in validation-child PATH where existing immutable fixtures need it. No host2.2.7 invocation, global/native PATH change or model/account/pin override.
- The historical artifact-absence property and post-hook decision-to-effect interval remain unresolved, not waived. This bounded serial hook implementation supplies no whole55/40 checkbox, all-effects guarantee, source refusal release or operational controller adoption.
