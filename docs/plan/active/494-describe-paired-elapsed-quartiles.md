# Describe observed paired elapsed quartiles without changing comparison decisions

status: in_progress
primary_invariant: Optional paired elapsed quartiles derive only from unrounded observed same-case/repetition terminal deltas; missing/outcome/timeout coverage, ordinary reports, comparison decisions and authority remain unchanged across delivered consumers.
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
  - {"evidence":"Actual existing root comparison CLI with explicit synthetic elapsed records [1,2,9,20] reports count4/mean8/median5.5/min1/max20, but no p25/p75/interquartile_range. The existing optional reporter already sorts observed unrounded deltas, retains all pairs/outcomes and bounds elapsed values to31536000 seconds.","kind":"existing_mechanism"}
  - {"evidence":"Root forwards to the one delivered template comparator. Existing PairedElapsedTest and actual fresh/supported Copier helper exercise optional arithmetic, missing/unsuccessful records, ordinary-output compatibility and updated installed consumers.","kind":"existing_mechanism"}
  - {"evidence":"Checked488 already integrates both evaluation specifications, their separate governing-source digests and exclusive update registrations. Declare these exact existing files before edits; keep catalog identifiers, selections and frozen records unchanged.","kind":"existing_mechanism"}
completion_conditions:
  - Existing --paired-elapsed adds p25, p75 and interquartile_range from sorted unrounded observed deltas, using linear interpolation at (n-1)*p. Empty samples have null statistics; a singleton has its actual delta at both quartiles and zero spread. Subtract unrounded quartiles before six-place display rounding.
  - Retain full pair/missing coverage, measured zero and failed/timeout/unavailable outcomes, with censoring visible. Ordinary unflagged bytes, previous summary values, comparison/quality/blocker decisions, all finite/input/output limits and frozen records/experiment bindings stay unchanged. No uncertainty or adoption is inferred.
  - Both changed evaluation specs match their own governing source content_digest in the existing catalogs. Existing profile validation preserves selection, adoption/rollback, ordinary-report digest and authority semantics; no host instruction loading or provider execution is inferred.
  - Root/generated and actual fresh/all supported updated installed CLIs expose the same optional quartiles and unknown/censoring behavior. Preserve project-owned product, policy, configuration, history and validation without widening selection, comparison or execution authority.
completion_witness_map:
  - {"condition_sha256":"sha256:0851a3e4591481551fa592f3022db1a8812dd5b31510c36be4ac5d2ea75de80f","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:b5a956756ea59cd33a997bafbf8f0e2bcc8433deb208a6c7ca9d2301f59b3aea","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:eb14028405f4e7b40e9debd0a2e554d0f68aee5d324c73b7af729510d4bcf65a","witness":"python3 tests/test-harness-profiles.py"}
  - {"condition_sha256":"sha256:62e2cf47c734c11e800b5d0347437ec998f5e2b0cd707274ae43e8d5240b0f9d","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/harness-instructions.json
  - template/.project-agent-workflow/docs/agent/harness-instructions.json
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/create-root-plan.py
  - scripts/compare-harness-runs.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/488-integrate-paired-elapsed-governing-catalogs.md
  - docs/agent/spec-index.yaml
  - tests/test-harness-profiles.py
  - docs/plan/checked/2026/10/16-31/493-normalize-codex-custom-tool-transcripts.md
required_specs:
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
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
  - The existing optional reporter exposes source-linked empirical paired elapsed quartiles and spread across root/generated/fresh/supported updated consumers. Preserve missing/outcome/censoring coverage, ordinary reports, decisions, limits and profile safety; claim no inferential uncertainty, adoption, efficiency or whole-Issue completion.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:721df29f984728c97a1deb781cec98ea414329df15cee757ea505f732a530aa3","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Actual493 product35dae48cfb600061199c075f0a40d8559fa77af1 and local publicationf017b058f6eea4a87ea84e3fe0b87540beb7af53 are accepted, its task checkout/branch are absent, and Issue15 update8f31783b1495c5f95dcce2bf64065ce175a8c9e455bf851faa6f2d2d61511ccd is read back. Use checked authoring and publish this active plan before product implementation.
  - No optional distribution output waives ordinary comparison/profile validation, independent acceptance, external-effect authorization or a stopped execution. Keep every original Issue15 requirement not covered here explicitly incomplete.
checked_summary_ja: 観測した経過時間差の分布を四分位点で示す

## Decisions

- Tier1 with exactly one acceptance item and one optional descriptive-statistics invariant. Actual493 product35dae48 and local publicationf017b058 are accepted with task checkout/branch absent and Issue15 read back; serial parent-direct necessity-1 inherits that accepted history and the existing canonical reviewer registry.
- Extend only existing --paired-elapsed and its existing delta_summary with p25, p75 and interquartile_range. Use the already sorted unrounded observed deltas and linear interpolation at (n-1)*p; do not add a score, new flag, duplicate reporter, sort/copy or execution path.
- For no observations all three new statistics are null. One actual observation supplies both quartiles and known zero IQR. Compute spread from unrounded quartiles, then round each new display value to six places; existing mean/median/min/max arithmetic remains unchanged.
- Keep directly measured failed, timed-out and unavailable terminal durations, missing/zero distinctions, case/repetition weights, expected denominators and all source evidence. These are empirical terminal-duration descriptions, not completed-task latency, population uncertainty, comparative benefit or adoption.
- Preserve ordinary unflagged output bytes, old summary fields, every comparison/quality/blocker decision, finite/input/output limits, historical reports and frozen experiment commands. Bootstrap uncertainty, holdout, resource/cache controls and CanonicalBaseline normalization remain separate original requirements.
- Use the sole delivered template comparator through its unchanged root wrapper. Update both evaluation specifications and each own governing content_digest together, keeping catalog identifiers/revisions, optional selections, profile checker and existing exclusive source inventory unchanged.
- Extend existing actual CLI arithmetic regressions and existing fresh/all supported updated installed scenarios, including null/singleton/interpolation/unrounded arithmetic, missing and censored/unsuccessful records. After actual smoke, mirror documentation/changelog; main owns exact final-target review, all unchanged focused/full commands, commits, archive, local publication and Issue proof.
- Do not resume source484, source478 or any stopped run, reset counters or weaken original requirements. No external code push/PR/release/deployment, runtime/provider/account/payment change or controller adoption is authorized.

## Tasks

- [ ] Implement empirical p25/p75/interquartile_range in the existing optional paired elapsed reporter without changing ordinary reports or previous arithmetic.
- [ ] Extend actual root/generated CLI regressions and the existing installed fresh/supported-update cases for interpolation, empty/singleton/zero, rounding, missing and unsuccessful/censored data.
- [ ] Exercise the actual changed comparator with normal/counterexample inputs, then align both evaluation specs, their own governing catalog digests and the changelog.
- [ ] Obtain final exact-target independent clearing review and every unchanged focused/profile/installed/full witness before committing and accepting the product.
- [ ] Complete/archive, normally managed-publish and retire the exact task, then synchronize only proven Issue checks and select/start the next reachable requirement.

## Validation Notes

- Unnumbered parent audit and actual synthetic root-CLI before evidence remain outside plan-lifecycle records under issue15-paired-distribution-20261025. The CLI confirms only the missing descriptive fields, not model performance, statistical uncertainty or implementation acceptance.
- Use the accepted optional scope diagnostic on current evaluation-policy inputs after493 publication. Source491 catalog correspondence remains advisory; including the two catalog paths grants no authority before exact checked authoring/publication and changes no selection or controller policy.
- All original uncertainty, holdout, baseline100, resource/cache, real backend comparison and observed development-effect requirements remain. This plan must not relabel a partial descriptive feature as whole-Issue completion.
- Parent unnumbered audit99e27ae999ee5e04e4c3470df283e75a24710d0c8f9c9aa798214ff51e7057e9 follows fresh Issue15/17/23/31 source snapshots and actual493 publication87868a09a26e1f023354935bb5ec05f1153bebf4a1670cabb7be4aab6e478c1d. Issue15 readback8f31783b1495c5f95dcce2bf64065ce175a8c9e455bf851faa6f2d2d61511ccd marks only493 accepted; the quartile candidate was still unnumbered and unimplemented at that observation.
- Direct source inspection confirms one existing deltas.sort before summary arithmetic and generic delta_summary text rendering; no second sort, copy, formatter or execution path is needed. Preserve the older unadmitted draft bytes and every separate original requirement; this input is provisional until its own task validation, scoped commit and normal publication.
- The checked v3 report7d6ee0fe4776806cbd03b5be622820ff9b0f3c62c2d0b285f676a812af715b27 exposed a declared but unbound profiles witness. Before rendering any plan, parent bound the already-required catalog/profile condition explicitly so focused validation derives comparison, profiles and installed commands; the original acceptance, eight write paths, safety and full suite are unchanged.
- Exact checked authoring inputb85fe56aeb141f4b9c2a45d4f07825c304baa41168d8971f008d1928f5db24b0 produced this lock-allocated provisional494 plan, report775d1048994a6fd9e18179dc5a411044223c9ff33e4fdeec54d287aaf02d3094. Same-eight-path advisory scope report7d6ee0fe4776806cbd03b5be622820ff9b0f3c62c2d0b285f676a812af715b27 shows both governing catalog correspondences already declared and existing update registrations; unknown executable/dynamic correspondence remains unknown, not a scope-expansion instruction. Actual root wrapper delegates to the sole template comparator and stays unchanged.
- Before broad authoring validation, parent staged only this own plan and docs/plan/plan.md, proofc221ba81bb436e6d2dd411c815194e8d820503ec263d35a41f4781848038a784. This applies the already-proved tracked-overlay prerequisite without repeating493's failure, changing a fixture or auto-staging unrelated files. Actual early selection then passed only the two default diff checks and retained both paths as uncovered with original lint/smoke still required; observation2656a3c5ecf6789f9b92d9940fcdb3979673340562a6ed7656f73003c6132f60 is a parent observation, not reconstructed raw output or acceptance.
- Authoring capture01 ran original scripts/lint-project-workflow.sh then tests/smoke.sh in this exact task's own locked environment, both0, complete outputs0d114a3782966c94b03e38a2dd105d494b8ee8a6f8edcb435b42d05b8f6544a8 and339f8414d724a77673f392481244676390f655b98434419c26735cf8d42c5528. Main independently verified output checksums, sourcef017b058f6eea4a87ea84e3fe0b87540beb7af53, staged input membership and unchanged plan/input bytes before admissionb3bb8bc25245f2dfad04da04e8e66b3ec12fe2ab272da6673aee6f1108313047.
- Additional actual root CLI before evidenced4b24ca504f3e297cee0c1b24429dd3872c47bd9d8d2adfecc72abd6539ac2b0 retains exact ordinary JSON/text bytes and old flagged decisions/pairs for interpolation, empty, nonzero singleton, unrounded and missing/censored inputs. All twenty actual invocations completed0 on owned synthetic records, with no quartile fields yet; this is not product acceptance, live model/provider use or a performance comparison.
- Profile-focused tests directly exercise the actual root default catalog and existing selection/adoption/rollback behavior; actual fresh/all supported installed consumers and automatic counterpart checks remain required for delivered catalog/specification binding. Do not infer complete template delivery or host activation from the root-only check.
- These authoring records remain provisional until the exact own plan/index commit is normally published and its direct-task checkout/branch retired. Only then create the separate admitted product checkout/execution, preserving accepted493 ancestry and known/unknown history; no product path has been edited or product success claimed here.
