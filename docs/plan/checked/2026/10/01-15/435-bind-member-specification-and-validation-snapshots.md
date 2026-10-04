# Bind member specification and validation snapshots

status: checked
implementation_mode: parent_direct
primary_invariant: An editable member product never changes the frozen specifications or validation inputs used to govern that member or any other member.
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
task_types:
  - planning_docs
  - template_workflow
  - security
  - task_worktrees
feasibility_evidence:
  - {"kind":"existing_mechanism","evidence":"Existing Git blob materialization, nofollow owned readers, atomic intents and bwrap builder are present; local materialization and command-approved non-LLM fixed hook execution succeeded; native-agent registration and tool-provider admission remain separately gated."}
  - {"kind":"existing_mechanism","evidence":"Stopped candidate diff SHA-256 9c071c76bdedea73c03138fd548b25ea00ce2758f8c4d7593db1ebd73cbf3679 and 21 exact dirty product paths are retained; no candidate authority has been accepted."}
completion_conditions:
  - Snapshot role resolution preserves the original 366/368/425 plan acceptance, required_specs, write_scope and validation command bytes while separating frozen governing specifications, candidate specification outputs and per-member validation views.
  - The frozen test/reference-input view reads exact per-member blobs and the exact candidate under examination; shared mutable paths in other members are never read and own-spec product edits never change governing acceptance.
  - Snapshot identity and exact cleanup/recovery are bound to repository, member, source, plan digest and existing ledger genesis; missing snapshots or retained retired identity cannot allocate replacement ownership or budget.
  - Offline exact-plan fixtures reproduce 366/368/425 required-spec and validation intersections and prove snapshot admission without running models, external APIs or weakening accepted safety conditions.
completion_witness_map:
  - {"condition_sha256":"sha256:9e43d19e1ef0cb5d7eb0d7402608f66f8c4e4d22319a36903d08c761b1475d18","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:2ce4a4bc553f8404a114f4f9666898afa0a784b067a5d63f33f473f87ac022cc","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:dcef042c070f04b510f2cdc567ac6e5d4a90c85105459ba758b0e68425022e8c","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:7089777e5789aea285559a36a1eb6276438614c99dbc6094fdedde3eaf6d8811","witness":"python3 tests/test-validation-tools.py"}
write_scope:
  - scripts/member-snapshots.py
  - template/.project-agent-workflow/scripts/member-snapshots.py
  - scripts/project_workflow/member_snapshots.py
  - template/.project-agent-workflow/scripts/member_snapshots.py
  - tests/validation_tools/member_snapshots.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
preservation_scope:
  - none
context_files:
  - docs/agent/SPEC_GIT_RETIREMENT.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Each member retains its exact approved plan bytes, scope and accepted requirements while reading its own immutable specification and validation snapshots, and its mutable control-code output grants no runtime authority.
  - Snapshot construction and exact recovery preserve ownership, source identities, ledger histories and all budgets; missing, foreign or changed snapshots refuse without fresh admission or replacement.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:76fbba2c1218addc86f484523a04282ade033fad266d82a39c110e7e6111d41b","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:75ecbf0784bc04ea32bf48bd8c28d102fed819ea90bf7505c6d6128d49775ff1","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
predecessor_plans:
  - docs/plan/checked/2026/10/01-15/434-materialize-parent-held-control-authority.md
integration_gates:
  - This is design/implementation planning only; do not start any model or formal review until the main owner admits a specific allowed future execution route and finite totals; preserve all historical spent slots.
  - Use old installed serial authority for this implementation; none of the new bundle, snapshot or delegation code authorizes its own acceptance.
  - The outer-sandbox bwrap refusal, command-approved successful probes and still-unverified native hook precedence are distinguished; no native-agent admission or host/credential/config change is inferred from the non-LLM fixture.
  - Activate only after the exact predecessor is checked and rebind its accepted commit, archive and API digest through coordinated authoring.
checked_summary_ja: 作業ごとの仕様と検証入力を固定する。

## Implementation contract

Register the new validation_tools test domain in tests/test-validation-tools.py. Preserve existing aggregate cases and use its already admitted command as the focused witness; never weaken the command allowlist to admit this task.

Implement repository/member/plan/source-bound snapshots and explicit input/output roles. Governing specifications and original acceptance use admission blobs; candidate spec/control files are editable products. Each validation view includes fixed reference inputs plus the exact candidate it tests, avoiding reads from another live worktree. Approved plan command bytes are preserved; the executor resolves their file roles to the snapshot rather than rewriting or deleting them. Cross-snapshot independence must be established, and shared output merge remains a later serial operation. Do not run models or APIs for the 366/368/425 proof.

## Authorization and limits

Owner quotation: 提案の方針で進めて良い。
The bound context approves parent-held fixed execution plus per-member spec/validation snapshots and final-base revalidation. It does not prove host capability or authorize restarting old stopped ledgers.

## Tasks

- [x] Snapshot role resolution preserves the original 366/368/425 plan acceptance, required_specs, write_scope and validation command bytes while separating frozen governing specifications, candidate specification outputs and per-member validation views.
- [x] The frozen test/reference-input view reads exact per-member blobs and the exact candidate under examination; shared mutable paths in other members are never read and own-spec product edits never change governing acceptance.
- [x] Snapshot identity and exact cleanup/recovery are bound to repository, member, source, plan digest and existing ledger genesis; missing snapshots or retained retired identity cannot allocate replacement ownership or budget.
- [x] Offline exact-plan fixtures reproduce 366/368/425 required-spec and validation intersections and prove snapshot admission without running models, external APIs or weakening accepted safety conditions.

## Validation Notes

- Plan authoring only. The command-reviewed non-LLM fixed-entry fixture passed four bounded cases; native Codex registration and actual tool-provider evidence remain unverified. No product execution, model launch or review budget is granted. Preserve the stopped 430 chain with eight actual launches and four actual formal executions.

- Implementation completed in the task-bound plan435 worktree. Governing and validation roles use frozen admission blobs; candidate roles use an exact immutable Git tree restricted to the member write scope. Both authority flags remain false. Original 366/368/425 plan bytes and digests are pinned in offline fixtures; no model/API comparison was run.
- Focused validation: python3 tests/test-validation-tools.py passed 495 tests, including 14 snapshot-domain tests; python3 scripts/check-copier-template.py passed. Source and generated module/wrapper bytes match.
- Independent review: initial formal review found one Medium and one Low in fixture evidence; both were corrected in one existing test file through standing-authorized normal continue. The stopped epoch0, all manifests, registries and findings are retained. Final formal review cleared High, Medium and Low, with exact initial packet/genuine hook/native model-high-read-only evidence accepted by the installed review gate. Actual plan435 totals: four model launches, two route checks and two formal reviews, within its own eight-launch/four-review/four-route allowance; no budget transfer.
- Authoritative validation: scripts/lint-project-workflow.sh passed in 555.573 seconds; tests/smoke.sh passed in 121.425 seconds, each run once in this task worktree activated locked environment. Completion and archive execution gates passed before lifecycle edits; the clean product commit 77519087a887a3741d5eb117c260c76ea54a2e52 contains exactly the reviewed in-scope patch sha256:59f190de4b15068efbee0c0063814888dc44293b0ec88242f42018eeed5c46f0.
- Native executor/tool-provider admission and execution wiring remain plan436 gates; snapshots grant neither member ownership nor execution or review budget. Filesystem ownership/modes are identity checks, not a same-user isolation proof. A hook-precheck operating lesson was drafted locally only; no feedback record was persisted. No helper agents, push, auth/permission change or host-setting change was used.
