# Validate direct-task purpose before worktree effects

status: checked
primary_invariant: Ordinary serial task preparation applies the unchanged direct-task record-reader purpose predicate before task effects, preserving readable valid identities and refusing invalid inputs without stranded or mutated records, source, branches or worktrees in both supported layouts.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Prior real prepare0 persisted447-byte purpose later rejected by400-byte reader; one owner-approved recovery5449e20a and normal retirement completed. The original task is not replayed. Existing resolve_task lacks the reader check and is called before task effects.","kind":"reproduced_defect"}
  - {"evidence":"Existing guard.validate_task owns nonblank/UTF8<=400. Root/generated managers and separate-layout readers are established byte/mode counterparts. Reuse the reader in resolve_task; keep its code, schema, defaults, ownership and authority unchanged, with no new validator or recovery path.","kind":"existing_mechanism"}
  - {"evidence":"Private Root/generated actual CLI prototypea112ae19 completed28cases; report56fc2251/captureda08cfbf. Includes400-byte accepts,401-byte/blank no-effect denials and8 normal plus8 invalid-existing resumes. Parent layout/serialization preparation errors remain retained separately.","kind":"bounded_prototype"}
completion_conditions:
  - Validate resolved direct-task identity with the unchanged reader before serial prepare/create task effects. Accept400 UTF8 bytes and preserve existing defaults and valid resumes; reject blank or overlong purpose without changing fresh or existing task records, branches, worktrees or source.
  - Retain the established Root/generated manager byte/mode counterpart alignment and existing shared reader, schema, limits and validation authority. Add meaningful boundary/non-effect regressions in the existing fixture and document only the bounded input fix, not whole-Issue or operational-effect completion.
completion_witness_map:
  - {"condition_sha256":"sha256:87f221287fb12a7d4693192372a3131e8af22119733f6160e52777464054db54","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:565ca2c636f633f10e45b90d738e3d29949d5a8af5d7c91f253c0a7a297e7e17","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/manage-plan-worktrees.py
  - template/.project-agent-workflow/scripts/manage-plan-worktrees.py
  - tests/validation_tools/worktrees.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/project_workflow/worktree_guard.py
  - template/.project-agent-workflow/scripts/worktree_guard.py
  - tests/test-validation-tools.py
  - docs/plan/checked/2026/11/01-15/527-complete-plan-source-owner.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and generated ordinary prepare/create apply the unchanged400-byte reader predicate to resolved direct-task purpose before task effects, preserving valid boundary/default/resume behavior and refusing invalid input without stranded or mutated task records, source, branches or checkouts.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0a71842a592c59e01ab420d80876ad84267281fa26328db0d232a79a63b153d0","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
checked_summary_ja: direct-taskのpurposeを保存前に既存条件で確認する

## Decisions

- Closed parent advisoryd3c4e9a7/closureee3af8df selects existing guard.validate_task in resolve_task only. Preserve the400 UTF8-byte reader, missing/empty default, plan path, constructors, owner/lease/source checks and schema. Invalid supplied purpose also refuses before existing-record lease refresh; valid resumes remain supported.
- Tier1 ordinary risk/low ambiguity, exactly one indivisible acceptance and four exact product paths. Mirror the established generated manager, extend only the existing private CLI fixture for actual Root/generated boundary and non-effect behavior, and update the existing changelog. No new helper, validator, module, registry, policy, recovery path or public flag.
- Use full existing validation-tools and Copier focused commands. Keep every existing test and unchanged authoritative lint/smoke. Permanent regressions cover consumer UTF8 boundaries and state non-mutation, not source copies, forwarding, wording/counts or incidental defaults; separate disposable smoke retains broader default/resume observations.
- Publish validated checked-authoring plan and retire its direct task before a distinct bound implementation checkout. Keep purpose within the existing reader bound without an exception. Parent owns product edits, real smoke, exact-target native independent review, own-locked original validation, acceptance and scoped commits.
- Use unchanged adopted7501 necessity-1/B2 controls for governing this execution. Candidate manager runs only in private fixtures, not to authorize itself. Local product publication is not execution-controller or production adoption.
- Derive accepted527 history from the canonical pointer: retain88corrections/10diagnoses/144formal/6reconstructions/156requests, unknown history and eight obligations. Source522 stays stopped/replanned and source478 retained_non_runnable cyber_policy refusal. Never replay, rephrase, split, reroute or substitute refused operation/payload.
- The last task prepares closing evidence and normal archive inputs only. Actual archive, local publication, task/worktree and temporary-branch removal, authorized Issue readback and fresh next-goal selection remain mandatory later effects, never prospectively checked.
- No further record repair, upstream fabrication, new account/provider/backend/payment/config, controller adoption, code push/PR/merge/release or causal efficiency claim. This bounded Issue17 child leaves its broader observation and effect-evaluation requirements open.

## Tasks

- [x] Publish the validated checked-authoring plan and retire its direct task; prepare a distinct bound implementation checkout before product writes.
- [x] Validate resolved direct-task identity with the existing reader before serial prepare/create effects, mirror the established generated manager, and add meaningful Root/generated UTF8 boundary and fresh/existing task non-effect regressions in the existing fixture.
- [x] Observe actual changed-code CLI behavior, then update the existing changelog. Obtain genuine native route and exact-target independent clearance; pass both declared full focused commands and unchanged own-locked lint/smoke, then accept only the exact reviewed four-path product commit.
- [x] Prepare append-only closing evidence and normal completion/archive inputs only. Actual local publication/retirement, authorized Issue body readback and fresh next-goal selection remain mandatory later effects.

## Validation Notes

- Fresh complete17-open inventory253ba2ca follows accepted527 local publicationa119515c and exact Issue16/17 readbacks. Their original broad unchecked conditions remain open. Issue17 asks to fill confirmed gaps; the prior purpose mismatch is one independent defect, not a new router or restoration mechanism.
- The exact direct authoring task issue17-direct-purpose-author-20261101 was normally created from localdev with134-byte purpose and its own environment synced once; preparation360f26f0 exited0. No former record was reopened, repaired or reused and no general exception adopted.
- Pre-admission actual Root/generated CLI proof56fc2251/captureda08cfbf used unchanged readerba9e4ea8 and candidate managera112ae19:16 accepted creations passed real inspect/guard,12 fresh denials preserved task/source state,8 valid resumes and8 invalid existing-record resumes passed. Credentials excluded from child environment; no OS sandbox or general effect claim.
- Retain wrong generated package-layout digest observation and its failed-step-only flat-layout correction. Acquisition01 failed in parent result serialization because Path.open lacks opener; sourceca80e91f/failureef3fb682 remain, with no unpersisted first-case success claimed. Only serializer/output destination changed for02, not candidate code. These are non-formal preparation errors, not product corrections or declared validation failures.
- Full parent advisory stays in ignored decision-audits/referent-contracts with explicit unknown introduction history and unmeasured effects. One prose advisory0 found no issues before literal-bound registration correction. Original prose4479b6a1 and registration refusal remain; corrected literal referents passed record/check/semantic-diff and closed advisory, not independent semantic review.
- LSP references were unavailable with observed-32601 and were not retried. Scoped literal resolver callers and actual private two-layout CLI proof support only this bounded change, not complete references/dependency closure, general cache/OS isolation or provider identity.
- The initial unnumbered input66e16217 used integer Tier1 and was refused before effects; its exact bytes remain preserved. Only its type changed to the established string form. Separately accepted analyzer checkce0187fe with scope candidates exited0, reporting one requirement/acceptance, two conditions and four paths; the check itself wrote no repository file and proved no witness semantics.
- Parent reviewed existing enforced manager counterpart bytes/mode/executable checks1403-1410 and existing update-inventory membership21. Keep those mechanisms unchanged; declared membership is not actual updated-consumer delivery or a complete dependency graph. The shared allocator then normally rendered provisional528 from exactly checked inputce0187fe. Actual original authoring lint/smoke, commit, local publication/retirement and distinct implementation task remain pending.
- Exact plan/index were staged before the first original authoring validation. Own-locked original lintbac677c9/0 and smoke09875ab5/0 passed unchanged; no declared validation failed. Smoke stderr retained a generated lint-plan-docs.py print-context BrokenPipeError and backend=fallback text; no cause, product failure, clean-stderr or provider fallback is inferred and no rerun/suppression was used. Normal commit/publication/retirement and separate implementation custody remain pending.
- Independent Orca source task3ea15bb0 was classified failed for incomplete full evidence, not credited as review or validation. Parent retained only directly checked facts in0f54cb7d/70f3730b; native producer/PR deployment unknowns and early-completion authorship remain unresolved. Its exact ended tab was normally released/archived, FIFO ack returned0 messages and reclaimable inventory was empty. No retry, role reuse, source Issue completion or change to this plan's independent purpose boundary occurred.
- Original authoring commitf45b40d8011f3b5847f0385774ff73ed476b4151 was normally published to localdev; manager confirmed authoring worktree and temporary branch removed. Maintained current-work restored published pending528 with unchanged necessity-1/adopted7501, known88corrections/10diagnoses/144formal/6reconstructions/156requests, unknown history and all eight obligations. Distinct implementation custody was created from that exact commit with its own environment synced once.
- Existing parent-direct preparation admitted schema8 genesisc7ff3bae with plan digested22d7af2 and invariant665527c7, deriving accepted527 history without a legacy epoch, separate-work exception or fabricated registry. Genuine native-route-528-01 completed0; original collector and exact parent route command admitted it, and existing execution gate exited0 before the first three scoped code changes. Route proof is not product review, validation or acceptance.
- Canonical source plan digest is d22d7af238e470272849f1338a86af14e41a10d76da91a1b76d6d22e0451ab59; the prior concatenated spelling does not change that binding. Live changed-task Root/generated actual CLI smoke2f2ef1cf/0 completed all28 cases, report6b72af5c. Both live manager hashes match executed prototypea112ae19 and readers remainba9e4ea8.16 creations passed real inspect/guard,12 invalid fresh tasks had no effects,8 valid resumes and8 invalid existing-record non-mutations passed.
- Only after live smoke, the existing changelog was updated with bounded observed input behavior. Its authored-only Japanese advisory exited0 with no findings and no rewrite, once. Three semantic regression methods use actual Root/generated CLI boundaries and fresh/existing state snapshots in the existing fixture; no source-copy, forwarding, wording/count or incidental-default test was added. Full declared focused commands, exact-target independent review and unchanged original authoritative validation remain pending.
- Both original full focused commands passed unchanged in this task's own locked environment: validation-toolsbb86b9ca ran755 tests OK and Copier184fc536 passed. Canonical report55aa39aa and actual adversarial preflight8a2334c6 were separately admitted against frozen four-path target5d5bbb2c, identity761b9413 and the same nine specification digests. Actual live-source binding4e1a93f8 preserves the broader smoke and all explicit non-claims.
- Parent report assembly first used an absent started_at_ns key; retained9ea5b2a2 records actual raw started_unix_ns/finished_unix_ns keys and both child0 results. Only failed metadata assembly changed; no child command, successful setup or source edit was replayed and no declared validation failure was invented.
- First parent review_started command omitted the existing continuation-evidence argument and was refused for exact shape. Retained refusal and cause note record verified zero review requests/formal reviews and no provider process at that point. The already-admitted necessity assessment was not replayed; only the missing exact two-key request evidence was supplied. One first native product-review request and its exact-target packet are now admitted/prepared, not a formal verdict, registry admission or product acceptance.
- Genuine native-review-528-01 completed0 in119.35s with observed zero inherited turns, original transcript and hooks present. The original-runtime verdict has no findings. Receipt7a3bda4d binds unchanged genesis, policy, target5d5bbb2c, all nine specifications and fresh session39481023. Parent verified the entire collector command and admitted it unchanged through the canonical registry; review eventc9a36102 records one formal review and one request. Manifest model/effort statements are runtime_reported gpt-5.6-sol/high, not provider-resolved identity proof.
- A retained earlier read-only legacy identity-helper refusal1d5a7d3d was not retried and authorized no metadata rollback, code change or fabricated lifecycle. The existing prospective input identity761b9413 was derived from its actual schema8 serializer and independently checked equal through canonical and shared-byte serialization. Actual original authoritative lint/smoke and exact product acceptance remain pending.
- Both unchanged original authoritative commands passed in this task's own locked environment: lint8403e4a8/0 and smokef4566ba8/0. Canonical reportab48fbbd was admitted against the same target and clearing review. Smoke stderr retains VIRTUAL_ENV fixture-path warnings and backend=fallback text; no cause, provider fallback, failed command, clean-stderr or repeated validation is inferred. Neither current capture contains BrokenPipeError; the earlier authoring observation remains unchanged.
- Only the four reviewed product paths were staged and committed as bb84987f5109433907c24c4279e5c692dbda5e13. Existing adopted controls verified its exact committed target and accepted it through closing event6db0d188. This execution used one actual native review/request and no product correction, diagnosis or reconstruction; all earlier unknown consumption, eight obligations, source522 stop and source478 refusal remain retained.
- Exact reviewed, safe feedback input was processed once through existing agent_select_local draft tooling: checked digest91579f71, ignored .agent-artifacts/template-feedback/direct-task-purpose-reader-boundary-528.json. Its decision label and proposed record path are not a saved record. Template revision/attribution stay unknown; no tracked feedback artifact, extra scope, permission or continuation authority was added. A separately authorized future task alone may persist it.
- Newly authored checked summary received one advisory pass0 with no findings/rewrite. All four task boxes now describe completed implementation and prepared closing inputs only. Normal complete/finalize, checked metadata commit, accepted-source local publication and removal of the exact task checkout/branch still have to occur; Issue17 updates/readback and fresh remaining-Issue selection remain later mandatory effects, not prospective success.
- First completion gate stopped before a lifecycle transition because the parent had mistakenly inserted a second checked_summary_ja even though the original metadata already supplied that field. Its exact refusal/traceback is retained. Only that erroneous duplicate was removed and the original field updated with the same already-advised closing prose. No product code, acceptance, specifications, source metadata, validation authority or append-only history was rolled back; no complete/finalize command had run and no declared validation failure or new product review was invented.
- The next gate correctly refused the parent's attempted change to protected checked_summary_ja. Direct inspection of the unchanged publishedf45 plan and adopted predicate9983-9988 confirmed the already-admitted nonempty summary must remain literal; only status and the named stopped-lifecycle fields are mutable manifest fields. The parent abandoned its new prose, preserving that unused text/advisory privately, and removed only its own uncommitted unauthorized summary edit. The exact admitted original summary is retained, together with every appended observation and completed task; no protected requirement, source admission, product target, validation result, controller or guard was changed to obtain clearance.
