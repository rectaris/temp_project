# Evaluate explicit App-specific check requirements against retained CI observations

status: checked
primary_invariant: Explicit App-specific check selection never treats another or unknown producer as unique success, preserves legacy state and name-only evaluation, and remains a nonmutating saved-observation report without CI freshness or action authority.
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
  - {"evidence":"Actual root reconcile accepts two same-name checks from different App IDs but drops both app fields; report returns ambiguous and rejects --required-check-app with exit1. Retained bytes stay unchanged by both reports. This is a missing local capability, not claimed production failure.","kind":"reproduced_defect"}
  - {"evidence":"normalize_ci retains allowlisted exact-head rows and validate_state compares their normalized form. Optional app metadata can preserve legacy absent fields. _evaluate_required_ci already derives bounded caller-selected outcomes; report has no state replacement or provider call.","kind":"existing_mechanism"}
  - {"evidence":"Existing required-CI behavioral tests and _installed_refresh_case cover actual root/generated and fresh/supported Copier update consumers; extend these in the existing six-path scope, without wrapper, inventory, controller or validation changes.","kind":"existing_mechanism"}
completion_conditions:
  - Report accepts repeatable --required-check-app APP_ID:NAME with an expected retained head, preserves case-sensitive names including colons, rejects malformed/repeated selections, and leaves existing name-only results and legacy app-absent state readable and unchanged.
  - Only one observed matching App/name check with a known successful result and no unresolved same-name producer may satisfy that requirement; known other Apps are excluded, unknown producer rows stay unknown, duplicate matching App rows remain ambiguous and all original outcome/inactive rules remain.
  - Root, generated-layout and actual fresh/supported updated installed commands retain optional positive App IDs, refuse malformed known metadata without state replacement and derive equivalent advisory reports without provider/model calls, schema migration, hint serving, rerun selection or execution/acceptance effects.
completion_witness_map:
  - {"condition_sha256":"sha256:1dcc38235deb26249c1d71fb462cdc42ca6a467010e4986b62fd36abbe4c1e37","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:d9f9b147215f950dd8faa75ee9f93049a59952f32f69eb6cc6d86339b24b3af5","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:72e94a403759d7974336bd281b952f26dfe75b8dcec23299129ea0b89fb084a4","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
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
  - docs/plan/checked/2026/10/16-31/486-authenticate-notifications-before-retained-pr-refresh.md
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
  - Root and actual fresh/updated installed report commands evaluate caller-declared App-specific check requirements at the exact retained head without promoting unknown/other producers or duplicate reruns, preserving legacy state, name-only outcomes, history, nonmutation and no-authority boundaries; real producer authentication, CI freshness and whole Issue23 remain unclaimed.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:7a23a05c38161edeb971fe8da396e0526c3e62115d0c20c0814e16efce5bdce6","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Publish checked authoring before implementation; admit one parent-direct run with accepted486 ancestry and canonical reviewer registry. No stopped-source resumption or controller adoption.
  - Implementation acceptance, local publication, Issue evidence synchronization and remote code publication are distinct. Current task includes no remote code push or deployment.
checked_summary_ja: 保存済みCIの必須checkをGitHub App IDで限定して照合する

## Decisions

- Tier1 with one acceptance item: unchanged saved-observation/advisory, validation and external-effect authority. Use serial parent-direct necessity-1 after checked authoring publication, inheriting accepted486 and the existing canonical reviewer registry.
- --required-check-app: The report argument carrying APP_ID:NAME for a caller-declared producer-specific check requirement at the exact retained head. Select one positive GitHub App identifier and exact case-sensitive check name; split only the first colon and reject malformed IDs, empty/unsafe names and duplicate App/name pairs.
- Preserve optional app as only its positive id or explicit null when supplied; do not add absent fields to old rows. App payload and extra metadata remain inert allowlisted input, not authenticated identity or a new authority source.
- Preserve the existing --required-check and --required-status behavior. Name-only and App-specific requirements may coexist, as may different Apps for the same check name. Unknown same-name producer rows prevent an App-specific unique-success result; multiple known matching rows remain ambiguous. Never infer latest rerun from IDs or list order.
- Extend existing actual CLI regressions and installed fresh/update helper in place. Keep existing wrappers, inventory, schema1/2, collection locking, bounded serialization, decisions, refresh hints and all mandatory validation unchanged.
- After actual smoke proof, mirror specification and changelog. Parent independently reviews helper evidence, admits actual native exact-target review, runs every focused/full command in this task environment and accepts/commits only the reviewed in-scope product.
- Owner request authorizes evidence-backed Issue checkbox/closure and autonomous next-goal development, not code push, PR, merge, release, deployment, payment, account/configuration change or controller adoption. Preserve source478 originals, candidate, High/Medium findings, unidentified cyber_policy refusal and unknown effects without retry or substitution.
- Issue23 branch requirements, authenticated producer identity, rerun freshness, automatic delivery, semantic repair, single writer, publication/CI/reply/recovery and actual deployment remain unfinished. Add only evidence-supported feature subchecks; never mark the compound whole criteria complete.

## Tasks

- [x] Implement mirrored optional App retention and explicit App-specific report selection, retaining unknown and legacy behavior.
- [x] Extend consumer-visible root/generated and actual installed fresh/update checks for producer, ambiguity, malformed metadata and nonmutation boundaries.
- [x] Exercise actual CLI normal and counterexamples; then mirror the specification and changelog.
- [x] Obtain genuine exact-target independent review and every unchanged focused/full witness before product commit and acceptance.
- [x] Complete/archive, normally managed-publish and retire the exact task; update supported Issue checkboxes and select/start the next reachable authorized work.

## Validation Notes

- Actual maintained state restored accepted486, select_next_authorized_requirement and no current hold; retained478 remains separately non-runnable with High/Medium, unidentified refusal and unknown history.
- Main selected this bounded feature after actual baseline CLI evidence and read-only Orca advisory source inspection. Named native profile invocation was unavailable through Orca; generic transport evidence is not formal review. Nested helper creation hit depth2/max1 with effectsApplied:false and was not retried or rerouted.
- Full decision audit is in the parent conversation; advisory API referent contract and original authoring input remain local. No implementation starts from provisional plan bytes.
- Checked authoring was published as d3a4e20280ca7ab245671aabe377923c17499b68 after both unchanged authoring commands passed in the direct task's own locked environment; the exact plan and index were staged before the tracked-file fixture ran. The manager confirmed direct-task checkout and branch removal before product preparation.
- Fresh prospective execution issue23-app-check-490-20261025 inherited accepted486, necessity-1 and the existing canonical reviewer registry. Its actual stock route and execution admission passed before product edits. An initial caller-selected default account-home argument was rejected before any dispatch claim; only the original configured account was then used, with no account/provider switch.
- Actual root CLI before/after evidence demonstrates legacy app-absent unknowns, one selected App success alongside another App's failure, missing known producer, successful matching row plus unknown producer remaining unknown, and same-App duplicate reruns remaining ambiguous. Every report kept state bytes/inode and advisory/no-authority fields.
- The changed-path diagnostic ran55 PR intake tests successfully. Genuine native exact-target review then observed29 source-only commands with exit0 and returned REVIEW-VERDICT: none with0 inherited turns; Main inspected its original output and canonically admitted the unique receipt. Named-profile and provider-resolved-model execution remain unobserved.
- Both focused declarations passed unchanged through this task's own locked environment: python3 tests/test-validation-tools.py ran664 tests, and tests/copier-update.sh --require-copier exercised real fresh and supported updated installed consumers, including the new known/unknown-App cases and existing project-owned preservation.
- Both authoritative declarations passed unchanged in the same environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Main verified output bytes and every capture's exact genesis643d3d6d83c247bb4664d95e95b969cd47e015ced48b048e1af5ddca0e57c26f and target7a674833da8ef66797e9f66511b295ce00c75f456bae88ac106102c470d9412f before admission; no diagnostic or older capture substituted for a declared witness.
- Main accepted only reviewed product commit b7f61861d39d8d2e5ee7ba1f22b0cb7873b531e8, containing exactly the six declared paths. Canonical implementation_accepted and the completion operation check passed after that actual commit.
- Parent-owned execution, original review/route proof, baseline/after smoke, targeted results and focused/full output captures remain outside checkouts under the issue23-app-check-490-20261025 execution directory; task-local native manifests/transcripts/hooks are retained for managed relocation. Parent full-turn transcript and hook sources were not ingested.
- Orca source/effect and evaluation-feasibility roles were read-only, returned bounded evidence and were normally released with closed_agent_terminal. A further causal-evidence role settled failed with its exact Issue mapping incomplete; Main retained that outcome, completed only the bounded source484 mapping from original source evidence and released its terminal, without treating advisory evidence as formal review.
- Actual existing agent-eval resolve confirmed eight balanced matrix rows without a model run, and the original compound Issue15 resource/cache/order condition was preserved while its already accepted balanced-rotation subcheck was published and read back. Resource-control prototypes remain separate unimplemented feasibility, not proof of Issue15 completion.
- The next independently scoped product objective is the source484 governing-catalog correspondence omission: original scope extraction was used but suggested no catalog, independent diagnosis confirmed stale governing digests outside scope, and checked488 separately accepted the correction. Main reproduced absent catalog candidates and prepared an unnumbered six-path Tier1 authoring draft; no new plan or product execution was admitted before this task's publication.
- Whole Issue23 live producer authentication, required-CI configuration, rerun freshness, delivery/repair/publication/reply/recovery and deployment remain incomplete. Source478 original refusal, candidate, High/Medium findings, cumulative observations and unknown effects stay retained and non-runnable; no code push, PR, release, model/provider/account or controller-adoption change occurred.
- Final lifecycle checkbox edits are provisional transaction preparation, not publication or post-publication success evidence. Normal completion/finalization, final lifecycle-context checks and the manager must still publish the exact accepted tip and remove this task checkout/branch; Main must then update supported Issue23 checks and actually begin the next reachable objective before reporting those outcomes.
