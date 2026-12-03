# Optionally describe paired terminal elapsed differences while preserving ordinary comparison reports

status: replanned
task_types:
  - template_workflow
  - planning_docs
  - harness_evaluation
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual existing root CLI on complete and missing/censored synthetic records exits0;3 paired durations yield only aggregate ratio1.084615, not paired deltas or median. Before JSON and new text captures bind shared comparator ca7ee99428a90a0a3c67d35c9b73d6ad1966014add313ce4d8e656d625413a0d; no models, providers or test suite ran.","kind":"existing_mechanism"}
  - {"evidence":"The existing shared comparator validates case/repetition records, constructs pair maps and serves schema1/2 and text/JSON. Parsed elapsed values are finite and bounded. Pure calculation functions in that already frozen file reuse source and numeric checks without a second engine or helper.","kind":"existing_mechanism"}
  - {"evidence":"Profile adoption recomputes default report bytes/digest; the evaluator freezes one comparison_command file. Explicit opt-in preserves default callers and history without broadening freeze/loader scope or rebinding old experiments.","kind":"existing_mechanism"}
  - {"evidence":"Copier inventory exclusively overlays candidate paths. Existing distribution registers comparator/spec/test, while the update overlay lacks comparator and both specs. Add those3 existing paths and run the delivered comparator in existing fresh/update lanes with the current test builders.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit --paired-elapsed reports expected same-case/repetition pairs and source-linked terminal elapsed deltas for schema1/2. Observed0 stays a value; missing records and unobserved metrics remain distinct, with failed/timed_out/model_unavailable outcomes and censoring visible and no implicit reads or execution.
  - Only observed candidate-minus-baseline deltas supply equal-per-cell count/mean/median/min/max, including empty, one and even samples. Missing values are not imputed, all original denominators/blockers/recommendations remain, existing finite/input/output limits hold, and no causal or uncertainty inference is emitted.
  - Without opt-in, existing text/JSON report bytes and ordinary profile/evaluation caller semantics remain unchanged. Keep historical reports and experiment command bindings intact, reject stale or mismatched evidence as before, and never promote optional descriptive output into adoption authority.
  - Root, generated-layout and actually fresh/all supported updated installed CLIs exercise the same optional arithmetic and unknown/outcome boundaries through delivered code. Both specs and exact overlay registrations agree; existing mandatory validation and Copier-owned/project-owned preservation remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:7860ed6901ae66e5078faeeb18fc628bdda2c9127156ab79154843ff1dfa5d0f","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:be3e9875f01807f361dd4e0edb1ba3fcd8d0221f127f606ce005867572c31970","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:f318ef0ca03a748b14afff998e0eeab5677af764a9428a54419b4c7dceeeb361","witness":"python3 tests/test-harness-profiles.py"}
  - {"condition_sha256":"sha256:490e8916c94856a9c66623cebb332d12d74452dfab2d269c1ae815414f952c0e","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md
  - CHANGELOG.md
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
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/484-describe-paired-terminal-elapsed-records.md
replan_contract: docs/plan/replanned/contracts/484-paired-elapsed-catalog-integration.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/488-integrate-paired-elapsed-governing-catalogs.md
inherited_acceptance_digests:
  - sha256:5ba122434a47feee140eece5ab44b7d332bc3c91ac5adda4785fc97e4e50eac2
checked_summary_ja: 対応する経過時間記録の差分と記述統計を任意出力する

## Decisions

- Use explicit --paired-elapsed only. Add paired_elapsed_seconds only in opted-in reports for both schemas and text/JSON; do not change ordinary output bytes or existing callers, profile reports, historical records or experiment bindings.
- delta_seconds means the observed candidate task_start_to_terminal_outcome elapsed seconds minus the baseline value for the same frozen case and integer repetition, never an imputed completion duration or causal benefit.
- Enumerate expected pairs in protocol case order and integer repetition order. Refer to existing baseline/candidate observation cells; existing observations bind those cells to source digests, outcomes and parsed measurements. Distinguish missing observations from unobserved elapsed fields and preserve actual zeros.
- Only pairs with both elapsed values observed yield a numeric difference. Include directly measured terminal durations regardless of completed/failed/timed_out/model_unavailable outcome, keep both outcomes traceable and state that timeout is censored relative to completed-task latency. Preserve every original outcome and quality denominator.
- Use equal weight per observed case/repetition cell. Report expected/measured coverage and missing reasons plus count/mean/median/min/max; zero samples produce unavailable/null statistics, one sample is descriptive only, and even median averages the two central deltas. Compute from parsed values before rounding; round summary values to6 decimals, not inputs before subtraction.
- Preserve all current input parsing, structural/digest checks, axis classification, coverage, critical failures, evidence blockers, limit checks, recommendation and empirical-recommendation eligibility. Describe supplied records only, never authenticate real-world claims or infer tokens/cost/latency superiority.
- Keep64 explicit input files,8MiB per input,256 observations and256KiB output unchanged. The existing final output bound refuses before stdout; do not silently truncate or drop missing/failure rows, lift limits or add an alternate acceptance path.
- Keep cohesive pure arithmetic within the existing frozen shared comparator. Root loader imports that same file and stays unchanged. Add no helper outside the existing command digest, no scorer, store, router, controller or schema migration.
- Extend current behavior test builders and add a bounded actual installed-comparator scenario. Connect it to existing truly fresh and validate_common_lane update cases, using the delivered executable without replacing it. Add only the shared comparator and both existing harness specs to the exclusive candidate overlay inventory; retain every prior case.
- Update the root/template harness specification semantically together and changelog after actual CLI proof. Keep inline code spans physically closed; do not weaken carrier rules or historical validation.
- Local completion/publication to dev is the product goal; isolated local publication preflight returns not_required and adds no GitHub authority. Use serial parent_direct under adopted necessity-1 after checked authoring publication, inheriting accepted487 and the unchanged canonical reviewer registry and cumulative/unknown history.
- Main owns interpretation, plan/tier decisions, real apply, independent review admission, validation, commit/archive/managed publication and Issue edits. Orca orchestration/advice stays bounded; no provider/account/payment/configuration change, refusal workaround, push, PR, release or controller adoption is authorized.
- This completes only a bounded descriptive elapsed subfeature if accepted. Issue15 uncertainty/holdout/other metrics/baseline100/live comparison, Issue14 writable promotion, actual productivity and held478 remain separate and unmet.

## Tasks

- [ ] Implement opt-in paired terminal elapsed output as cohesive pure functions in the existing shared comparator, preserving ordinary reports and all existing evidence/adoption semantics.
- [ ] Extend meaningful root/generated-layout arithmetic and boundary cases plus the current actual fresh/update installed consumer scenarios and exact overlay registrations, without weakening existing tests or mandatory commands.
- [ ] Run actual before/after default and opted-in CLI on explicit synthetic source-bound records, retain known/unknown outcomes and input immutability, then align both evaluation specs and changelog.
- [ ] Obtain genuine exact-target independent clearing review, all unchanged focused commands and mandatory own-environment lint/smoke; return actual evidence and complete target to main before staging or commit.
- [ ] Only after main approval commit/accept the reviewed product, complete/archive, verify final lifecycle context and managed-publish this exact task; keep its post-publication retirement obligation and report only supported Issue subfeature eligibility.

## Validation Notes

- Main selected one bounded remaining Issue15 elapsed-description requirement after accepted487, actual local publication227da083ad43152dba4e3138006a2e464dffabba, exact Issue16 checkbox readback, fresh20-Issue inventory and scoped active/backlog duplicate checks.
- Current-work actually restores accepted487, no remaining tasks, select_next_authorized_requirement, known49 corrections/5 diagnoses/68 formal reviews/75 requests/4 reconstructions and unknown history true. Held478 remains explicitly retained_non_runnable with all original findings, candidates and service refusal.
- Actual synthetic-only complete/missing-censored comparator CLI captures and new baseline text captures exited0 with existing shared file ca7ee99428a90a0a3c67d35c9b73d6ad1966014add313ce4d8e656d625413a0d; no new feature output, real model performance or productivity is established.
- Tier1/one acceptance, ordinary risk/ambiguity, unchanged security/validation/external authority. Full parent decision audit468f54a3ef63832a6b16a144d796f5f971b8564e1441a8c5b28894430737606c and closed advisory referent contract stay local outside numbered plans; they are not independent empirical acceptance.
- No product write, staging or commit is authorized by this provisional authoring. Run current correspondence/scope candidates, inspect actual delivery links and preserve unknowns, then validate authoring and obtain main publication approval.
- Actual product execution `issue15-paired-elapsed-484-20261024` retains the same genesis and every prior finding, refusal and known/unknown consumption. The first genuine independent product review returned Medium for removed ordinary-text boundary coverage. Main retained that finding and replaced the fixed-prose assertion with semantic CLI cases for eligible evidence, unobserved model identity and a fast critical failure; no wording test was restored.
- Actual same-input CLI smoke made eight calls, verified paired arithmetic/censoring, four unchanged default text/JSON outputs and unchanged input/source/plan/index custody. The corrected target then passed `python3 tests/test-harness-comparison.py` (87 tests), but `python3 tests/test-harness-profiles.py` exited 1: the repository-default catalog still pins the old evaluation-policy digest. The remaining Copier command and both authoritative commands were not run; no further validation or correction followed the failure.
- Main recorded `diagnosis_required`, obtained a fresh stock independent source diagnosis and matched its source-derived cause to the original failure output. The root and template specifications changed while both `harness-instructions.json` catalogs retain their exact published pre-change digests. Both catalogs lie outside this plan's admitted seven product paths. The independent reviewer had output-digest metadata only; Main separately inspected the original runtime output. Confirmation covers this exact defect, not product acceptance or installed-template success.
- Canonical confirmed diagnosis and classification recorded `replan_required` with `scope_drift`. The requirement, acceptance, validation authority and seven-path scope remain unchanged pending an owner decision; no separate repair, successor, new execution genesis, catalog write, validation weakening or external effect is authorized here.
- Preserve the unaccepted product target `sha256:9364172096621ad96c5c209169249029a1957cce3bb693a6d056f24bcae179b6` and its exact task checkout. No product commit, archive, local publication, Issue update, push or completion is claimed. Detailed failure, independent-review, diagnosis and classification evidence remains in the parent-owned execution directory outside the repository.
