# Admit one explicitly pinned accepted public base in serial task history

status: checked
primary_invariant: Only an explicitly parent-accepted same-origin tracked base can extend serial task history, every other parent and stale or changed pin still refuses before effects, default controls and ownership records remain unchanged, and the maintenance candidate grants no operational adoption or external authority.
task_types:
  - template_workflow
  - planning_docs
  - security
  - task_worktrees
  - external_services
review_class: A
human_design_required: no
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Owner-reported PR43 conflicts are resolved and validated as49403e6, but approved manager publish224 rejects the public sibling baseb8 under359-367. No supported API admits the source; same-tree linear projection225 still conflicts.","kind":"reproduced_defect"}
  - {"evidence":"Existing four history callers, exact_ref_tip, immutable git/ancestry readers, task locks, lease/record/journal validation and normal FF/retirement supply the bounded mechanism. Keep ownership schema and accepted_tip unadvanced for explicit-base renewal.","kind":"existing_mechanism"}
  - {"evidence":"TaskPublicationTest already exercises actual CLI with owned isolated Git/worktrees and real failure preservation. Copier run_python_source_case calls shared installed behavior for fresh/updated consumers; extend that hook and add only the missing template-manager overlay path.","kind":"existing_mechanism"}
  - {"evidence":"Adopted7501 already contains the owner-approved maintenance procedure. Complete1162regular-file accepted Git inputs were materialized/verified at manifest8afef516; its actual original manager CLI works. Use that retained controller for live custody, never the changed manager.","kind":"existing_mechanism"}
completion_conditions:
  - Actual serial manager CLI admits only a matching explicit accepted-base ref and commit, preserves default refusal and no persistent accepted_tip widening, refuses unrelated/newer/stale/malformed inputs without state loss, and completes or resumes the exact ordinary publication safely.
  - Actual fresh and supported updated installed managers exercise the same accepted-base semantics with aligned root/template delivery and project-owned files and existing validation retained.
completion_witness_map:
  - {"condition_sha256":"sha256:a640663fd7a3c9affbe58f7fdc40c3cb5af5e7e73165a786de736a32d9cdd5d9","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:d1ef07591385b7341192801a8c836a60809bc4381405dfd5984e8155949ce9cb","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - tests/validation_tools/worktrees.py
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - template/.project-agent-workflow/docs/agent/SPEC_GIT_RETIREMENT.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - scripts/project_workflow/worktree_guard.py
  - docs/agent/git-retirement.yaml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Existing manager lifecycle behavior and ownership schema remain intact while real isolated CLI cases prove matching explicit base admission, default refusal after renewal, third-parent and changed-ref rejection, strict same-pin journal replay and exact source publication/task retirement without new authority.
  - Actual new generated and supported Copier-updated commands pass the same semantic base-history scenarios and retain aligned distribution, project-owned artifacts and unchanged validation, without live use of the maintenance candidate or adoption-pin changes.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:5ca867b6094684b41ef413f2ad2c516d519f2f9af3abfc91f56fa49d3414adfd","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:93811762664b3c1122f0eba24fab23698a4c32cec86cc0d0e7567dac90e4e48f","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 公開baseを明示して作業ツリーの取込み履歴を検査できるようにした。
predecessor_plans:
  - docs/plan/checked/2026/10/16-31/511-repair-plan510-test-blank-line-whitespace.md

## Decisions

- Owner selected 管理機能の限定修正を先行, not published-history reconstruction. Bind the full proposal/approval227 and retain public413/494/refusal224 unchanged. This local prerequisite uses primarydevd0acabc; no public source ref or private remote branch is changed.
- Tier2 high-risk serial parent-direct control maintenance. No writable delegation or legacy/schema8 genesis. Source necessity-1/controller7501 and its already-published maintenance procedure remain effective; retain every actual reviewer admission, old source478 refusal, old epochs/findings and unknown consumption.
- Use paired --accepted-base-ref/--accepted-base-commit only for existing ungrouped prepare/resume/inspect/ordinary publish. Require direct full refs/remotes/origin branch, matching full commit object, actual base ancestry in candidate and shared history; reject partial/unused/malformed/symbolic/local/group/session/create/retire/retain-transition uses. Flags pin a source already accepted by the parent; they do not fetch, prove remote freshness, accept inputs or grant permission.
- Explicit mode checks every parent in start..tip against original-start descendants or ancestors of the pinned base only. Default mode retains its existing rule. Renewal retains the previous accepted_tip so neither a later default call nor the old manager silently inherits the side-history allowance. Ownership record schema/keys stay unchanged.
- Add only one strict optional accepted_base ref/commit record to the existing publication journal and its digest; keep historical8-key bytes readable unchanged. Resume requires the identical pair, not another ref sharing a SHA. Preserve pending journals on refusal, check pins under task lock before lease/journal/source mutation and immediately before ordinary publication; do not claim atomic remote freshness or same-user sandboxing.
- Reuse existing isolated TaskPublicationTest behavior and shared installed fixture pattern. Add actual success/default-refusal-after-renewal, wrong or changed pins, unsupported graph and interrupted-publication replay assertions; no wording, wiring, copies, mock echoes or new incidental-default tests. Extend existing real Copier consumer hook and its exact source overlay; keep all old tests and mandatory commands.
- Require actual CLI refusals for no-record fresh prepare, retained/transition publication, schema1/schema2 grouped or session prepare/resume, and unsupported create/retire, using single and paired new options as applicable. Snapshot source/refs/worktree/record/lease/journal/group/session state. A case must not pass only because another malformed input already rejects; prove the forbidden branch is not entered.
- Require otherwise-eligible supported CLI cases for either option alone (including default-safe history so ignored flags would wrongly succeed), a matching unused pair, and direct short/local/symbolic/non-commit-object selectors. The positive fixture must contain a parent refused by default and admitted only as a pinned-base ancestor. Each refusal preserves exact record/lease/journals/refs/source/branch/worktree state; forbidden-lifecycle errors do not substitute.
- Keep the original start <= accepted_tip <= tip checks unconditional in both modes. Require actual CLI refusal with otherwise-valid explicit pins when tip omits start or a previously advanced accepted_tip, not only rejection of a third merge parent. Snapshot record/lease/journals/refs/source/branch/worktree before refusal and prove exact preservation.
- Require actual valid pending-resume-journal cases with a stale/mismatched pin and a valid pin plus forbidden history; both must preserve journal and record bytes. Independently resume an actual historical eight-key publication payload through the CLI successfully, with exact source publication and task/branch retirement, separately from the new accepted_base replay. Do not generate the legacy fixture using the same new producer under test.
- Exercise strict new-journal corruption (unknown outer/inner keys and wrong typed values) through real CLI refusal without losing the valid transaction facts. Use a controlled real ref change after initial validation to prove the required recheck before ordinary source publication, not a timing race or a claim of atomic remote freshness. These isolate already-declared strict-journal and pre-effect selector invariants, not new authority.
- Only the already-adopted7501 immutable manager inputs authorize this task creation/resume/publication and later same-plan metadata custody. The changed manager runs only in declared offline fixtures until independently cleared and fully validated. After local acceptance it still may not operate live413 or alter delegation-policy/adoption pins without the separately reserved exact-version owner decision.
- Preserve original checked_summary_ja, manifest/conditions/maps during completion; append truthful evidence only. Normally publish exact accepted product and close this same plan through unchanged commands/retirement. Present accepted source+metadata revisions and checks for owner adoption; no push/PR/Issue write, force, dev/main merge, external trial/payment, model/provider/credential change or source478 operation is added.
- Design referents and uncertainty are sealed in the local advisory contract before new names. Corrected explicit ancestry is full start..tip; original default accepted..tip stays unchanged. Referent record-draft241/check/semantic-diff0, protected definition/hash length advisories retained after one prose pass. Full design audit remains outside active plans.
- After recorded product publication, complete/archive this same plan through unchanged commands; independently review exact final metadata and run both original mandatory suites before its normal publication and exact closing-task/branch retirement through adopted7501. Present accepted product and metadata revisions for the separately reserved owner adoption; live413, pins and all external boundaries remain held. The final checked task records only completed product acceptance/publication/implementation-task retirement, not these future terminal effects.

## Tasks

- [x] Publish this checked exact-scope implementation plan through its own normal authoring task before code changes.
- [x] Implement paired explicit source validation, bounded ancestry, nonpersistent renewal and strict same-journal replay in both manager layouts while retaining all default and serial/group/custody protections.
- [x] Exercise meaningful real CLI regressions and actual fresh/update consumers with corrected overlay, aligned routed policy and changelog; obtain exact independent clearance and all original focused/mandatory commands in this task own locked environment.
- [x] Accept only the exact independently cleared and fully validated product and record its completed normal source publication and exact implementation-task/branch retirement through adopted control; retain separately reserved owner adoption and the live413 hold.

## Validation Notes

- Actual owner selection and complete proposal are retained in external evidence pr43-worktree-history-maintenance-owner-approval227.json. Candidate494/public413 and original rejection224 are untouched. New maintenance has no authority to use itself or retry that publication.
- Private base d0acabc is current accepted local source; adopted policy necessity-1 pins7501. Full accepted-source bundle231 manifest8afef516457b9cf535604b3cac05b29fe1fa6ea5c3fea35bf29c5248398d9268 is verified and its manager CLI works. Current controller adoption and original stopped records remain unchanged.
- Read-only design verifies the actual four callers, refresh accepted_tip leak, strict existing journal shape, existing grouped membership reader and installed-consumer hook. Concrete API/record/action referents precede names; unknown final revision, runtime outcomes and adoption remain explicit.
- Do not mix inherited IPv6 origin and malformed-port risks from already-publicbaseb8 into this bounded history repair. Actual150 findings/reproduction and independent151 causal classification are retained. No controller or old candidate gains authority from their classification.
- Actual authoring review152 finds a valid Medium gap in explicit forbidden-transition regressions. Preserve that opinion and originaltargetb2c4/full244 outcomes. Expand only the already-declared test instruction for freshprepare, retainedpublication, grouped/session and unsupportedcreate/retire CLI paths with no-state-change evidence; owner requirements,8scopepaths,manifestconditions/AC/witnesses and source7501adoption remain unchanged. No implementation or published plan has started.
- Ordinary revised input check250 passes without repository writes and reports advisory next511 only. Update this same unpublished510; do not write or allocate511. Initial overlong instruction249 is rejected by the ordinary800-byte bound, then split into a separate bounded decision. Old-target244 lint and smoke both actually pass; neither is evidence for this revised target.
- Actual second authoring review153 flags the fixed151 in a forward-looking retention instruction. That was the authoring-start count, not a ceiling or deletion:152 was already retained and153 is now admitted once. Clarify only the instruction to retain every actual admission; preserve all historical numeric records and findings, same510/protected fields/scope/parent, and completed old-target252 checks. No restart or adoption.
- Ordinary same-plan input check257 passes with no writes. Completed252 lint/smoke both0 belong only to6ac9/8ba3. Fresh unchanged mandatory checks and independent clearing must bind this clarified target, with actual complete template manager/spec, changelog and full Copier consumer source supplied, not assumed.
- Actual full-context authoring review154 adds two valid uncertain-edge witness gaps: unconditional start/accepted-tip ancestry and pending-resume/old-publication compatibility. Add only explicit tests for existing promised invariants, preserving prior opinions and same510/scope/header/AC/conditions/witnesses/parent. Current258 target stays frozen until its mandatory commands settle; no implementation, restart, counter reset or adoption is claimed.
- Ordinary read-only check262 passes. Original258 target985e/6596 actual lint1379.667s and smoke142.693s both0 remain only old-target evidence. Fresh unchanged mandatory checks and independent clearing bind this strengthened target; historical outcomes and all actual reviewer admissions stay retained.
- Actual fourth source opinion155 finds that forbidden-lifecycle singleflag rows do not prove supported selector validation. Add explicit otherwise-eligible partial/unused/short/local/symbolic/noncommit cases and require a genuinely needed positive allowance. Preserve every prior opinion and same510/protected fields/scope/witnesses/parent. Clarify existing strict-journal and pre-publication recheck cases too; no new feature, successor, budget reset or adoption.
- Ordinary same-plan selector check267 passes with no writes. No265 mandatory command ran on the not-cleared263 target. Obtain independent exact source clearance first, then run both unchanged complete mandatory suites; all prior actual old-target results and unknown runtime/adoption facts remain intact.
- Original authoritative284 lint exit1, exact failed-operation35d3babe/741bdab and fresh independent diagnosis158 remain retained. Parent actual classification290 is repair_required for one native blank-at-eol invariant. The normal unaccepted private topic checkpoint cb1c5a4 preserves the exact eight-file failed product and is not feature acceptance or dev publication.
- Existing Independent Repair Prerequisite defers this same source plan and index to separately allocated511. Source primary invariant, Tier2, eight product paths, acceptance, conditions, witness maps, safety and all four original validation commands remain unchanged; only permitted status/reason/predecessor lifecycle fields and these truthful notes change. No replan contract, stopped-run reopening, fabricated ledger or reviewer/budget reset.
- Repair511 publishes only its three-line whitespace correction and own checked metadata back to the retained private plan510 topic using adopted immutable7501 control, never inheriting feature acceptance or operational adoption. Source resumption is gated on uniquely checked511 and a fresh actual source attempt with every original scope/validation/authority condition retained. Held public413/494 and reserved exact-version owner adoption are unchanged.
- Independent repair511 is uniquely checked and normally published as db7cb94f451f750d6148781fbe913adf723ef000 to its exact recorded private source, with its task checkout/branch removed. Code161/final162 have no High/Medium/Low, original code314 and committed final324 full lint/smoke both pass, and parent verifies all raw output digests. Only the diagnosed three-line whitespace repair and its own lifecycle are accepted; inherited feature510 is not accepted by those results.
- Parent revalidation335 proves every original invariant, Tier2, scope8, acceptance, condition, witness map, four validation commands, decisions/tasks and safety/permission/external boundary unchanged apart from the existing status/reason/predecessor lifecycle fields and append-only notes. This metadata-only transition restores the same510 and index to in_progress with the actual checked511 predecessor. Original284 remains stopped; a fresh actual source plan digest/HEAD/comparison base and exact whole-feature review, realCLI smoke and all four original commands are required before normal feature publication/closure and separately reserved owner adoption.
- Fresh actual source345 binds real HEAD28b17819736f9b99e67355193159cbbdae08cb9e, separate publication base5daa731 and complete original eight-path product patch8103de9e. Real CLI346 exits0 with matching explicit admission, retained default refusals, unchanged accepted_tip, exact fixture source contents and task retirement. Unchanged native whole-source review164 reports no High/Medium/Low; its source-only exact-tree input view is normally retired without runtime or publication authority.
- Both original full focused348 commands pass in the original implementation task own locked environment:743 root tests and real Copier fresh/update validation, including sixteen semantic scenarios in each of eight installed consumers. Both original full authoritative348 suites also pass:lint1383.683s and smoke141.570s. Parent351/352 verifies every complete raw operation/stdout/stderr digest; old280/284 outcomes are retained, not substituted.
- Parent352 accepts only exact28b1781/8103de9e. After actual immutable7501 inspection353 verifies the original record/history/active lease and exact localdev source, ONE normal publication354 advances that recorded source from5daa731 to28b1781 and removes the exact original implementation task checkout/branch/record. No operational adoption, live413 use, adoption-pin change, GitHub write or PR43 push occurs.
- Conditional external audit350 reuses the accepted511 temporal ordering: normal same510 terminal custody355 starts at published28b1781 with published plane82430ec. Only the final task method separates already-completed product effects from retained post-completion obligations; all original decisions, primary invariant, Tier2, scope8, conditions/acceptance/maps, four commands, checked summary and safety boundaries remain. Original284 stays stopped with all actual findings and independent repair511 preserved. Terminal metadata review, both mandatory suites and normal final publication/retirement are still pending.
