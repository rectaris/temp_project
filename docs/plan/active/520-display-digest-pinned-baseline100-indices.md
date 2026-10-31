# Display separate baseline100 indices from explicit digest-pinned comparison reports

status: in_progress
primary_invariant: Optional indices use only explicit SHA-pinned existing named reports and fixed configuration/case/scorer/environment/sample identities. Separate canonical and operator-designated production references, preserve raw unknown/failure coverage, original default bytes/recommendations/profile bindings and input/output bounds. No new grader, composite, provider, discovery, authority or lifecycle effect.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual unchanged named CLI produced a concrete synthetic report with configuration/environment/case/acceptance/rubric/sample digests and unrounded100.0000004-second data. Existing report sha256:ba5cdb0c3424edd4f637c08cf0bddbcd8e24f3a1ef91d906879b2614145b98c7; bounded arithmetic feasibility sha256:ad4d631301eb26eed86d2e1944736e54921f96ca0b37c7921308d5c2230eca92. No model or new grader ran.","kind":"existing_mechanism"}
  - {"evidence":"Forty actual current CLI outputs cover10 valid legacy/named boundary cases, ordinary/paired modes and JSON/text; all0 with exact original input bytes retained. sha256:2dbaaf16737d2e5aa31816a8223105a89d814ac58067c4cce3d4d82d0819ef88. The proposed canonical-reference option is genuinely absent: actual2/no stdout, sha256:f89b6636508e55c13fd3776b5be54e06742ab3f26567c50f648772cdaf96bd39.","kind":"existing_mechanism"}
  - {"evidence":"Default reports retain unrounded observation metrics, source digests, fixed cases, named configuration/environment digests and integer confirmation counts. Reuse the same bounded regular reader and existing typed validators; global uniqueness/file/output limits already cover explicit roles. Root wrapper delegates to one canonical managed CLI; no new schema file, module or registry is needed.","kind":"existing_mechanism"}
  - {"evidence":"Both current harness-instructions catalogs explicitly bind SPEC_HARNESS_EVALUATION.md by SHA, outside supplemental selection. Root selection is empty and project-owned. Therefore include both catalog updates with the mirrored spec. Existing real Copier comparison consumer runs root, fresh and all7 supported update lanes; reuse it rather than infer delivery from copied source.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit pinned reference reports give separate canonical/production quality-pass, elapsed, billed-cost, intervention and completion indices from unrounded samples. Preserve raw failures/coverage; unknown, incompatible, censored/unsuccessful efficiency, zero and unrepresentable cases are null with reasons. Bad digests/structure, duplicate roles or bounds refuse before stdout.
  - No new flags leaves the same valid legacy/named JSON/text bytes, paired descriptions, decisions and source digests unchanged. Existing profile adoption/recomputation and project-owned selection remain unchanged; changing a production reference cannot rewrite canonical values or authorize adoption.
  - The actual root, fresh and every supported Copier update consumer exercises the optional pinned-reference behavior and preserves project-owned content. Root/template spec and both mandatory-source catalog digests/revisions align; no new file/module/inventory, runtime or validation authority is introduced.
completion_witness_map:
  - {"condition_sha256":"sha256:64a168fa4e936912e886f964d8176657cb46d293c90dca215c5bfd792192c0fb","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:a625b3d5b8b664530f8d346812732be2f32cec8c0fa925901d6e2b83c48bd15d","witness":"python3 tests/test-harness-profiles.py"}
  - {"condition_sha256":"sha256:97ebdaec90750045d88c08cb6f9a4dc2093e11d44ae36bac7339eba577388794","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/compare-harness-runs.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_verification.py
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - scripts/check-copier-template.py
  - docs/agent/harness-profile.json
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/orchestration.md
  - docs/plan/checked/2026/10/16-31/519-select-known-copier-fixture-consumers.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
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
  - Explicit SHA-pinned existing reports provide separate canonical/production100-relative views of known binary quality, measured efficiency and terminal reliability, with raw unknown/failure coverage and undefined cases intact. Default bytes, decisions/profile contracts and bounds stay unchanged. Real CLI/fresh/all updates, independent review and original focused/lint/smoke pass.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:a3876476ddcefd6612553b1e8817db55a9d34e656661654c5e780b07ec8e5949","stage":"focused","witness":"python3 tests/test-harness-comparison.py"}
checked_summary_ja: 固定した比較reportを基準100として指標を分離表示する

## Decisions

- One indivisible Tier1 ordinary/low advisory fixed-reference index invariant, one acceptance and eight exact product paths. Source519 is accepted/published/retired. Preserve adopted necessity-1 Git7501/B2, canonical reviewer registry, known81/8/132/5/144 and unknown history, eight obligations and non-runnable source478. No writable worker or controller adoption.
- A CanonicalBaseline is explicit existing schema2 comparison-report bytes plus a configuration id and expected SHA256. Its case/acceptance/rubric/repository, configuration/environment and sample identities are already present. Reuse those records, not each current pair baseline, a new schema/registry, a grader, inferred weights or a fabricated baseline.
- Add optional --canonical-baseline REPORT CONFIGURATION_ID SHA256 and independent --production-baseline REPORT CONFIGURATION_ID SHA256. Reject repeated options. Read only those files through existing bounded regular-file helpers, include them in total/physical-identity gates and verify exact bytes before use. Production is operator designation, not observed deployment.
- Derive unrounded metric values from observation rows, not rounded summaries. Quality is existing all-run binary acceptance pass fraction, reliability is terminal completed fraction; their index is100*current/reference. Efficiency separately uses all measured elapsed mean, billed amount total and intervention total, with100*reference/current. No composite, absolute score or new grading.
- Keep the full roster and every failure/timeout/unavailable record. Match case/task/acceptance/rubric/repository, repetitions, invariant/authority, metric boundaries and environment digests. Preserve configuration/metric unknowns; partial or incompatible coverage, zero reference, inverse zero current, currency differences and unrepresentable arithmetic yield null and reasons.
- Efficiency indices require comparable complete terminal results, never a successful-survivor subset or censored/failed duration treated as productive speed. Raw values, outcome and critical counts, denominators and existing paired descriptions remain visible. Schema1 lacks an environment identity: retain its default behavior and show insufficient conditions rather than infer that identity.
- A pinned report authenticates no provider, reviewer, grading truth, freeze order or holdout. Use existing admissibility/confirmation data as reported evidence, not independent verification. Scorer versions/weights remain references through case acceptance/rubric digests; do not load a rubric, invent numeric weights, CI, unobserved resources or causal productivity.
- Without new flags keep original report JSON/text bytes, schema1/2 decisions, profile bindings and frozen experiment commands. With flags add a separate derived namespace/text section only; allow existing paired descriptions without changing them. Distinct canonical and production references must not rewrite one another. Keep all existing input/output bounds and no-snapshot limit.
- Keep one canonical template comparator and unchanged root wrapper. Mirror the governing spec, update both actual harness-instructions references and advance only their evaluation-policy revision to v2. Keep security source, project-owned empty selection, supplemental revisions and historical frozen artifacts untouched. Existing declarations/inventories already contain all selected files.
- Add meaningful boundary/arithmetic consumers only in the existing comparison suite and actual installed harness; no source-shape, wording, copying or mock-call tests. Capture real changed CLI, exact same-input defaults and root/generated/fresh/all7 update results separately. Existing whole comparison/profile/Copier focused and original lint/smoke stay unchanged in the own locked environment.
- Main owns serial writes/integration, actual captures, genuine exact-target native final review, validation acceptance, scoped commits, normal archive and managed publication/retirement. One comparator contract ties the files; no parallel group or new visible Orca tab is needed. Settled Orca role tabs remain closed and helper claims remain advisory.
- Author in one exact direct-task checkout, publish its fully validated active plan before product edits, then prepare the exact plan checkout. Private evidence0600 and original notes append-only. Later reconcile only exercised Issue15/17 scope; keep wider scoring/statistics/effects and Issue36 deferred unknowns. No push, PR/merge/release, provider/account/payment change or held-operation retry.

## Tasks

- [ ] Publish the validated bounded active plan from its direct-task checkout, then prepare the exact implementation checkout without reopening held sources.
- [ ] Implement explicit pinned-reference parsing and five separated indices using existing report data and bounds; add real consumer edge tests and installed exercise, replay unchanged defaults and smoke actual CLI, then update mirrored spec/catalogs and changelog.
- [ ] Obtain genuine final-target independent clearance and all three declared focused witnesses plus unchanged original lint/smoke in the own locked environment; accept the exact matching product commit.
- [ ] Append actual proof without rewriting original Validation Notes, complete/archive normally and commit the closing transaction. Perform managed local publication/retirement and fresh scoped Issue reconciliation afterward as actual separate actions.

## Validation Notes

- The user requests autonomous remaining-Issue development under Orca supervision, evidence-scoped feature/completion checks, closure only when full conditions hold and closed finished role tabs. This goal implements a usable fixed-reference view for existing binary metrics; no general weighted grader, scoring ledger, new model evaluation or effect claim.
- Private issue15-fixed-reference100-decision-audit.txt and the actual baseline-report/arithmetic/default-output captures precede numbered admission. Source is accepted519 publication62ad2cb476b781d38c7fce4dca6b64e8c939479d. The fixed reference is immutable selected bytes/configuration, not a changing current-pair baseline or authenticated production state.
- Read both mandatory-source catalogs directly: each binds the changed evaluation spec by SHA, while the root project-owned selection is empty. Include the actual catalog consumers before execution; optional scope-candidates remains advisory and dynamic consumers stay unknown.
- Ruff reference lookup actually refused textDocument/references with -32601. Use bounded literal call mapping where unavailable; diagnostics remain available. The parser signature need not change. Root wrapper delegates unchanged to the canonical shared command.
- Issue36 has only existing Tier-only/downgrade refusal observations, retained byte integrity and an unresolved general transition. It is unnumbered/deprioritized, not shelved or completed. Preserve all its requirements and source478 non-runnable findings/refusal; do not use this independent arithmetic feature as a restart or substitute.
