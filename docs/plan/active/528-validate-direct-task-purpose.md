# Validate direct-task purpose before worktree effects

status: in_progress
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

- [ ] Publish the validated checked-authoring plan and retire its direct task; prepare a distinct bound implementation checkout before product writes.
- [ ] Validate resolved direct-task identity with the existing reader before serial prepare/create effects, mirror the established generated manager, and add meaningful Root/generated UTF8 boundary and fresh/existing task non-effect regressions in the existing fixture.
- [ ] Observe actual changed-code CLI behavior, then update the existing changelog. Obtain genuine native route and exact-target independent clearance; pass both declared full focused commands and unchanged own-locked lint/smoke, then accept only the exact reviewed four-path product commit.
- [ ] Prepare append-only closing evidence and normal completion/archive inputs only. Actual local publication/retirement, authorized Issue body readback and fresh next-goal selection remain mandatory later effects.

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
