# Evaluate caller-declared required CI at the exact retained PR head

status: checked
primary_invariant: Only a nonempty explicit caller-selected CI set uniquely successful at the exact expected retained head of an open unmerged PR may report aggregate observation success; stale, missing, ambiguous, unknown or inactive results grant no authority and report evaluation never changes state or old outputs.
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
  - {"evidence":"Actual root/generated-layout baseline report succeeds without options but rejects explicit expected-head/required-check options with fixed diagnostics and unchanged state bytes/inode. Existing normalize_ci:205-234 retains exact-head check/status observations.","kind":"existing_mechanism"}
  - {"evidence":"report:642-673 validates and exposes saved observation; main:892-959 uses one private lock, bounded canonical rendering and no replacement for report. A derived optional record needs no schema or provider call.","kind":"existing_mechanism"}
  - {"evidence":"Existing _installed_refresh_case:1384 onward is invoked by actual fresh and three supported Copier update lanes. Extend this same helper to exercise exact-head CI results and nonmutation without new registrations or shell callers.","kind":"existing_mechanism"}
completion_conditions:
  - The existing report accepts an expected head and a nonempty explicit set of case-sensitive required check names and/or status contexts, refuses incomplete or repeated selectors and stale expected head, and leaves the no-options report contract unchanged.
  - Evaluation reports unique-match CI outcomes and missing/ambiguous observations without guessing rerun order or provider identity. Only explicit unique success for every requirement on an open unmerged PR yields aggregate observation success; nonterminal, neutral/skipped, unsupported, contradictory and inactive data never do.
  - Root, generated-layout, actual fresh and supported updated installed CLIs evaluate the same supplied requirement set against saved observations without state replacement, schema migration, hint serving, provider/model calls or execution/acceptance effects, preserving product/policy/history/validation.
completion_witness_map:
  - {"condition_sha256":"sha256:eca449f2b2ff6ec6812f8efcc8727e2997fe465f70f9ee54df287e006cbd1669","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:c8810cf18da3aadb27d6c7c600fd91010a607d14e2347d2bedd56dee396c5d83","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b6f84e7e98436a069df5b802762367978e06dad870eb0837ea7f188957557df4","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - tests/validation_tools/pr_review_intake.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/pr-review-intake.py
  - template/.project-agent-workflow/scripts/pr-review-intake.py
  - tests/test-validation-tools.py
  - tests/smoke.sh
  - tests/copier-update.sh
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/482-request-refresh-for-pr-head-and-reopen-events.md
required_specs:
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and actual fresh/updated installed report CLIs evaluate a nonempty caller-declared CI requirement set at the exact expected saved PR head, distinguish unique successes from missing/ambiguous/nonterminal/unsupported/inactive outcomes, preserve old output/state/history and confer no remote freshness, branch-protection, repair, publication or acceptance authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:83314cafb04b16be602893ea6cd200d47e9b5f400feb39b8ef52b84c422107a7","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring before implementation; admit one serial parent-direct execution inheriting accepted482 and the original canonical reviewer registry, without reopening any stopped source.
  - Unestablished deployment, comparison, authentication, data-use and fee conditions block those operations only, never supply new local or external authority.
checked_summary_ja: 保存済みのPR headに対して明示した必須CIを照合する

## Decisions

- An explicit expected retained Git head and a nonempty case-sensitive set of check names and/or commit-status contexts selected by the caller. Extend only report with --expected-head and repeatable --required-check/--required-status selectors; no-options results and all existing commands remain unchanged.
- required_ci means the derived report record for caller-declared exact-name CI requirements at one retained head and observation; its outcome is not remote freshness, branch protection, repair completion or authority. _evaluate_required_ci means the local deterministic action that computes the caller-selected required-CI observation result without a provider call, state change or acceptance effect.
- Require at least one selector and the exact expected saved head; names remain case-sensitive and duplicate selectors within one kind refuse. A check and status may share a name because their identities differ.
- Index saved check/status rows once by selected name/context. Missing results are missing; multiple matches are ambiguous regardless of IDs/order/success; unavailable app/timestamp data stays unavailable.
- A check passes only when status is completed and conclusion success; a status passes only with state success. Preserve nonterminal/terminal outcomes, treat unknown or contradictory data as unknown, and never promote neutral/skipped to success.
- A closed/merged PR has inactive aggregate result even if its historical CI rows succeeded. Report only the latest retained observation, with head/target/time and caller-declared selection provenance; new remote events or pending hints imply no reacquisition.
- Keep existing schema, locks, atomic storage, record/output bounds, filters, decisions, hints and collection unchanged. Report never persists selection or evaluation, migrates state, serves hints, invokes a provider/model or grants any gate.
- Extend actual consumer-visible CLI tests and the existing fresh/update helper, not copies/wording/wiring tests; preserve all mandatory validation and old behavior.
- Use serial parent-direct under adopted necessity-1, inherit accepted482 and the canonical reviewer registry, keep source478 originals/findings/refusal/unknown history; parent owns authoring, implementation, actual review admission, validation, acceptance, archive and managed publication.
- The user additionally directs autonomous reassessment and next-goal execution after each completed unit. Preserve this standing development objective without inferring new external effects, account/payment changes, adoption, original-operation retry or relaxed requirements.

## Tasks

- [x] Implement the mirrored optional report evaluator with exact selection, head, CI outcome and inactive/advisory boundaries.
- [x] Add consumer-visible state/selection/outcome/history regressions and extend actual fresh/update installed consumers without weakening existing checks.
- [x] After actual CLI proof, mirror the specification and document the feature and remaining limitations in the changelog.
- [x] Obtain genuine exact-target independent review and all unchanged focused/full witnesses, then commit and accept only the reviewed product.
- [x] Complete/archive and managed-publish the exact task, then reassess Issues and start the next reachable authorized unit while preserving all stops.

## Validation Notes

- The current owner explicitly authorizes continued Issue development and autonomous next-goal selection after each completed unit. Source originals, full audit and semantic contract remain outside numbered plans.
- Parent verified existing prospective candidate admission/source identity and staged-model-authentication gaps. No thin wrapper, evaluation fixture, new scope ID or alternative backend is treated as a supported isolated PR repair path; the whole repair requirement remains unmet.
- One Orca PR scope returned source-grounded advisory evidence and settled succeeded. An independent dependency-inspection scope had a real detailed-message hook refusal, settled failed without retry and was released. No helper edited tracked files or ran validation.
- Actual root/generated-layout baseline proves absence of the new evaluator and unchanged bytes/inode. It is feasibility evidence only; actual installed consumers and final-target validation remain required.
- Tier1: exactly one acceptance item, unchanged advisory boundary, state schema, validation and external authority. Unknown actual branch requirements, provider identity, freshness and operating conditions remain explicit.
- Authoring-only unchanged mandatory lint and smoke both exited0 in this exact task checkout through uv run --locked. Plan and index were staged together before capture. External authoring-01.json (sha256:ecc5e341b034ac80b667fa8cbabebe55bc8d9c138926d895129e8e87c9862ba3) binds actual statuses/output digests to original authoring input sha256:4d06d1005ef077db2a27cfd47eb30221c6324ab1a645a10ccdf80ceb094fa762; per-command endpoints remain in the local capture output.
- Existing source/generated registrations and the actual Copier update caller were checked directly; all six paths use the existing installed-consumer helper. No additional wrapper, inventory or shell edit is presently necessary. Unknown runtime correspondence remains a consumer-validation obligation. No product edit, product review or product validation ran before plan publication.
- Parent accepted product b6473f916071af7ec3f392e4eac7dea6522a2efa, containing only the six reviewed paths, at target sha256:eec32dca7e9ff22c841dcb1a7e917bafaae123ddfe7e643ed5ab8ca0c060e8a8. Its genuine native independent review returned REVIEW-VERDICT: none; actual receipt/manifest/turn-zero and unique admission were verified through the inherited canonical reviewer registry. No profile or provider-resolved-model claim follows.
- Actual root/generated CLI smoke covered successful and pending requirement sets, coherent new-head acquisition, stale expected-head refusal, ambiguous duplicate contexts and closed PRs. Every report preserved saved bytes/inode and no-authority flags; old decisions remained historical and new targets unclassified.
- The intake diagnostic passed48 tests. Formal python3 tests/test-validation-tools.py passed652 tests, and tests/copier-update.sh --require-copier passed real fresh plus earliest-supported, oldest-supported and latest-stable update consumers, including schema1 preservation and initialized-after-update cases. Both unchanged mandatory product commands exited0 in this task checkout through uv run --locked.
- Parent-owned external execution issue23-required-ci-483-20261023 retains focused-01.json (sha256:c293e5762d5d490ddc04d941f5c2adc95aac1bcd339e835e7059317a905f9a26) and authoritative-01.json (sha256:4bff1fb9fbe7a6eb71c283298930d15ed7efa5e1a45588f4f8f36d9f2b228446), bound to genesis and exact target. The committed-acceptance event and completion gate passed; no diagnostic or old result replaced a declared witness.
- The PR scope and native-runtime scope settled succeeded; the dependency-inspection scope settled failed after a real prelaunch status-message hook refusal. All three tracked write scopes were empty and each terminal was normally released. A reviewed local feedback draft retains that observed obstacle with unknown cause/template attribution; no tracked feedback record, workaround or rejected-message resend was made.
- Retain source478 originals/candidate/High/Medium/refusal and unknown history. Actual CI requirements/app identity, remote freshness, semantic judgment, credential-isolated prospective PR repair admission, single-writer/publication/latest-CI/response/recovery, deployment and comparison conditions remain separate unmet obligations; this local evaluator grants none of them.
- Final lifecycle edits are provisional until archive-context validation and managed local publication succeed and retire the exact task worktree/temporary branch. The continuing owner directive survives this feature's completion: checked feature bytes alone are not evidence that the next goal has begun; the parent must actually reassess current Issues and start the next reachable unit after publication, without reopening this accepted plan or any retained stop.
