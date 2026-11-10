# Reuse the existing producer resource metric contract in the shared summary

status: in_progress
primary_invariant: The shared summary uses the already imported producer resource metric tuple without duplicate ownership; current ordered fields, schema validation, observations, errors, input boundaries, source selection, authority and external effects remain unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Published bac8690e Main46-55 and producer21-30 declare the same ordered8 fields. Actual Root CLI on real556 native manifest passed0, observed equal tuples/canonical producer and kept manifest bytes. No runtime schema change is needed; use existing import. Evidence sha256:3572e4c368b8daa73fb750e9ae4434da760a49b07365554ca3e982ce0bce5fc7.","kind":"existing_mechanism"}
  - {"evidence":"Root/shared real original4state+4journal calls each0 keep output508f294331732f2a9e7f69889eab4778d2679cf0333af5381792f885f42c7424 and all8 full identities. Main metric_unit8/three summaries1 calls observed; adjacent pure aggregation functions stay Main. Proof8a82d155277cbb1c72d685edb8db6c704e9625987a42d021fde31c858840df16.","kind":"bounded_prototype"}
  - {"evidence":"Only known Main loads647/650/1096 need agent_log_manifest.RESOURCE_METRICS; remove the duplicate without alias. Existing Root wrapper and source/generated/update inventories already deliver both files. Reuse full hooks, actual Copier fresh/updates and template checker; no module/import or test registration is needed.","kind":"mechanical_transformation"}
completion_conditions:
  - The shared summary removes its duplicate ordered resource metric tuple and directly consumes the already imported producer tuple at all three known loads; exact current field shape/order, units/provenance and observed zero/missingness remain unchanged without aliases or new imports.
  - Root/shared CLI JSON/text, input/error/privacy/bounds and runtime source-selection behavior remain unchanged, meaningful existing Hook behavior passes, and real fresh/supported Copier update consumers preserve existing project state and validation authority.
  - Existing template checks keep the summary and paired logging policy registered for the versioned update source and preserve declared source/generated delivery. Parent and independent review check the new paired prose separately; no new module, import or inventory entry is added.
completion_witness_map:
  - {"condition_sha256":"sha256:81a49cee1ac13e11cba1dc583b250c43f5583456f207a331eeea37fb0d074f15","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:412326899bb9f0b641b4c3121feac02e1c52f4289b938af1f6fafdebaa56cac3","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:7ae877a0a394a2db0be6550b31a71f2bc79509d0425c1f38c9749c88ff99121e","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/555-separate-parsed-execution-report-assembly.md
  - docs/plan/checked/2026/11/01-15/556-reject-failed-smoke-context-producers.md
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
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Use the existing producer's ordered resource metric tuple in the shared summary and remove its duplicate without aliases. Preserve current schema/refusal/units/provenance/missingness, JSON/text, privacy/bounds and source selection; prove real Root/shared and fresh/update behavior, independent review and all original validation, then accept/publish/retire locally.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:3ad900ff24f4959182ba545be6014f4d865c374445899ab7b7394d461afc92fb","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 観測CLIのresource項目定義を既存producerへ一本化し、集計処理は現状維持する。

## Decisions

- Tier1 ordinary risk/ambiguity, one indivisible acceptance item and four exact product paths. Reuse the existing canonical producer field tuple only; unchanged validation authority, security, requirement/safety and external-effect boundaries. No restructuring, parallel group, budget reset or retrospective stopped-run repair.
- Delete only the duplicate Main RESOURCE_METRICS declaration and qualify all three known local loads through already imported agent_log_manifest. No alias/re-export, new import/module/callback/loader/registry or runtime assertion. Keep the four adjacent aggregation functions, algorithms, original validators/constants/errors, schemas and I/O in Main.
- Other hook/controller/validator metric definitions are outside this ownership relation and remain untouched. Current producer/consumer ordered8 values were observed equal in a real CLI. No metric addition, schema version, source discovery, decode, privacy/bound, unit/provenance or zero/missing/currency/duration semantics change.
- Keep Root argv forwarding, source/generated/update inventories and permanent tests unchanged. Existing meaningful Hook cases plus actual Root/shared normal/refusal JSON/text comparisons and cache/other-cwd source observations prove the bounded contract. No permanent wiring, copy, source-text or incidental-default tests.
- After actual changed-path smoke, update paired logging ownership guidance and changelog. Record the existing producer as metric-field owner and retain Main grouping/validation; do not invent forbidden imports, complete dependency guarantees or general maintenance/time/cost savings. Template checks prove only named enforced predicates, not whole paired prose equality.
- Use fresh serial parent-direct admission under unchanged adopted necessity-1 and canonical reviewer registry, inheriting accepted556 observations and unknowns. Preserve original425/542/521/478 and frozen548 holds, candidates, findings and consumption. Do not retry, rephrase, split, reroute or substitute any refused operation.
- Main owns authoring, edits, evidence, normal receipt admission, validation acceptance, product/lifecycle commits, archive, managed local publication and Issue decisions. Fresh native route/review uses only original configured subscription context; no writable helper, account/provider/config/credential/payment/permission change or control adoption.
- Use separate exact managed task identities for authoring and implementation with owner-id omp-issue-development-20261107. Reserve the plan under shared lock; track only unchanged rendered active plan/index inputs before authoring full validation. Start product only from published active bytes after authoring checkout/branch retirement.
- After exact reviewed/validated product acceptance, complete/archive normally, commit lifecycle records and publish to bound local dev with own checkout/branch retirement. Verify published runtime/current-work and fresh-gated bounded Issue reflection. No push, PR, release/deployment, full-Issue closure without evidence or new GUI tabs.

## Tasks

- [ ] Replace only the three known summary metric tuple loads with the already imported producer reference and remove the duplicate declaration; keep current field ordering, validators/errors, four aggregation functions, I/O, source/decoder choices and every outside-scope definition unchanged.
- [ ] Exercise actual Root/shared before/after JSON/text/status, original source preservation and producer/module choice under cold/cache/other-cwd conditions; include meaningful metric normal/refusal boundaries. After real smoke update only the paired logging responsibilities and scoped changelog.
- [ ] Run parent preflight, fresh exact-target native independent clearing review and every unchanged declared focused/authoritative command with actual captures. Read the full Copier migration guardian before relevant actual update steps and preserve any failure under normal diagnosis gates.
- [ ] Commit only the exact reviewed and validated product and record normal parent acceptance with genuine evidence for subsequent parent-owned completion, archive, managed local publication, own task retirement and supported Issue reflection.

## Validation Notes
