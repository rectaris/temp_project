# Separate shared observation input responsibilities without changing consumer behavior

status: in_progress
primary_invariant: The six existing generic observation input symbols have one stdlib-only canonical owner, while every migrated observation consumer preserves its existing source identity, anchored acquisition, decoding, CLI behavior, privacy, bounds and authority.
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
  - {"evidence":"Current OMP module defines the six generic symbols, and bounded static production references identify OMP, execution-journal and summary consumers. Root wrapper already delegates canonical summary. Existing AST stdlib predicate, copier inventories and root/fresh/update consumer harnesses provide the implementation path; dynamic/external imports remain unknown.","kind":"existing_mechanism"}
  - {"evidence":"Original-preserving external issue16-discovery-private trial extracted the exact six AST definitions with unchanged decorators and matched twelve numeric/strict-JSON/regular-source/symlink/parent-substitution/source-mutation cases against original namespace. Product_changed and numbered_plan_created were false; full consumer/distribution/benefit proof is not claimed.","kind":"bounded_prototype"}
completion_conditions:
  - Move exactly the six existing generic observation input symbols into one canonical stdlib-only observation_inputs module and migrate every observed OMP/journal/summary caller without old aliases, re-exports, copies or wrappers; retain algorithms/messages, source acquisition/identity and strict decoding, CLI defaults/roles, output/privacy/bounds and valid/partial/failure behavior.
  - Apply the existing non-executing AST direct-import predicate to the existing root plan-source leaf and the new observation-input leaf, accepting stdlib and refusing relative/project/third-party/mixed/nested imports plus missing/unreadable/malformed sources; leave undefined boundaries and dynamic closure unknown.
  - Register the canonical module in existing source/generated/current-update inventories and distribution checks. Execute root/shared/fresh/all-update consumers, preserving project-owned product/policy/config/history/validation and accepted543/544 behavior; paired logging specs identify responsibilities and limits without claiming complete separation or measured benefit.
completion_witness_map:
  - {"condition_sha256":"sha256:aef900d55e5313b074fd44652f6a9c00354e8ae585e2d4b7e230b017c2c77548","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:cf6ee51063b542c49e2b3f950d76797b601f0e9e18daba96a581a2092d1d134b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b04e85c7258bc58022a40efa1d82f2162527ea9876089df3613e04f7ccf6f2ee","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/observation_inputs.py
  - template/.project-agent-workflow/scripts/omp_session_observations.py
  - template/.project-agent-workflow/scripts/execution_journal_observations.py
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - scripts/check-root-agent-policy.py
  - tests/validation_tools/plan.py
  - tests/hooks/resource_summary.py
  - tests/copier-update.sh
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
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
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Separate six shared observation-input symbols into one canonical stdlib leaf; migrate callers/delivery without aliases and preserve CLI, source safety, decoding, privacy, bounds and authority. Enforce agreed direct-import boundaries, verify root/fresh/update behavior, and pass exact-target independent review plus all original validation; infer no whole-Issue completion or maintenance benefit.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:d7f4b7e3251a6e0f00e5034f2725ac0bd271b588676b6c5dc55dab7db27ec86a","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 観測の共有入力処理をOMP固有処理から分離し、既存の利用側と配布動作を保つ。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance item and fourteen exact product paths; source acquisition algorithms/security boundary, original mandatory validation authority and external-effect authority remain unchanged.
- The concrete referent is ObservationError, unique_object, reject_constant, bounded_number, acquire_source and source_identity currently in OMP observations. Name the single canonical owner observation_inputs.py only after fixing this referent; retain existing messages and semantics, and leave timing/fingerprints/statistics/event interpretation in their current domain owners.
- Migrate all observed static callers without compatibility exports/aliases/wrappers or duplicate parsers. Keep journal parse_int=int and every current role-specific decoder/bound/renderer decision unchanged; generic extraction must not standardize different consumer contracts.
- Extend the existing AST direct-stdlib predicate over exactly its old root-only plan-source leaf and the new observation-input leaf; migrate its internal callers/tests consistently, do not add another checker, execute inspected source, invent rules for other modules or claim dynamic closure.
- Use existing canonical template/root delegation, source/generated inventories, current versioned fixture overlay and distribution check. The managed ownership wildcard already covers the new file; do not alter project ownership, immutable historical fixtures, controller pins or harness catalogs without actual evidence.
- Use actual before/after original journal/snapshot and explicit OMP fixture CLI smoke, independent source/byte observations and representative shared-input isolation outside permanent tests; preserve full old suites and add permanent tests only for plausible consumer-visible boundary failures, not wiring/copy/source assertions.
- Previous544 productd529843e6cf6762725f03e0f30130133935d7f29 and publication9a69203c55964e9d6ce864fb28ae4b41b36472e5 are accepted and retired; current-work restored accepted544. New serial parent-direct admission reuses the canonical reviewer registry and adopted necessity-1 with a genuinely new0700 external state parent before genesis, without changing old542/425 originals/stops/unknown consumption.
- Main owns exact authoring, all product edits, actual validation, native receipt admission, commits/archive/local publication and user-authorized Issue reflection. Orca metadata/advice grants no execution authority; no unsupported helper, parallel group, code push, release, credential/provider change or controller adoption.
- After smoke, update paired logging docs/changelog; after exact reviewed/validated product acceptance, preserve old Validation Notes and append new evidence only. Reflect limited Issue16 criteria only after managed publication/retirement and exact external gates, retain whole-Issue/benefit unknowns, then reassess remaining work.

## Tasks

- [ ] Publish exact checked authoring and retire the direct authoring task; prepare the sole plan checkout, original policy/registry and new private state parent, then admit genuine native route and execution gate before product writes.
- [ ] Move exactly the six shared input symbols into their canonical stdlib-only owner and cut over all observed OMP/journal/summary callers without changing role-specific behavior or leaving aliases/duplicates.
- [ ] Extend the existing direct-import boundary predicate and its real normal/counterexample tests only for the two declared leaves; register the new canonical file through existing source/generated/current-fixture distribution.
- [ ] Exercise actual root/shared before/after CLI/source behavior and existing fresh/all-update consumers, retain representative input-boundary isolation evidence and project-owned artifacts, and add only meaningful consumer-boundary regressions.
- [ ] After smoke proof update paired logging/changelog, inspect the exact fourteen-file target, obtain genuine independent native clearance, run all original focused and mandatory suites in this task own locked environment, and accept/commit/archive/publish with exact task retirement.
- [ ] Prepare limited Issue16 reflection and residual reassessment before archive, execute any external update only after actual local publication/retirement and fresh exact-target gates, then start the next authorized independent requirement.

## Validation Notes

- Owner directive: 提案の方針で、 Issue にある機能の残件や未確認事項を減らすように作業を進めよ。
- The owner explicitly asks for autonomous next-goal selection after accepted development and evidence-bound Issue reflection. Published544 is accepted and retired; fresh exact Issue31/17 bodies each gained two limited checked subitems while broad conditions and OPEN state remained. All17 fresh open identities and remaining criteria were compared; no whole Issue was eligible for closure.
- Issue15 Plan488 statistics already exist and were actually exercised; they are not new work. Issue16 now selects a concrete code responsibility rather than an investigation-only or efficacy-evaluation numbered plan. The existing twelve-case external prototype grants no product acceptance or new runtime/security authority.
- Decision audit is outside active plans in the original authoring task artifact .agent-artifacts/issue16/decision-audit.md; follow the managed publisher relocation record after task retirement rather than rewriting this historical note. Main external transcript and hook originals are not ingested; actual command captures and independently verified native session evidence remain distinct.
- The initial authoring preflight refused completion condition3 prose at405 bytes against its400-byte bound, before any numbered plan or product write; shortened wording preserves its scope and obligations. Corrected scope-candidates check passed0: root wrapper candidate was directly reviewed as unchanged canonical delegation, logging counterparts and all registration/distribution paths are admitted, new-source unavailability is expected before creation, and absolute/dynamic/effective Python membership remains unknown. Empty lexical relative relations/cycles prove no global dependency closure or runtime source identity.
