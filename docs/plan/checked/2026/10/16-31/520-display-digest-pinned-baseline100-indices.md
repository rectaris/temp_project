# Display separate baseline100 indices from explicit digest-pinned comparison reports

status: checked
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

- [x] Publish the validated bounded active plan from its direct-task checkout, then prepare the exact implementation checkout without reopening held sources.
- [x] Implement explicit pinned-reference parsing and five separated indices using existing report data and bounds; add real consumer edge tests and installed exercise, replay unchanged defaults and smoke actual CLI, then update mirrored spec/catalogs and changelog.
- [x] Obtain genuine final-target independent clearance and all three declared focused witnesses plus unchanged original lint/smoke in the own locked environment; accept the exact matching product commit.
- [x] Append actual proof without rewriting original Validation Notes, complete/archive normally and commit the closing transaction. Perform managed local publication/retirement and fresh scoped Issue reconciliation afterward as actual separate actions.

## Validation Notes

- The user requests autonomous remaining-Issue development under Orca supervision, evidence-scoped feature/completion checks, closure only when full conditions hold and closed finished role tabs. This goal implements a usable fixed-reference view for existing binary metrics; no general weighted grader, scoring ledger, new model evaluation or effect claim.
- Private issue15-fixed-reference100-decision-audit.txt and the actual baseline-report/arithmetic/default-output captures precede numbered admission. Source is accepted519 publication62ad2cb476b781d38c7fce4dca6b64e8c939479d. The fixed reference is immutable selected bytes/configuration, not a changing current-pair baseline or authenticated production state.
- Read both mandatory-source catalogs directly: each binds the changed evaluation spec by SHA, while the root project-owned selection is empty. Include the actual catalog consumers before execution; optional scope-candidates remains advisory and dynamic consumers stay unknown.
- Ruff reference lookup actually refused textDocument/references with -32601. Use bounded literal call mapping where unavailable; diagnostics remain available. The parser signature need not change. Root wrapper delegates unchanged to the canonical shared command.
- Issue36 has only existing Tier-only/downgrade refusal observations, retained byte integrity and an unresolved general transition. It is unnumbered/deprioritized, not shelved or completed. Preserve all its requirements and source478 non-runnable findings/refusal; do not use this independent arithmetic feature as a restart or substitute.

- Authoring was published locally as eb3635a60c653edda778e3a179f33bc009925fc8 after its own unchanged lint/smoke both returned0. Its direct-task checkout and branch were removed; the exact plan checkout started only afterward. Genuine route01 and the canonical execution gate returned0 under adopted7501/B2, with no writable worker or controller adoption.
- The actual optional CLI now selects explicit report bytes/configuration/SHA for separate canonical and operator-designated production references. Five indices retain current/reference unrounded values, observation counts, denominators and currencies in JSON and text. Actual synthetic100.0000004/50 data yields elapsed200.000001; this is arithmetic behavior, not model performance, authenticated grading/deployment or adoption evidence.
- Before the change the new option actually returned2/no stdout, sha256:f89b6636508e55c13fd3776b5be54e06742ab3f26567c50f648772cdaf96bd39. Forty exact original-input default/paired JSON/text runs remain byte-equal after both corrections; final capture sha256:067f199ad6845094432b476ae9beb1025b52f517cb4f60e6408680bf71fe87cc. Explicit owned fixture bytes were preserved in private sha256:e67a4662d5cff69712c3ccf451354c9c457e5e46c38ec8bf5d3fa1a8ba50f1e1 before removing both temporary fixture trees.
- Actual CLI boundaries include64 total files accepted/65 refused with a reference counted, an8388609-byte reference refused, and260096 ordinary UTF-8 output bytes accepted while adding indices refuses before stdout. Known zero, inverse-zero, missing values, context/currency differences and noncompleted efficiency remain explicitly undefined. Positive floating-point underflow was reproduced and corrected without changing ordinary arithmetic or substituting a measured zero.
- Genuine review01 found one Medium: text omitted its measurement basis. Genuine review02 found one remaining Medium: saved rows reused sample source digests. Both findings and completed same-plan corrections remain recorded. Semantic failing-before outputs are sha256:04263838549bf33d76fde749fa8ef057ac51b5367b9339c2c1f81e576e56dadb and sha256:65d047ce69278c3fb4022c526a5c586de84ebaf0b3176c1375f37acd669f22a0. Per-report uniqueness now matches the normal loader; valid reuse across distinct fixed reports remains allowed.
- Genuine review03 found none on exact final target sha256:d6c241a1258f840d2fc0568d39939c08c31bcc33a604aac128cf6d56da3fd811 and identity sha256:cfa1bb693bac74496b76a271b881f8e4cd95eaaf0be5daafc2abf9442ae8fa55. Receipt sha256:8a6d28b9263b1c0fc2a55d85bec09ca1e4ad488aeb8d8e569ece62e0e98dd134 was admitted through the shared canonical reviewer registry. Requested native profile is not provider-resolved model proof; runtime model observations stay not_observed.
- All final focused commands actually returned0 in the task environment: comparison96 cases, unchanged Profile18 cases, and full real Copier root/fresh/all7 update consumers. Each actual consumer exercised JSON/text measurement bases, immutable reference roles, censoring and pin/alias/repeated-sample refusal while retaining project-owned content. Focused receipt sha256:9215322099643e642f64ca3b1ce0129db92d74d4ca3d03545fff9e0227b756ff; full Copier output sha256:fe677bb1283f70ac1d302aa35536d7eed9882af75ccc0d14df8f69484c09743c. No copied-source parity or early selection substitutes for that delivery witness.
- Original scripts/lint-project-workflow.sh and tests/smoke.sh ran unchanged through own uv run --locked and both actually returned0. Receipt sha256:782eef0fe6ba00fea15ea96da6f648f2d7048cd2f83d59920a0e841cd04fb01a binds raw outputs sha256:4dac83357620e52cbc2739d33e5c728b10fe65d9515ab6e19cc84151948fd989 and sha256:f199bf2cbd2ac8a47f90386f365be3f267ecd3b7cb2616936f3503be5ffa6261. Actual wall times were1591.690424408 and150.185777982 seconds. Smoke stderr also contains a generated-typescript lint-plan-docs BrokenPipeError and backend=fallback; those observed bytes are retained, not called clean, suppressed or used to change the command.
- Root/template evaluation policy and mandatory-source catalogs now bind revisionv2 to actual sha256:bc4b9eedf923c59a533f05bce06db4bf9fc5f0074fd50622795211ef4f4197cc and sha256:7644ae70d4d7a8bac964f1a0801a6abe8a2de86d58dc5033bedce1032955db21. Static alignment returned0. Security bindings, empty project-owned selection, historical frozen artifacts, root wrapper, file inventory and runtime/validation authority remain unchanged.
- Main owned serial edits, real captures and acceptance. Native helpers were read-only and ran no repository validation. No new visible Orca role tab was opened for this coupled goal. Local parent preparation errors are preserved, including a completed-versus-started assertion and one rejected assessment using latest sequence instead of retained finding precedence; the latter left state unchanged and its corrected preparation is private sha256:4e863fcb33e99242d92aaaa41e1664719d8bf96ab82d88c1e4058af0229bf759. No event, count, source operation or review session was reset or replayed.
- Exact product4a709eed9d296e2443ab96d72d76682f5b7afcfd is canonically implementation_accepted. Current work retains3 completed genuine reviews and2 completed corrections plus all inherited unknown history, eight obligations and non-runnable source478. No held service operation was retried, rerouted, rephrased or substituted.
- Reviewed local feedback bytes sha256:ae6582a48dde784833499876cc442ab328a6962186fd571a34f956e33f3831bd were checked and drafted only under ignored .agent-artifacts/template-feedback/baseline100-derived-contract-20261031.json. Consumed template revision and attribution remain unknown; existing guidance should be applied earlier rather than duplicated. No tracked record or external feedback post was made.
- This closing transaction covers normal completion/archive and its closing commit. Managed local source publication/retirement and fresh Issue15/17 reconciliation remain separate post-commit actions, not claims made in advance here. Wider weighted grading/statistics, actual model/effect measurements, Issue34 comparative effects and Issue36's general transition remain uncompleted; no remote code push, PR, merge, release, account/provider/payment change or new authority occurred.
