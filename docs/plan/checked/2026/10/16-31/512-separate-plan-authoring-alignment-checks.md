# Separate existing plan-authoring alignment responsibilities without changing checker behavior

status: checked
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

- [x] Publish this checked bounded plan before product changes and prepare its exact plan-bound task checkout with adopted control.
- [x] Extract the two existing authoring blocks without changing behavior or surrounding validation order, and update the existing changelog after actual smoke proof.
- [x] Exercise actual before/after checker success and rejection boundaries, obtain genuine exact-target independent clearance, run every unchanged focused and mandatory command and accept only the matching product commit.
- [x] Complete and archive normally, publish the accepted commit to the exact local source and retire the task checkout/branch; update only demonstrated Issue16 subconditions, map observed burden into Issue17 and select the next authorized remaining slice.

## Validation Notes

- Owner requests Orca-supervised autonomous reduction of remaining features/unknowns, evidence-backed Issue checkboxes and closure, continuing with a newly selected target after each completed bounded wave. No unrelated remote code publication or runtime adoption is inferred.
- Read-only orchestration independently confirms the exact two selected blocks and recommends retaining their failure order. Parent directly read the source, current Issue16/17/23 and accepted506/508/509/510 records; no earlier implementation is restarted.
- LSP advertises Ruff without references support, and the actual references request returns -32601. The known-symbol search finds the existing definition and one main call; no exported symbol is renamed or removed.
- Published authoring commit `c793cdd20a5a7679120e5fe23f85367f333c444d` before product edits; its unchanged mandatory lint and smoke passed. Product commit `a1a9a217ffc48f869e3788948f49822f24fa1ab8` changes only the root checker and existing changelog. Both extracted functions have one original-position call; no module, import, generated artifact, registration or compatibility path was added.
- Actual disposable Git clones preserved the accepted checker inputs and modes. All nine before/after cases matched exit status, stdout and stderr: aligned success; library bytes/mode/marker; root/generated entrypoints; and competing scope/repair defects. Missing-Git and wrong-umask fixture setup failures remain preserved, not reclassified as product or authoritative-validation failures.
- Representative authoring mismatches trace to `require_plan_authoring_library_alignment` at 1809-1815 with its call at1858, and `require_plan_authoring_entrypoint_alignment` at1818-1838 with its call at1871, the unchanged Checked Authoring Input specification and the declared checker command. Evidence: `checker-512-representative-read-set.json` under the external evidence root below; this is a bounded read-set observation, not a global productivity claim.
- Native route observation and two genuine exact-target independent reviews used the existing canonical reviewer registry. The first Low concerned ordinary Japanese parallel separators in the new changelog; one recorded same-plan correction replaced them, and the final review found none. Named-profile execution and provider-resolved model remain `not_observed`. No historical review, correction, source478 finding or actual refusal was reset.
- The final scoped target is `sha256:4a45d87fc44a5abaf8d1d0bb9971378200369c73b917d704a99aadc02406a8e3`. The focused checker and both unchanged authoritative commands passed in this task's locked environment; captures were admitted to schema8 state before accepting the exact product commit. Focused receipt: `sha256:fafcc7ced3ea82bc537a8c5543f745d821bf86952e9ce40a4dfb6b51862cc28e`; authoritative receipt: `sha256:ac42bbbe69dfd5b62fc34e858ed5770f9cec04e64721f0310b9abaca42730e1e`.
- External evidence root: `/home/rectaris/.local/state/project-agent-workflow/executions/issue-orca-development-20261030`; accepted state: `checker-512-execution.json`, run `issue16-checker-512-20261030`. The managed product publication to exact `refs/heads/dev` removed its implementation checkout and branch. This same plan identity was prepared again from that accepted source solely for lifecycle metadata; the accepted execution was retained, not reopened, and its completion gate passed.
- Preserve parent command mistakes separately from product defects: the wrong collect arguments and validation evidence flag; an original-account-home pre-claim refusal; an unsupported conditional GitHub PATCH; and parent Eval bytecode-cache creation. The passed focused command was admitted through `--validation-report` without re-execution. Old contaminated input trees were neither chmodded nor deleted; parent bytecode writes are disabled, and unchanged adopted Git7501 was freshly materialized and verified as manifest `sha256:bddbd0144c04426fc04926078264d7c19bb6f8bbae0ec42eb53b4d922a4a1107`. Adoption, account and provider were not changed.
- Issue16 now checks only the first extraction and its bounded read-set/behavior subconditions. Issue17 records the four-source Plan282/320/328 scope comparison and this task's observed review/correction/validation intervals plus parent mistakes; human time, provider-only latency, billing, comparable total burden and causal effect remain unknown. Exact ordinary authorized writes were followed by matching reads; unsupported atomic compare-and-swap is not claimed. Both Issues remain open because their broad conditions are unmet. Only Issue17's GitHub REST documentation link was added; no product URL or routing changed.
- The requested read-only Orca orchestrator used run `run_03f1633ce803`, task `task_25dd2256ba91`, dispatch `ctx_a9c747650dc3`, and no write scope or descendants. Main accepted its scheduling advice only after direct source and runtime checks, retained final ownership, and released its finished agent terminal. Native reviewers were read-only; all edits, validation admission, acceptance and publication stayed parent-owned.
- Selected the next distinct bounded requirement outside numbered planning: extract only the existing later execution-state alignment block in the same checker. Six actual feasibility refusals distinguish earlier normalized text comparison from later byte/mode/marker checks, including CRLF/LF and authoring precedence; therefore neither gate is duplicate dead weight to delete. Keep the earlier admission checks and their order intact. The full decision audit is external as `execution-state-checker-separation-decision-audit.txt`; no next product edit or numbered implementation is admitted before this lifecycle publication.
