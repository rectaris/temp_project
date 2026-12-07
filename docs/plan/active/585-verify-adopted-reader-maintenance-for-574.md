# Verify the adopted required-spec reader maintenance correspondence and prepare plan 574 acceptance

status: in_progress
primary_invariant: The recorded correspondence binds only the exact accepted plan 581 maintenance bytes already inside the adopted control closure; plan 574 requirements, scope, validation, retained classification and stopped history remain unchanged, and no execution admission or acceptance is fabricated.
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
  - {"evidence":"Checked plan 581 product 4772b0fa is in main; the required-specification read uses MAX_BYTES*8 at parallel-plan-state.py:2268 in Root and template. Checked plan 582 product 9ffdd191 supplies the maintenance correspondence check used by fresh source admission.","kind":"existing_mechanism"}
  - {"evidence":"Adopted pin e5eddc7e (set by cd90b020 on 2026-11-24) contains both products; both group-control paths are byte-identical between 4772b0fa and e5eddc7e (sha256 34858497b341d7fd). Both paths are members of the adopted control closure list in plan-execution-state.py.","kind":"existing_mechanism"}
  - {"evidence":"Original fresh574 execution 13bddadc failed group-init because the intact routed workflow specification exceeds the generic 65536-byte read; confirmed diagnosis 68171c79 and single-defect repair_required 495e80f3 are retained unchanged in plan 574.","kind":"reproduced_defect"}
  - {"evidence":"Current routed workflow specifications still exceed the former limit (Root 241392 and template 251151 bytes) and fit the finite MAX_BYTES*8 bound (524288); the strengthened group case and the 13-case serial set pass on current main in Root and fresh installed modes (PR #86 reproduction).","kind":"existing_mechanism"}
  - {"evidence":"Plan 574's stopped execution ledger, canonical reviewer registry and retained original evidence are parent-owned and absent from this VM environment; the workflow specification forbids reconstructing them, so the fresh admission itself remains gated on their presence.","kind":"existing_mechanism"}
completion_conditions:
  - Root/template group control correspondence remains enforced by the existing checker, and the adopted pin revision carries the exact accepted plan 581 maintenance bytes for both group-control paths, as recorded in the correspondence record.
  - Real group initialization reads the intact actual routed workflow specifications above the former 65536-byte limit, while oversized required specifications, unsafe specification files and oversized ordinary group artifacts still refuse before state or member effects.
  - Root, fresh generated and all seven real update consumers run the group case with the existing serial cases through the sole strict inventory, and every copy, stage, conflict, deletion and owned product, policy, configuration, history and validation assertion remains unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:c0fa54a74175fffa0ee4860486e4e81ea4e53f0886a44aa52e0c859c9ebfd503","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:4b4a8e32be61b6d42c236aa18ed5fd6de945acfbd8c9920f73e83d663fe421a3","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:987ffbf8e3fc89c222f61f058a4a2a8193ad10b8ab3bc8c224ff84725a6a12f8","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - docs/agent/audits/2026-12-07-required-spec-reader-maintenance-correspondence.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/574-confine-immutable-guard-startup-to-adopted-file-edits.md
  - docs/plan/checked/2026/11/16-31/581-bound-required-specification-reads-during-group-startup.md
  - docs/plan/checked/2026/11/16-31/582-bind-accepted-maintenance-to-retained-repair-source.md
  - scripts/parallel-plan-state.py
  - scripts/plan-execution-state.py
  - scripts/create-root-plan.py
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
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The correspondence record binds the accepted 581 product and checked archive, the 582 correspondence product, the adopted pin and its setting commit, with byte-identity of both group-control paths between the accepted product and the pinned revision.
  - Existing group and session authority, generic artifact limits and refusal protocols remain intact while intact routed specifications above the former limit are read within the existing finite bound.
  - Plan 574's bytes, status, deferred reason, retained classification and stopped history are unchanged; this plan records the correspondence only and does not accept plan 574 or source 573.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:36995a7dd7a9df167e743686b99cdc07551afda351ded135219963904810c39c","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:2ad8a46c474f1ae880b4a1c25374ba54c96b0bf320f101a95318dae46306069c","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:74da66c077aa391ef792abdcf2e12af79300b3ca132d98c65f5be693d42d4a24","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Plan 574's fresh checked-repair-resume admission requires its stopped execution ledger, the canonical reviewer registry and the retained original evidence for execution 13bddadc; those parent-owned records are not present in this VM environment and must not be reconstructed. This plan completes only the repository-side correspondence; plan 574 acceptance itself remains gated on that admission.
  - No change to the adopted pin, plan 574, plan 573, any stopped ledger or any reviewer registry is authorized by this plan. A step whose own procedure requires a further separate explicit owner approval stops before that step; the owner's 2026-12-07 approval to proceed toward acceptance does not replace it.
checked_summary_ja: 必須仕様リーダ保守の採用対応を確認し、計画574の受入れ前提をそろえる。

## Decisions

- Do not re-implement the reader maintenance: checked plan 581 already delivered it and checked plan 582 already delivered the correspondence machinery; both products are inside the adopted pin revision e5eddc7e.
- Treat the existing pin as the operational adoption for this maintenance: the pin-setting commit cd90b020 adopted the closure revision whose group-control bytes are identical to the accepted 581 product; do not move the pin again for the same content.
- Record the correspondence as a dated audit record under docs/agent/audits/ plus a changelog entry; keep plan 574's bytes, status and deferred reason unchanged and do not relabel this record as plan 574 acceptance.
- Keep the fresh plan 574 admission and acceptance behind the retained stopped-ledger gate; missing parent-owned records are reported, never reconstructed or replaced from repository notes.

## Tasks

- [ ] Verify the accepted 581 product, its checked archive, the 582 product, the adopted pin and closure membership against the actual repository, and record the exact digests in the correspondence record.
- [ ] Run the declared focused validation in this environment (template checker, plan-execution-state tests) and record the results; run the Copier update witness through the pull request CI.
- [ ] Publish the correspondence record, the changelog entry and this plan through the normal pull-request route; leave plan 574 and every stopped record unchanged.
- [ ] Report the remaining admission gate for plan 574 (stopped ledger, reviewer registry and original evidence) to the owner without reconstructing any of it.

## Validation Notes

- Authoring follows the owner's 2026-12-07 approval to proceed with the maintenance in a form that leads to plan 574 acceptance; that approval does not replace any separately reserved owner decision in the admission procedure.
