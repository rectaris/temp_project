# Remove the obsolete skill UI wording pin from root smoke

status: checked
primary_invariant: Full generated-workflow smoke preserves behavioral and safety checks without making success depend on incidental skill UI wording; source460 requirements and declared validation authority remain unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Source460 authoritative tests/smoke.sh exited1 at target693f3c16; lint passed0. Real current TypeScript rendering plus unchanged smoke lines1791-1804 reproduced only the final obsolete worker-display grep failure, with source state/journal/plan/index/script unchanged.","kind":"reproduced_defect"}
  - {"evidence":"The installed schema8 controller recorded diagnosis_required first, admitted fresh finite-file independent confirmation of the exact operation/status/primary invariant, then recorded one bounded independent repair_required classification. Source candidate/index/failure and all consumption remain preserved.","kind":"existing_mechanism"}
  - {"evidence":"Independent diagnosis identifies only tests/smoke.sh:1804, an incidental display-text pin contradicted by approved necessity-1 parent-direct UI. Removing only that line without re-pinning wording preserves neighboring real checks, complete declared commands and all source acceptance/safety/authority boundaries.","kind":"bounded_prototype"}
completion_conditions:
  - The root smoke harness passes existing changed-file and shell-syntax checks, with no new runner, schema, script entrypoint, dependency or execution authority.
  - Existing root-policy predicates and source-plan requirement/acceptance/validation declarations stay valid; no safety, external permission or controller-adoption policy changes.
  - Existing root/generated registrations, counterparts and project-owned protection remain aligned; the root-only test correction introduces no installable template product change.
completion_witness_map:
  - {"condition_sha256":"sha256:d554f3972135887a3203482a9d458c3af3b24863012637862cc0770e109e0788","witness":"python3 scripts/validate-changes.py --all"}
  - {"condition_sha256":"sha256:907f9dd2eda40a87d1f4d62f143f49701e306c8f9dd62586070c0847b993b4e5","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:415edec1af3e07a917ba4131e09faeaef00cabd12cd54191f292935b4f8e2583","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - tests/smoke.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/active/460-connect-skills-to-adopted-current-work.md
  - tests/prepare-smoke-source.py
  - tests/fixtures/typescript.answers.yml
  - tests/lib-copier.sh
  - template/.project-agent-workflow/skills/sequential-plan-orchestrator/agents/openai.yaml
  - .codex/skills/sequential-plan-orchestrator/agents/openai.yaml
  - scripts/project_workflow/repair_validation.py
  - scripts/plan-execution-state.py
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 scripts/validate-changes.py --all
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Generated workflow smoke no longer rejects an admitted effective-policy UI merely because obsolete worker display text is absent; real behavioral/security checks and source460 requirements, safety and complete validation authority stay intact, without a replacement wording pin.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:136a8328c23cb0ea5060eec98ab1e17fee652d9e6388cfc038f471fb551bab76","authoritative_only_reason":"A deleted display predicate has no runtime entrypoint; re-pinning text repeats the defect. Bounded reproduction is diagnosis only. Full generated workflow smoke is the earliest honest functional witness, with independent review.","stage":"authoritative","witness":"tests/smoke.sh"}
checked_summary_ja: 既存smokeの旧worker表示文言固定を除く

## Decisions

- Tier2/high-risk parent-direct because the correction reaches the mandatory validation harness. Delegate no writes; require real independent exact-target review and every unchanged declared suite. This tier does not change source460 validation authority or security boundaries.
- Delete only the obsolete worker-display literal predicate at the diagnosed source line. Never restore the old wording in current UI, re-pin the test to new wording, remove real behavior/security coverage, or accept the source product from this repair alone.
- Keep source460 candidate693f3c16, original index, state/journal, actual failed operation/status, both diagnoses and input-scope limitation, observed counts and unknown history preserved. The current stopped ledger is never reopened or corrected.
- Publish this separate prerequisite with source460 deferred and otherwise unchanged. After independent acceptance and unique checked archival, rebind that same repair archive and use the installed fresh checked-repair-resume; no restructuring, requirement split, old-run reset or new approval is inferred.
- Exercise the saved Issue32 candidate only in an isolated source/consumer fixture to demonstrate the corrected smoke with the actual new UI, without applying or accepting that feature in this repair worktree. Keep source and repair validation reports distinct.
- The root-only smoke harness has no generated test counterpart. Keep CHANGELOG current; change no managed skill/UI/code, inventory, registry, provider/model, credential, payment, remote publication or reserved control adoption.

## Tasks

- [x] Remove only the independently diagnosed obsolete UI display-wording assertion and document the bounded validation-harness correction.
- [x] Exercise actual generated consumer smoke with the preserved Issue32 candidate only in an isolated fixture; retain all real neighboring and mandatory checks, with no installed-source repair or replacement wording tests.
- [x] Obtain genuine exact-target independent review and every declared focused/mandatory validation, then commit and record this repair product acceptance; ordinary archive/publication and source fresh resumption remain separate required gates.

## Validation Notes

- Source460 failure evente315fe3690d9baecb886e54594e093a3198e25b31ae661aa3eb1cf84f3310b20 and bounded reproduction5ee8aac2eb4dc98b7031940c3ea53c6c5a70eeb489585860b9f3cdfc8cd43455 remain retained outside the plan. Source body/scope/acceptance and authoritative command sequence are not revised.
- Exact source state, saved patch and raw index are private parent custody under the existing issue32-current-work-skills-460-20261017 execution directory; the original plan worktree remains retained. No original failure is relabeled as current success.
- Accepted native Markdown/UI admissionf28a272 and the current owner instruction cover legitimate tasks in this directive with unchanged explicit-selection/exclusion rules; no repeated permission request or new information class is needed.
- The full decision audit and independent diagnosis analysis stay outside numbered plans. This repair is directly required for32, not an autonomy foundation or another feature-count unit. No external write is authorized.
- 2026-10-17: Exact repair product `f7ef39b65ea359c51234d2fcd4f8fb2cd2f68df7` was committed and accepted through the existing schema8 controller at target `e0dcdbeabae3249250ad7211beb968e81a61dc2ac28bf07dda21a64542f8f522`. Only the one obsolete smoke predicate and CHANGELOG changed.
- Genuine fresh native review `issue32-repair461-review-v1` inspected only finite admitted source, observed 23 tools and returned `REVIEW-VERDICT: none`. Runtime turn zero, exact packet, actual transcript/hook digests and unique reviewer admission were verified in the unchanged canonical registry. Named-profile and provider-resolved-model execution remain unproven.
- All three declared focused commands and both unchanged mandatory commands passed in this task's own locked environment with `TMPDIR=/var/tmp`. Actual full consumer smoke using the preserved future Issue32 data also passed 0; it is separate supplementary evidence, never a relabeled source or repair authoritative capture.
- The first disposable source had inherited hook mode0775 rather than actual task0755 with identical bytes; the refusal was retained and only a new fixture's creation umask was corrected before cloning. No product guard or installed source was changed. Optional mechanical before-evidence lookup remained unavailable; no historical binding was invented.
- Original source460 state/journal and candidate/index custody remain unchanged and stopped. This repair acceptance alone neither accepts source460 nor reopens it; uniquely checked repair publication and the formal fresh source transition remain required.
- Evidence is local under `.agent-artifacts/issue32-smoke-repair/`, `.agent-logs/issue32-repair461-review-v1/` and `.agent-logs/issue32-validation/`. A reusable fixture-mode lesson was prepared only as a local template-feedback draft with unknown revision/attribution; no tracked feedback record or external write was made.
