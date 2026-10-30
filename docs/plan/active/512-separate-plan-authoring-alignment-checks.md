# Separate existing plan-authoring alignment responsibilities without changing checker behavior

status: in_progress
primary_invariant: Existing template-checker authoring predicates, failure messages and execution order remain unchanged while their two responsibility blocks become independently inspectable within the same root-only checker; all other checks, generated artifacts and authority remain unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Issue16 already selects two authoring blocks in require_sandboxed_plan_worker_alignment for same-file separation. Actual source1826-1831 checks library bytes/modes;1844-1863 checks markers and root/generated entrypoints. Neither needs new module/import or changed predicates.","kind":"existing_mechanism"}
  - {"evidence":"Move those complete existing statements into two no-argument require functions and call each at its original position. The existing read helper resolves authoring text; all failure strings and marker order can stay byte-exact. Root checker has no generated counterpart.","kind":"mechanical_transformation"}
completion_conditions:
  - The existing two authoring blocks have dedicated same-file functions called at their original positions; actual full checker and isolated before/after byte, mode and marker violations retain exact rejection messages/order, with unchanged other checks and generated source.
completion_witness_map:
  - {"condition_sha256":"sha256:d064395321c72135165b34f67112093c462e673e23bcf82338a2d967006d4ffa","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/check-copier-template.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/create-plan.sh
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A representative authoring-library or command-alignment change can be traced to the two extracted same-file functions and unchanged specification/checker witness without reading unrelated worker checks; actual success and mismatch cases preserve old predicates, diagnostics/order, root/template inputs and all mandatory validation, with no new import, policy or authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:a3116df2e7c390465ab66d8186d9c353613e42e3fa84cf59fcf044fc78e70860","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
checked_summary_ja: テンプレート検査の計画作成に関する処理を分離する

## Decisions

- Tier1 serial parent-direct work has exactly one indivisible acceptance item and two exact product paths. Preserve current necessity-1 adoption, cumulative observations and retained source478 non-runnable refusal; no controller installation or adoption is part of this task.
- Extract the library byte/mode block and the authoring marker/entrypoint block into two require functions in the existing checker and replace each block with a call at its original position. Preserve every condition, marker sequence, fail message and other check, including precedence against scope/repair checks.
- Keep the root-only checker root-only. No generated checker counterpart exists; generated libraries/scripts and their installation remain unchanged and continue to be inspected by existing root checks. Do not create a module, import, dynamic registry, distribution entry, compatibility shim or unrelated cleanup.
- Use isolated throwaway before/after fixtures for real full-CLI aligned success, independent library byte/mode mismatches, authoring marker/root/generated entrypoint failures and competing scope/repair defects. Keep those originals/captures local; add no source-text or forwarding tests.
- The original SPEC_PLAN_WORKFLOW Checked Authoring Input section owns the requirement correspondence; the root checker remains the executable validation entry. Record only observed reduction of the relevant read set, not human-time or productivity estimates.
- Main session owns plan authoring, product edits, independent exact-target review acceptance, unchanged validation, granular commits and managed local publication/retirement. Orca run run_03f1633ce803 provides read-only orchestration advice only; finished worker tabs are released.
- Use the already adopted7501 manager and execution controller from a verified accepted Git source materialization, never the separately PR43-only adopted manager or candidate code. Old cache-contaminated bundle and failed minimal-PATH prepare remain preserved; the same task was safely provisioned and resumed.
- Completion goal is local acceptance and exact source publication, not remote code push/PR/release/deployment. The current owner separately requests truthful GitHub Issue checkbox/completion updates and closing fully satisfied issues; each exact write still passes the external-service gate and preserves unknowns.

## Tasks

- [ ] Publish this checked bounded plan before product changes and prepare its exact plan-bound task checkout with adopted control.
- [ ] Extract the two existing authoring blocks without changing behavior or surrounding validation order, and update the existing changelog after actual smoke proof.
- [ ] Exercise actual before/after checker success and rejection boundaries, obtain genuine exact-target independent clearance, run every unchanged focused and mandatory command and accept only the matching product commit.
- [ ] Complete and archive normally, publish the accepted commit to the exact local source and retire the task checkout/branch; update only demonstrated Issue16 subconditions, map observed burden into Issue17 and select the next authorized remaining slice.

## Validation Notes

- Owner requests Orca-supervised autonomous reduction of remaining features/unknowns, evidence-backed Issue checkboxes and closure, continuing with a newly selected target after each completed bounded wave. No unrelated remote code publication or runtime adoption is inferred.
- Read-only orchestration independently confirms the exact two selected blocks and recommends retaining their failure order. Parent directly read the source, current Issue16/17/23 and accepted506/508/509/510 records; no earlier implementation is restarted.
- LSP advertises Ruff without references support, and the actual references request returns -32601. The known-symbol search finds the existing definition and one main call; no exported symbol is renamed or removed.
