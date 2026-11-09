# Place validation-witness source checks in the existing root helper

status: in_progress
primary_invariant: Move only existing validation-witness marker checks to the established root-only helper with the same read/fail callbacks and call position, preserving predicates, ordered diagnostics, runtime source identity, root/generated contracts, validation authority and every required check.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Current checker1914-1934 is exactly its final3 AST statements and has only read/fail external names. Existing copier_plan_alignment.py99lines already owns related root-only checks and the same callback convention; no return state escapes. Feasibility45c644a052ce9a13fa8d5f81aef1c9ead4fa7ada4cac8184b02afd419c5191dd.","kind":"existing_mechanism"}
  - {"evidence":"Actual existing whole checker at published24e5e42e returned0 in56.979s/outputcda00fe8e60651d79f439b56526fcb8b5c783f002912346267f1d1212389d5b3; all4 prospective source identities unchanged. This readonly baseline proves availability, not moved-code equivalence or product acceptance.","kind":"bounded_prototype"}
  - {"evidence":"Existing template-development reference defines root-only ownership, explicit ROOT/read/fail inputs, stdlib AST import boundary, SOURCE_REQUIRED-derived compilation and no generated counterpart. Adopted controller control-path list excludes the four selected paths; no control adoption is proposed.","kind":"existing_mechanism"}
completion_conditions:
  - Move only the existing generated-planlib and root/template validation-command witness-marker block into require_plan_validation_witness_alignment(read, fail) in the existing root-only helper. Keep one call at its former position and every predicate, marker order, reader/failure identity, diagnostic and surrounding check unchanged; add no module, import, inventory, generated copy or authority.
  - Compare before/after actual complete checker status/stdout/stderr for normal, missing-marker and competing-refusal cases; separately observe exact code/module origin and original callbacks with cold, existing cache and another cwd. After smoke update only existing ownership reference and changelog; obtain genuine fresh exact-target clearance and pass every unchanged focused and mandatory command.
  - Accept only the actually reviewed four-path committed product, retain old stops/unknowns and normal history, then normal completion/archive and exact managed local dev publication with own task checkout/branch absent. Prepare publication-gated limited Issue16/17 reflection before archive, but infer no whole-Issue or maintenance-effect completion.
completion_witness_map:
  - {"condition_sha256":"sha256:5350e78452ffb1220d1c4070556dfe67af0cde119a714c77ed8cb4cf2c7895b1","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:8dfb1ca1fed65570ceca8d66ef789e67720d72d5024bf03fa72756e38e65dafd","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:15ed88957992ab50fe822d8b5d901d001aa7e97afd865d7de6ae41ae66450e79","witness":"python3 tests/test-validation-tools.py"}
write_scope:
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_plan_alignment.py
  - references/template-development.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - references/orchestration.md
  - references/template-development.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-validation-tools.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Move only the existing witness block into the root-only helper, preserving predicates, callback/read/refusal order, diagnostics, actual CLI and runtime source. Update ownership docs; pass fresh exact-target review and all unchanged checks; complete normal acceptance/local publication/own checkout and branch retirement, preserving history/authority without whole-Issue or effect claims.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ce803889552b1533907728595a4654e27aa57b7bf734c09c6c679c756dc0cda5","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: 検証witnessの静的照合を既存Root用moduleへ集約し、判定と順序を保持する。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance and four exact existing root-only paths; a bounded responsibility refactor with unchanged validation and security authority, not a bug fix, new parser, new module or effect study.
- Move exactly the closed3-statement checker1914-1934 block into require_plan_validation_witness_alignment in existing copier_plan_alignment.py, using existing Callable/read/fail convention. Call it once at the old position after unchanged worker policy checks; preserve all markers, read/failure order and surrounding root/generated checks.
- Keep root-only ownership and existing inventory/stdlib import boundary. No generated counterpart exists for this checker/helper/reference; do not invent one, add a loader/shared I/O/compatibility alias, broaden scope or alter any enforced predicate.
- Use parent-owned exact-source before/after ordinary CLI and meaningful missing-marker/precedence scenarios; observe code/origin/callbacks separately with cold/warm/different-cwd runs. Keep unproven dynamic dependencies/isolation and maintenance burden unknown; add no permanent wiring or source-wording test.
- Only after actual smoke update existing ownership table and changelog, reserve one fresh genuine exact-target native review and run both original focused plus full mandatory commands in the sole task locked environment. Use actual prospective captures; any formal failure stops through diagnosis_required before classification.
- Publish checked authoring and retire its direct task before preparing the sole plan-bound product checkout. Use normal fresh necessity admission with automatic accepted551 predecessor, same original registry226 and retained known180formal198requests101corrections15diagnoses8reconstructions plus unknown; genuine native route/execution0 precede product writes.
- Accept the actually reviewed committed product through normal gates, then normal archive/local dev publication and exact task retirement; prepare publication-gated limited Issue16/17 reflection before archive and perform actual effects/readback and all-Issue next-goal reassessment afterward. No push/PR/release, controller adoption or provider/account/configuration/permission/payment change.

## Tasks

- [ ] Check and publish this exact authoring/input/index in its sole direct task, retire that task, then prepare the exact plan checkout and fresh normal original-registry execution with genuine native route/execution gate before product writes.
- [ ] Move only the witness-marker block into the existing root-only alignment module and replace it with one explicit read/fail call at the exact old position, preserving every existing check and avoiding all new copies or imports.
- [ ] Exercise before/after whole-checker normal and meaningful marker/precedence counterexamples plus separate runtime code/origin/callback observations in cold/warm/different-cwd contexts; retain unchanged data and consumer outcomes without permanent wiring tests.
- [ ] After smoke update the existing root-only ownership mapping and changelog, obtain final exact-target independent clearance, run every original focused/mandatory command, commit only the reviewed product and record normal acceptance with truthful evidence.
- [ ] Prepare publication-gated limited Issue16/17 reflection and remaining obligations before normal completion/archive; publish accepted local source and retire its exact task before actual external reflection/readbacks and autonomous next-goal follow-through.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- Accepted551 product6d391f6061742fe09bf7c3cb77a69432d978f3df and checked metadata24e5e42e21ba1163b28bad2ec6fe08e3956c6840 are managed-published/retired; proof670253f697c17e5c565d5ac0ce7dff58b168e44d149b8e6b8c5ffc6ed5a81bab. Normal retired current-work0 retains180 formal/198 requests plus unknowns and next authorized requirement selection.
- Actual limited Issue31/17 effects/readbacks55a66a879262491204f3878e0d53ae91be6203a5b870e919a5c2d61f57d13dc9 and fresh17 reassessmentfcea3cafff47f7dda3c99862fe412b35d5b82643ce6ed481eedc53aaf6d9538c preserve every original unchecked condition and other15 exact primaries; no whole Issue is closable.
- Numberless existing CLI4 answered the four-run question with29 retained matches and eight unchanged originals; observation55027e32075bd052e31bb2d91a3fd8ec660a26f9d2a9416a702dcf083fb57914 showed no new implementation gap for that question, so no new flag or ledger is proposed.
- Exact full Issue16 primary distinguishes historical hardlink/stopped-probe/bytecode counterexamples from accepted508/509 fixes; none is re-run or relabeled a current defect. Actual remaining witness block is checker1914-1934, three closed AST statements with only read/fail; feasibility45c644a052ce9a13fa8d5f81aef1c9ead4fa7ada4cac8184b02afd419c5191dd.
- Existing checker baseline0/outputcda00fe8e60651d79f439b56526fcb8b5c783f002912346267f1d1212389d5b3 ran56.979s with all4 prospective file identities unchanged; root-only callbacks, inventory and source ownership are documented in the existing development reference. No product relocation/equivalence, runtime selection or new clearance is claimed yet.
- Parent Japanese decision audit local://issue16-validation-witness-alignment-decision-audit-20261109.md snapshot646B stays outside active plans; its one advisory lint had zero findings. Existing controller2b212a2f/policy commit287f5d0e/digest3d03062c, original registryd0879cfe226 and old425/542/521/478/original548 stops remain unchanged.
- Normal exact direct authoring prepare0 created the task at source24e5e42e with own CPython3.13.2 locked environment already synced22 packages; do not repeat setup. No product edit, new execution-state admission or model request is authorized before this authoring is actually checked, committed, managed-published and retired.
- First ordinary input check refused the overlong second condition identifier before any plan allocation/write or product/model operation. Input2 only shortens that condition id and its requirement reference; the original refused input/capture remain immutable evidence, not a formal validation event.
- Second ordinary input check refused only the AC text400-byte bound before any reservation/plan write. Input3 states the same single indivisible acceptance compactly; exact unchanged3 conditions retain concrete behavioral, source, review, validation and managed-publication obligations. Actual schema constants and normal writer were read directly; no policy or validator was edited.
