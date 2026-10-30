# Place existing plan-source alignment checks in one explicit root-only module

status: in_progress
primary_invariant: The three accepted plan-authoring and later execution-state checks have one root-only implementation module, explicit existing I/O dependencies and original-position calls; all predicates, diagnostics and priority, earlier admission checks, generated sources, validation and authority remain unchanged, with actual selected-code evidence.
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
  - {"evidence":"Accepted512/513 expose exactly three helpers at checker1809-1862 and three calls1882/1895/1896. Existing ROOT/read/fail are explicit at38-47; grep of scripts/tests finds no other callers. The entrypoint already imports project_workflow modules normally.","kind":"existing_mechanism"}
  - {"evidence":"Prior accepted actual nine authoring outcomes and seven state outcomes cover fifteen distinct aligned/refusal/priority cases, including normalized-text versus CRLF byte equality. The current root-only inventory derives SOURCE_PYTHON_COMPILE from SOURCE_REQUIRED; neither checker nor inventory has a generated counterpart.","kind":"existing_mechanism"}
  - {"evidence":"Move only the complete three function bodies into one root-only module; pass existing ROOT or read plus fail explicitly and qualify their original calls. Standard pathlib/typing imports suffice. Register the exact new source, document its bounded maintenance map and preserve all other code and generated inputs.","kind":"mechanical_transformation"}
completion_conditions:
  - The three existing plan-source checks reside in one root-only module, use only explicit existing I/O and preserve their original calls and predicates. Real before/after behavior and selected-code observations agree; source registration and the bounded maintenance map match the accepted implementation.
completion_witness_map:
  - {"condition_sha256":"sha256:f5d733d4318277faca462f43a303dd227a01c48be68ea37d26a1850e7bf646de","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_plan_alignment.py
  - scripts/project_workflow/copier_inventory.py
  - references/template-development.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - docs/plan/checked/2026/10/16-31/512-separate-plan-authoring-alignment-checks.md
  - docs/plan/checked/2026/10/16-31/513-separate-execution-state-alignment-checks.md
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
  - Three plan-source checks move to one root-only module with explicit root/read/fail and original calls. A maintenance case maps helper, callbacks, specs and checker without unrelated worker code; fifteen real CLI outcomes and runtime code/origin observations preserve failure order, cache/cwd behavior, generated inputs, authority and mandatory validation.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:5004ea6f9ffa3a99fd5ce2f2e403e124eecef8ab25ba219c792e91c400a45dd7","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
checked_summary_ja: 計画ソースの照合処理をRoot用moduleへ再配置する

## Decisions

- Tier1 serial parent-direct work has one indivisible acceptance item and exactly five product paths. The previous513 task is accepted, checked, locally published and retired. Preserve adopted necessity-1 Git7501/B2 controls, canonical reviewer registry, prior cumulative and unknown history and the non-runnable source478 hold.
- Move exactly require_plan_authoring_library_alignment, require_plan_authoring_entrypoint_alignment and require_plan_execution_state_alignment into scripts/project_workflow/copier_plan_alignment.py. Remove their old definitions and qualify their three existing-position calls with the module name; keep no aliases, duplicate bodies or compatibility paths.
- Use the existing normal project_workflow package-import convention. Library and state functions receive ROOT and fail; the entrypoint-marker function receives read and fail. The helper imports only pathlib and typing, never imports the entrypoint and reads target scripts as the same bytes/text. Add no context class, registry, source loader, dynamic discovery or framework.
- Keep require_plan_admission_alignment and its earlier normalized-text comparison, worker routing, scope/repair and all other validation unchanged. Do not merge distinct text and byte gates. Preserve every existing comparison, marker sequence, encoding/newline behavior, diagnostic and refusal order.
- This module and its checker are root-only; add its exact path to root SOURCE_REQUIRED so the existing derived Python compile inventory includes it. Add no generated module or generated-source/configuration change. Optional correspondence remains advisory and unknown where the executable inventory cannot be statically resolved.
- Use real disposable Git copies for all fifteen distinct existing outcomes before/after. Also observe selected function code against freshly compiled exact-source code and module/file origin, including cold and existing cache and foreign cwd. Keep plain CLI outputs separate from instrumented source observations, and report their limits rather than claim malicious-runtime, complete dependency-closure or atomic-snapshot guarantees.
- After smoke proof, update existing references/template-development.md with the three helpers, three calls, existing ROOT/read/fail, unchanged authoring/diagnosis/registry/checkpoint specifications and focused/full commands. Show the bounded maintenance read set and why earlier admission and unrelated worker logic stay put. Update the existing changelog; invent no generic prohibition engine or productivity metric.
- Main owns all writes, real captures, exact-target native review admission, mandatory validation, commits and acceptance. Use the task-owned locked environment with its explicit VIRTUAL_ENV for declared commands; preserve actual warnings and failed parent operations. Provider-resolved model and actual named-profile execution remain unknown unless observed.
- Use only approved Git7501/B2 control with parent bytecode writes disabled; preserve retained contaminated materializations without normalizing them. No writable delegation applies to this parent-owned validation authority. The Orca orchestrator advice is retained, its terminal is released and current reclaimable workers are absent.
- Publish the authored plan before product edits. After exact product acceptance, complete/archive normally; only then perform one managed implementation-task publication/retirement and evidence-backed Issue16/17 updates. These later effects are not plan completion checkboxes. Do not infer remote push, PR/merge/release, deployment, payment, account/provider switch or control self-adoption.

## Tasks

- [ ] Publish this checked bounded plan before product edits, then prepare its exact plan-bound task while preserving accepted513 and all retained history.
- [ ] Move the three complete checks into one explicit root-only module, migrate all three calls and register the new source without changing predicates or earlier gates; exercise the real changed path before updating the existing reference and changelog.
- [ ] Compare fifteen actual outcomes and selected-code/cache/cwd observations, trace the bounded maintenance case, obtain genuine exact-target independent clearance, run all unchanged focused and mandatory commands and accept only the matching product commit.
- [ ] Record exact acceptance and validation evidence, then complete/archive through the installed lifecycle commands. Leave later managed source publication/retirement and Issue edits outside these completion checkboxes.

## Validation Notes

- Owner requests autonomous reduction of remaining Issue features and unknowns using Orca supervision, truthful feature/completion checkboxes and closure only on full proof. This is a new bounded implementation after accepted513, not a numbered investigation or a stopped-run retry.
- Decision audit is retained outside active plans at plan-source-module-placement-decision-audit.txt under the parent external evidence root. The exact three functions, normal existing imports, inventory derivation and absence of other callers were read before checked authoring.
- The current source is checked513 publication c31fc839f5e97891d1b40aa7a3656d85bfcae27d. Prior successful and refusal captures remain originals; the misleading historical authoring-before-state label still denotes the observed earlier normalized-text rejection, not a changed priority claim.
- Ruff advertises no references support and the actual prior reference request returned -32601. Known-symbol fallback found exactly the three definitions and calls in the checker and no scripts/tests callers. No exported name is renamed, no unrelated source or permanent source-text/forwarding test is added.
- Issue16 global script coverage, agreed rules beyond this bounded placement and all-consumer claims remain open; Issue17 comparative human/provider/billing burden and causal improvement remain unknown. Static import observations are not runtime source selection proof.
