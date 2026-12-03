# Integrate optional paired elapsed descriptions with governing catalog identities

status: checked
primary_invariant: Opt-in elapsed descriptions derive only from frozen case/repetition observation pairs, preserve zeros, missing and unsuccessful outcomes and source references, and leave ordinary report bytes, coverage, evidence and adoption rules and bounded read-only behavior unchanged.
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/484-describe-paired-terminal-elapsed-records.md
replan_contract: docs/plan/replanned/contracts/484-paired-elapsed-catalog-integration.json
successor_plans:
  - docs/plan/active/488-integrate-paired-elapsed-governing-catalogs.md
inherited_acceptance_digests:
  - sha256:5ba122434a47feee140eece5ab44b7d332bc3c91ac5adda4785fc97e4e50eac2
integration_source_ids:
  - 484
task_types:
  - template_workflow
  - planning_docs
  - harness_evaluation
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual existing root CLI on complete and missing/censored synthetic records exits0;3 paired durations yield only aggregate ratio1.084615, not paired deltas or median. Before JSON and new text captures bind shared comparator ca7ee99428a90a0a3c67d35c9b73d6ad1966014add313ce4d8e656d625413a0d; no models, providers or test suite ran.","kind":"existing_mechanism"}
  - {"evidence":"The existing shared comparator validates case/repetition records, constructs pair maps and serves schema1/2 and text/JSON. Parsed elapsed values are finite and bounded. Pure calculation functions in that already frozen file reuse source and numeric checks without a second engine or helper.","kind":"existing_mechanism"}
  - {"evidence":"Profile adoption recomputes default report bytes/digest; the evaluator freezes one comparison_command file. Explicit opt-in preserves default callers and history without broadening freeze/loader scope or rebinding old experiments.","kind":"existing_mechanism"}
  - {"evidence":"Copier inventory exclusively overlays candidate paths. Existing distribution registers comparator/spec/test, while the update overlay lacks comparator and both specs. Add those3 existing paths and run the delivered comparator in existing fresh/update lanes with the current test builders.","kind":"existing_mechanism"}
  - {"evidence":"Actual corrected484 comparison CLI suite passed87 tests; unchanged profile suite exited1 on the old evaluation-policy digest. Independent source diagnosis and original failure bytes confirm both catalogs pin pre-change spec bytes outside original7 paths. No failing command was rerun.","kind":"reproduced_defect"}
  - {"evidence":"Canonical schema4 promotion supports one reserved parent_direct integration successor, complete byte-preserved dirty paths and retain-worktree publication. Existing catalogs and exclusive Copier inventory provide exact9-path integration without changing controllers, authority rules or required validation.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit --paired-elapsed reports expected same-case/repetition pairs and source-linked terminal elapsed deltas for schema1/2. Observed0 stays a value; missing records and unobserved metrics remain distinct, with failed/timed_out/model_unavailable outcomes and censoring visible and no implicit reads or execution.
  - Only observed candidate-minus-baseline deltas supply equal-per-cell count/mean/median/min/max, including empty, one and even samples. Missing values are not imputed, all original denominators/blockers/recommendations remain, existing finite/input/output limits hold, and no causal or uncertainty inference is emitted.
  - Without opt-in, existing text/JSON report bytes and ordinary profile/evaluation caller semantics remain unchanged. Keep historical reports and experiment command bindings intact, reject stale or mismatched evidence as before, and never promote optional descriptive output into adoption authority.
  - Root, generated-layout and actually fresh/all supported updated installed CLIs exercise the same optional arithmetic and unknown/outcome boundaries through delivered code. Both specs and exact overlay registrations agree; existing mandatory validation and Copier-owned/project-owned preservation remain unchanged.
  - Root and generated governing catalogs bind the delivered evaluation specification bytes, and default empty selections validate without changing profile selections, historical comparison reports or frozen experiment command bindings.
completion_witness_map:
  - {"condition_sha256":"sha256:7860ed6901ae66e5078faeeb18fc628bdda2c9127156ab79154843ff1dfa5d0f","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:be3e9875f01807f361dd4e0edb1ba3fcd8d0221f127f606ce005867572c31970","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:f318ef0ca03a748b14afff998e0eeab5677af764a9428a54419b4c7dceeeb361","witness":"python3 tests/test-harness-profiles.py"}
  - {"condition_sha256":"sha256:490e8916c94856a9c66623cebb332d12d74452dfab2d269c1ae815414f952c0e","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:e705eb6821119aafd81254a4216a130278a972ab558392b5b89ed066e070fc2a","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md
  - CHANGELOG.md
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/project_workflow/plan_authoring.py
  - scripts/compare-harness-runs.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/agent-eval.py
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - tests/test-agent-eval.py
  - tests/test-harness-profiles.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
  - references/orchestration.md
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/487-observe-static-relative-import-relations.md
  - docs/plan/replanned/2026/10/16-31/484-describe-paired-terminal-elapsed-records.md
required_specs:
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-harness-comparison.py
  - python3 tests/test-harness-profiles.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and actual fresh/updated installed comparisons optionally expose source-linked case/repetition terminal elapsed differences and finite descriptive summaries, preserving zeros, missing/unsuccessful outcomes, ordinary output, every evidence/adoption rule and bounded read-only behavior; no statistical, causal or whole-Issue completion is claimed.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:5ba122434a47feee140eece5ab44b7d332bc3c91ac5adda4785fc97e4e50eac2","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish only the schema4 plan-lifecycle transition through the exact484 task with retain-worktree and the canonical transition journal before successor product execution. Preserve all7 promoted candidate paths byte-for-byte.
  - Admit one fresh canonical parent_direct successor execution inheriting stopped484, accepted487, the same reviewer registry and all cumulative known/unknown findings, failures and consumption. Never reopen the stopped source or claim its Medium findings cleared.
  - Main owns review admission, actual CLI proof, all unchanged focused/full validation, product acceptance, commit, archive and normal local publication. No push, PR, release, provider/account/runtime/configuration change, controller adoption or unsupported whole-Issue claim is authorized.
checked_summary_ja: 経過時間差分の任意出力と評価仕様の登録簿を整合させる

## Decisions

- Preserve every original484 requirement and all four original completion conditions. Complete one integrated product change rather than isolate catalogs that would pin an unpublished policy revision.
- The new integration is Tier2 because it transfers governed candidate/lifecycle ownership and integrates governing policy identity after actual scope drift. Keep the old7-path Tier1 source and its original classification/history unchanged; no successor exists merely to replenish an allowance.
- Promote exactly all7 existing dirty product paths through the standard schema4 mechanism into this one parent_direct write_scope. Keep the9 product paths exact; do not use preservation_scope as write authority or alter promoted bytes during reconstruction.
- Retain --paired-elapsed as opt-in only, frozen case/repetition matching, directly observed terminal durations including unsuccessful outcomes, zero/missing distinctions, pre-rounded descriptive arithmetic, unchanged ordinary bytes and all original finite/input/output limits. The existing frozen comparator remains the only calculation file.
- Synchronize each root/template governing catalog content_digest with its own delivered evaluation policy bytes. Keep optional profile selections, existing identifiers, historical reports and frozen experiment command bindings unchanged. Deliver the template catalog through the existing exclusive Copier overlay and retain every existing consumer lane.
- Obtain fresh exact-target independent product review after the integration. Earlier diagnostic reviews confirm a defect, not acceptance. Run the unchanged3 focused and2 authoritative commands in this task environment; preserve each actual failure before any diagnosis or correction.
- Main accepts only exercised evidence and the reviewed in-scope product before commit/archive/normal local publication. No external publication, generic controller, checker relaxation or profile/runtime/provider/account configuration change is part of this plan.

## Tasks

- [x] Verify the promoted candidate and every retained execution/failure/review binding through the published transition and canonical fresh successor admission before any product edit.
- [x] Synchronize both explicit governing policy catalog digests and the exact installed-template overlay registration while preserving all original feature and ordinary-output semantics.
- [x] Exercise actual default and opt-in CLI behavior, ordinary profile validation and delivered fresh/all updated consumers, retaining numeric, missing/censored outcomes and input immutability.
- [x] Obtain genuine exact-target independent clearing review and all unchanged focused/full witnesses in the bound environment; diagnose actual failures without retries or unclassified fixes.
- [x] Only after Main approval commit and accept the exact product, complete/archive with final lifecycle checks, normally publish/retire this task and update only evidence-supported Issue subfeature checkboxes.

## Validation Notes

- Owner reply to the concrete question about adding both catalogs and reconstructing484 was: 自律的に判断して開発を進めて良い。 The exact quotation and context are retained in the schema4 contract and parent decision audit; it grants no external-effect or configuration permission.
- Source484 has confirmed profile-digest failure, two genuine independent Medium reviews and a source_scope_unchanged=false classification. Its stopped execution, original7-file candidate and all cumulative/unknown history remain immutable retained evidence; no source acceptance is inferred.
- Original product target sha256:9364172096621ad96c5c209169249029a1957cce3bb693a6d056f24bcae179b6 passed87 comparison tests. Profile tests ran18 with1 failure; source Copier and authoritative suites were not run. These historical results do not satisfy this successor.
- Eight original actual offline CLI calls proved paired arithmetic/censoring, four default-byte matches and input/source/plan/index custody. This is supplied synthetic-record behavior, not model performance, productivity, statistical inference or whole-Issue completion.
- The complete source requirements and acceptance are inherited exactly. Broader Issue15 uncertainty/holdout/other metrics/baseline100/live comparison, writable promotion and held478 remain separate and unmet.
- All authoring, promotion and lifecycle bytes remain provisional until canonical transition publication. Product implementation remains blocked until its separately published source and actual successor route/execution gates pass.

- Prerequisites fulfilled through local transition commit9befa929e9b38743b119cd3adfdbc0bf6b76d92f, verified schema4 promotion and fresh successor admission. The genuine stock route completed with one plan read0 and inherited0; canonical route admission and execution checks passed before the new catalog edits.
- Both catalog evaluation-policy content digests now match their own delivered specifications. The exclusive update-source overlay registers the shared comparator, both specifications and both catalogs. Existing IDs, revision labels, security entries, optional selections and historical records remain unchanged.
- Current same-input CLI smoke executed8 comparator calls, preserving4 ordinary JSON/text before-byte matches, expected paired arithmetic and missing/censored outcomes, and input/source/plan/index custody. Actual empty-profile check and render also exited0 with empty supplemental instructions and runtime activation not_observed. These are synthetic-record correctness witnesses, not productivity or performance evidence.
- Genuine exact-target native review returned REVIEW-VERDICT: none after47 source-only commands, all exit0, with0 inherited turns and no tests, scripts, network or helpers. Main inspected the original output and manifest, then admitted the actual receipt through the returned canonical command; review event sha256:902e918ab5e5fceaf2206571dde84559a39c61cd2f14ca220003fbd02bb43d61.
- All3 focused commands passed unchanged: comparison87 tests, profiles18 tests and real fresh/all supported updated installed Copier consumers. Main verified captured output bytes and admitted focused capture sha256:3489d1c21567d7253cb9967c8a7009969631e7076431db4139553e98393fba82.
- Both authoritative commands passed unchanged in this task's own uv environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Main verified output bytes and admitted capture sha256:e60266ce4017e6d69d1ae58ed1418f23bd6894b1b56161581f817b0092958716. No declared check was skipped or weakened.
- Main approved and committed exactly the9 reviewed product paths as20f50bf0c519209c2e1295a71f891340e75f4eb7. Canonical implementation acceptance and completion check passed for target sha256:ea6b839871da62db9175354236e188c7fd4378674e5b88bfeeeeb9e5f4d3e72a; acceptance event sha256:a29e568e4e58b22e5044b547104bd47dbaf10824590d296c2393aeb71385dc51.
- The source484 stopped state and journal were both re-read and byte-identical to their pre-transition custody snapshots. Its original failures, two Medium reviews, scope-drift classification, cumulative observations and unknown consumption remain historical evidence; no source run was reopened or rewritten.
- The EMPTY product-write-scope Orca supervisor submitted its own succeeded role receipt. Main accepted only the inspected bounded transport/review result, released the role normally and closed its sole parent-created ended terminal without force or takeover; the complete exact-checkout terminal listing then contained0 entries.
- All task-local .agent-logs and .agent-artifacts were retained in a private external archive before normal checkout removal. Actual archive creation and comparison of every member to its source both exited0; archive sha256:8e4aefbbfa1e194394b7572dc840c385144be5021bbf1e75ac66c02baae67421. The local template-feedback draft remains unpersisted, with template revision and attribution unknown.
- No Issue15 checkbox is added by this bounded delivery: elapsed descriptions alone do not complete the compound distribution/uncertainty/holdout item or attest the whole Issue's acceptance. No external provider read/write, push, PR, release, configuration/account/runtime change or product-link/public-URL change was performed for this closure.
- Final lifecycle bytes are provisional until normal task publication and retirement. Only the canonical manager's actual publication receipt proves source-branch advancement and removal of the exact task checkout and temporary branch; this note is not that receipt. Standard completion/finalization owns the plan-index link changes.
