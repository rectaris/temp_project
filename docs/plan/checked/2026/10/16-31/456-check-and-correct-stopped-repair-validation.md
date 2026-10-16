# Check repair validation before recording and preserve stopped classification corrections

status: checked
primary_invariant: Repair-validation declarations must be authorable before recording; a correction binds and preserves the exact stopped failure, diagnosis, classification and candidate without changing requirements, validation authority or stopped-run acceptance.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Plan454 Validation Notes119-124 retain the confirmed diagnostic selector/authoritative grammar contradiction and stopped repair_required source; this is preserved observed evidence, not a repeated failure run or count exhaustion.","kind":"reproduced_defect"}
  - {"evidence":"plan_authoring.validate_command_syntax uses plan_validation_commands.parse_validation_commands. Enforce this same parser only before new classification effects, leaving historical reducer replay unchanged.","kind":"existing_mechanism"}
  - {"evidence":"The existing controller supplies private owned single-link reads, canonical event digests, source/pointer locks, exclusive atomic record creation, retained registry and source-context checks, and independently accepted checked-repair transitions.","kind":"existing_mechanism"}
  - {"evidence":"Actual root authoring check accepted copier-check/lint/smoke as authoritative with the retained selector focused. Generated check rejected root-only copier-check, then accepted its own git-diff grammar with that focused selector. Both accepted checks left all synthetic repository files unchanged; use each layout's parser.","kind":"bounded_prototype"}
  - {"evidence":"Two real linked disposable checkouts separated retained staged product from newer control installation. Capturing the original scoped Git diff from the installed checkout preserved the source index; immutable patch bytes stayed bound after later synthetic source edits. Installation diff was not the frozen target.","kind":"bounded_prototype"}
  - {"evidence":"Owner-authorized Issue39 policy cef4239ce0b80e280eb916f6cef3ffaddf829951 permits this dedicated parent-owned first implementation, independent exact-target assessment and unchanged mandatory checks, without replacing454 pointer or ledger or adopting candidate control.","kind":"existing_mechanism"}
  - {"evidence":"Generated authoring excludes primary_invariant while prospective init requires its explicit published declaration. The paired existing authoring library can validate an optional explicit value and render it only when supplied, preserving absent-field bytes and all command grammar.","kind":"existing_mechanism"}
  - {"evidence":"On the already planned optional generated primary_invariant API, controller379 and alignment pass; validation-tools505 has one obsolete holdout rejection. Preserve the unchanged input and old frozen expectation in Git/task evidence, migrate only this explicit prior-planned contract, and change no checker or command.","kind":"reproduced_defect"}
completion_conditions:
  - New repair classifications use the same authoritative command parser as checked authoring before any event reservation, journal/projection/pointer mutation; diagnostic selectors refuse and valid lists remain admissible, without retrospectively rejecting historical records.
  - The existing CLI records one private immutable correction bound to the exact stopped source, failure, confirmed diagnosis, classification, target, policy and registry; stale/foreign sources, unsafe custody, duplicate/conflicting records and changed protected boundaries refuse without source mutation.
  - Correction creation runs current adopted control separately from the original candidate checkout, verifies that checkout's same common Git identity and live exact source-task custody, and captures its exact retained patch without changing its index/files; later historical verification uses that immutable captured patch, not later source edits.
  - Actual CLI and checked authoring admit the exact corrected separate repair with preserved focused diagnostics and valid authoritative commands; checked-repair and fresh-source transitions retain the original stopped bytes, findings, cumulative observations and unknowns, never reopening the old run.
  - The corrected declaration composes with the unchanged checked-authoring grammar and lifecycle consumers; the correction neither relaxes authoritative command admission nor supplies product acceptance, independent review, operational adoption or external-effect authority.
  - The bounded shared helper and thin controller dispatch, adopted dependency closure, root/generated policy and orchestration references and complete source/update registrations remain aligned through existing checks.
  - Existing root/generated checked authoring retains its command-grammar, input-digest and coverage rejection behavior on uncorrected inputs; root-only commands do not become generated commands and no command allowlist is relaxed.
  - Real generated/update consumers receive the corrected CLI/helper path and preserve project-owned product, policy, configuration, history and validation. No root owner authorization or operational adoption is inherited by a generated project.
completion_witness_map:
  - {"condition_sha256":"sha256:cd913429eb8fc119a4afc7b4b5633c27a25941036069f271faf5b6eb8edefdd8","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:a9e1425790b084d1b59a2bcbe5d49ba0e773cde591aa2433c2784cbf9606b334","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:f81fc0e1ead63bba5b29e3133252bfbce95f619f200d57ca032768adc46af747","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:835ce3b5b97a6f1c1a5a1b6b9b8359da9553b1ca7340ee2a84b5d15337da7bb1","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:6c0e08b853b6576f835ce7eea0a273e38a73116cd07ef5ac2f8b2a415381b345","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:db1ff787b4da4bea9aec35164f843583c187d2985405a898a36dab836eba612f","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:1778945da49d74482b4d075ef5948ba2b39df3517c6b4ce129852a91ce62fcf3","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:79db34fb3d753821c535bcb765a41811966bf7b52d5f7ac4fe6a22d5da59b8b3","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - scripts/project_workflow/repair_validation.py
  - template/.project-agent-workflow/scripts/repair_validation.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - tests/fixtures/plan-authoring/holdout.json
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/plan_validation_commands.py
  - scripts/project_workflow/worktree_guard.py
  - docs/plan/active/454-prepare-current-native-review-inputs.md
  - references/validation.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - python3 scripts/check-copier-template.py
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - An operator cannot record a repair validation list that existing authoritative plan authoring rejects; normal lists pass both boundaries, diagnostic selectors stay focused, and refusal leaves classification, stopped history and counters unchanged.
  - An operator can use the existing CLI to traceably correct a Plan454-shaped erroneous validation declaration while retaining every original stopped record, candidate and unresolved finding, create the exact separate repair through real authoring, and require independently accepted repair and a permitted fresh source execution; foreign, stale, unsafe or authority-changing attempts refuse.
  - Root, generated and actual installed/update consumers expose one bounded reusable path with preserved legacy verification and all existing safety, independent review, validation and publication boundaries; offline correction fixtures, local acceptance and later owner operational adoption remain distinct.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:db0b7c9dd3d8a190a9ea4eb062ef773b3e25d4ddb3a789dc2e11d6207c71c793","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:754158f2d511f3bb3aa460fdc06876726a54d85095f6afe74de6e79f884bf815","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:bed2d8574596a717ed6906aff6970bc71af252aeb6f391bf62de26da30439c66","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 修復検証の記録前照合と停止履歴を保持する訂正を実装する

## Decisions

- Use only the separately owner-authorized Issue39 parent-owned implementation/acceptance procedure published in cef4239. Preserve the current454 pointer, frozen candidate and raw stopped execution; initialize no substitute schema8 execution or reviewer registry for this implementation.
- Check new authoritative repair declarations with the existing published command parser before effects; preserve historical parsing and replay, including the erroneous retained classification.
- Reuse the existing canonical event-shaped evidence and private exclusive-record writer for one source-bound immutable correction beside the original execution. Retain old projection/journal/event bytes; this is no second generic ledger, receipt, pointer or review framework.
- Run correction creation from the separately adopted current checkout with an explicit registered source worktree. Verify the exact shared common Git identity and existing source plan-task live custody through the current adopted guard; derive the frozen candidate from that source checkout, never the installation diff or a supplied digest alone.
- Retain the derived exact patch as existing private patch evidence beside the canonical immutable correction record, outside the source journal identity directory. Publish patch evidence first and the exclusive correction record last; an orphan patch grants no authority and only identical same-source recovery may finish it. Later consumers reverify the record, original state/journal and patch digests, not mutable later source files.
- Verify historical policy from its exact published original and current policy/closure independently. Before correction exists, changed-adoption access is stopped-history inspection and correction eligibility only; the explicit corrected-repair bridge must be reverified at every retained traversal, accepted-history lookup, checked repair/source resumption and current-work restoration. Reject active-old authority or a missing/replaced correction.
- Limit correction to mechanically recognized misplaced diagnostic selectors: an existing tracked canonical tests/test-*.py and narrow Class.test_method, without shell material or extra arguments. Use each layout's own parser, preserve valid authoritative commands ordered and require removed diagnostics focused; refuse arbitrary replacement or changed boundaries/effects.
- Bind the correction into the existing independent_repair transition and retained-policy proof. A changed adopted controller cannot silently become the old policy: preserve original policy bytes/owner/safety and allow only the explicit corrected-repair bridge under separate current owner adoption.
- Put deterministic checking and correction-record construction in the bounded paired repair_validation module, load it only after adopted closure verification, and keep existing controller integration thin. Reuse actual authoring, custody, registry, state and checked-repair consumers.
- Connect the existing explicit prospective invariant through optional generated primary_invariant input and conditional rendering in the paired shared authoring library. Preserve absent-field output, existing invariant admission and authoritative command grammar; never append an unrendered invariant to claim authoring composition.
- Migrate only holdout-wrong-profile-field from the obsolete generated-primary_invariant rejection to current explicit acceptance. Keep its case ID/input, all other cases and observed_outcomes; narrowly name the published eb231e2 API change in its note/purpose and preserve original frozen rejection and failed run, never claiming retroactive holdout success.
- Keep candidate controller execution confined to explicit offline fixtures until exact independent acceptance and later owner adoption. Existing SDK review is advisory source assessment with real provenance; claim no native profile, runtime receipt, provider identity or historical acceptance that is not observed.

## Tasks

- [x] Bind the published policy authorization, exact source and17-path scope, unchanged requirements/safety, original454 state/journal/pointer/registry/candidate digests and actual review/validation evidence before implementation effects; create no replacement execution ledger.
- [x] Implement the shared authoritative precheck and thin new-classification integration without changing historical reducer replay or command allowlists.
- [x] Implement the existing-CLI source-bound immutable validation-correction record using existing custody, source/pointer locks, secure readers and exclusive publication; retain diagnostic and authoritative roles and every protected boundary.
- [x] Express the existing prospective primary invariant in generated checked authoring through explicit optional input and conditional rendering; keep root behavior, absent-field generated bytes and command admission unchanged. Align the existing holdout expectation with that already-published explicit API without changing its input, other cases, prior observed outcomes or checker.
- [x] Connect exact correction consumption to real checked authoring, separate-repair initialization, accepted checked-repair resumption and retained-policy/history verification; keep original stopped source and unknown consumption unchanged.
- [x] Exercise actual root/generated entrypoints and authoring in offline normal/refusal fixtures with separate frozen-source and newer-installation checkouts, including stale target/source/policy, unsafe ownership, duplicates/conflicts, changed authority, partial patch publication and original-byte preservation through checked repair and fresh source admission.
- [x] Register the helper and complete changed installed consumers in existing source/update inventories. Reuse bounded controller cases on the actual updated generated scripts directory from tests/copier-update.sh, not source-marker checks alone; align root/generated guidance and document proved behavior in the changelog.
- [x] Obtain independent exact-final-target clearing review, run every focused and unchanged mandatory command in this task's own locked environment, accept and commit only that product, then complete/archive and managed-publish it with task-worktree/branch removal. Keep operational adoption and all remote effects separate.

## Validation Notes

- Current owner selected verbatim '#39限定の手順改訂を認可' after the complete bounded proposal preserved in the policy task's relocated local evidence. Provider message identity is not_observed. This is explicit named-procedure authority, not a reused initial controller exception or a general stop bypass.
- Policy-only commit cef4239 has two independent exact-target SDK policy assessments with no High/Medium findings and passing own locked lint/smoke. Its initial failed lint cycle and independently diagnosed synthetic fixture /tmp device assumption remain retained separately.
- Use process-local TMPDIR=/var/tmp for validation: default /tmp is on device39 while / and /var/tmp are on device66311. Unchanged ParentAuthorityTest43 cases and complete policy lint/smoke passed with the supported scratch setting; no test, validator, mount or host policy was modified.
- Plan454 remains deferred/repair_required with candidate15 paths, unresolved Medium, failed focused capture, confirmed diagnosis, erroneous classification and unknown historical consumption. Unpublished455 is not an admitted repair and is not promoted by this plan.
- No code push, PR publication, merge, release, payment, credential change, operational adoption or real454 correction is authorized here. Read the complete v1.4.5 migration guardian rule before any declared real update fixture.
- Decision audit and concrete correction-record referents remain unnumbered local evidence. This implementation plan owns the complete Issue39 behavior, not a feasibility, candidate-preservation, investigation or review-budget-reset task.
- The owner clarified that working decisions belong to the parent. Preserve the same456 requirement, eight completion conditions, three acceptance items and all validation commands; add only the two shared authoring paths needed to express the existing explicit invariant. Re-render from amended input before those product writes; no new execution, ID, review reset or454 continuation.
- Focused target6726014 passed controller379 and Copier alignment, then validation-tools505 failed only the old generated-primary_invariant rejection. Same-plan checked scope adds its one contract fixture before product edits. Root/generated parser, invariant admission, all8 condition texts/digests,3 acceptance texts/digests and all commands remain unchanged; no new ID, execution, review reset,454 continuation, operational adoption or external effect.
- Parent accepted product commit 59339a8766ad2422ef2677ae433cfc43e0a17148: exact17-path binary/full-index diff sha256:336c78976efd11e3a40a9eb635946ecf313ca977ea029bbc6e68d02b505a62ed against published plan base c21f0dc7310034cbd24368856ef54b255b5cd8af. Working and staged bytes were proven identical before the passing mandatory run.
- All declared focused commands passed in order in this task's own locked environment with TMPDIR=/var/tmp: python3 tests/test-plan-execution-state.py (379 tests), python3 scripts/check-copier-template.py, python3 tests/test-validation-tools.py (505 tests), tests/copier-update.sh --require-copier. Root/generated and actual updated installed CLI cases completed correction, real checked authoring, independently reviewed/validated/accepted archived repair and fresh accepted source while retaining original stopped evidence.
- Both unchanged mandatory commands passed on that exact target: scripts/lint-project-workflow.sh exit0, outputsha256:58e7cf38c72256ba0277d65b756a42ff901373fc2301d23559b197957127181c; tests/smoke.sh exit0, outputsha256:906ace095aa77280118a99ba058c03801abf3f2fbdfe31f8c355d9389067cfe2.
- FinalCorrectionCustodyReview and FinalCorrectionConsumerReview supplied independent read-only SDK source assessments with empty write scopes. Applicable final336c789 assessment has no High/Medium; parent accepted its evidence only with actual consumer and mandatory verification. Native profile, formal runtime receipt, provider identity and OS confinement remain unobserved, as explicitly permitted and distinguished by the named Issue39 first-implementation procedure.
- Parent evidence retains every failed target/command/status/output, actual post-failure diagnosis, ordinary in-scope correction and subsequent result. This includes the fixture NameError, prior-planned invariant API holdout migration, actual installed routing and bytecode fixture defects, and stale staged helper failure. The mandatory staged-byte failure was recorded diagnosis_required before independently confirmed cause and synchronization of the already-reviewed17 paths; no working product or validator was weakened.
- Original454 state, journal, leaf, canonical pointer, reviewer registry, index and original15-path patch still match their initial bindings; original raw file hashes/modes/sizes also match custody evidence. Its correction sidecars are absent. Later original findings, confirmed diagnosis, unknown consumption and unpublished455 remain preserved, not accepted or resumed.
- Same456 scope amendments eb231e2 and c21f0dc were independently assessed, validated in their own locked worktrees and managed-published before additional product paths were edited. The unchanged holdout input now validates only the current explicit API contract; old frozen rejection and failed execution remain retained, not retroactive success.
- Actual local evidence is .agent-artifacts/issue39/implementation-evidence.md and .agent-logs/issue39, relocated by managed publication. Actual revived replies are retained from maintained helper histories; stale agent-output endpoint copies remain explicitly labeled rather than used as newer reviews. External parent transcript/hook sources remain not_observed. A reusable template-improvement draft was prepared locally through the existing tool with template revision and attribution unknown; no feedback record or external issue was persisted.
- This checked lifecycle records local product acceptance only. Exact owner selection of controller version59339a8 and application scope remains required before operational adoption or real454 correction. No push, PR, merge, release, payment, credential change or old-run reopening occurred.
