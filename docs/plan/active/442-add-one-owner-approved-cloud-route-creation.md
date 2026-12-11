# Admit one owner-approved cloud route creation increment while preserving history and the original baseline

status: deferred
completion_deferred_reason: The authoritative entrypoint-size failure has a confirmed independent diagnosis and repair_required classification; preserve the stopped execution and candidate while the owner-approved finite recovery controller is independently installed.
primary_invariant: One exact owner-approved route-only creation increment preserves original cloud owner, genesis, source baseline, spent history and every review ceiling, and becomes usable only through independently adopted bounded control code.
task_types:
  - template_workflow
  - security
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Installed schema-7 cloud readers, atomic locked event writes, continuation and reviewer registries, route reservations, actual validation captures and checkpoint gates are centralized in scripts/plan-execution-state.py.","kind":"existing_mechanism"}
  - {"evidence":"Pure installed reader checks of the supplied 425 states pass. Epoch 1 retains prior creation2/formal1 plus one failed source_invalid route, so creation3/formal1 leaves only one creation under limit4 for both route and final formal.","kind":"reproduced_defect"}
  - {"evidence":"parent_direct_review_identity already projects the product write-scope diff. manage-plan-worktrees.py publish already accepts a descendant fast-forward; a disjoint adopted policy commit can precede the final product commit without rewriting ownership.","kind":"existing_mechanism"}
  - {"evidence":"Plan440 established the same nine exact root/template policy and runtime paths. Existing execution-state tests, root lifecycle tests and Copier alignment checks are focused witnesses; no new module, inventory or host configuration is required.","kind":"mechanical_transformation"}
  - {"evidence":"After checked Plan441 publication, dev is clean at b4bcbe250ffc3ce248ea740960fe5acc28b2c9af with no runnable plan. Plan425 is deferred; its old task worktree is absent. B..dev changes Plan425 only by lifecycle status/reason/notes, and its original six execution evidence digests remain unchanged.","kind":"existing_mechanism"}
completion_conditions:
  - Existing cloud owner, genesis, original source commit, spent reservations, Medium findings, source_invalid and stopped ancestors remain immutable; native and unextended cloud schemas keep their existing behavior.
  - Only a specific parent-acquired owner approval bound to the exact old state bytes, leaf, run, plan, chain and original deadline admits one append-only route increment; stable approval and chain identities are consumed once.
  - One specified fresh route consumes creation +1 with an effective maximum of five; formal, epoch and cumulative review limits and deadline remain unchanged, and failure cannot refund or reroute the token.
  - An independently adopted exact descendant control history preserves original plan bytes and product-scope blobs/modes; a current active plan differs only through verified status/reason and appended lifecycle notes, while restored product patch bytes and the original external ledger remain exact.
  - Existing bound registries retain their exact prefixes; concurrent, aliased, unsafe, replayed or interrupted publication cannot mint a second grant, and a registry-only partial result blocks every effect.
  - Installed CLI fixtures traverse old baseline adoption, route, final formal, validation, completion, checkpoint and managed publication, preserving latest-clear-review and all existing failure stops.
  - Existing root plan creation, status changes, completion and archival remain compatible with the installed runtime; the retired-task/adopted-plan effect bindings and managed publication are proved separately by the execution-state end-to-end fixture.
  - The nine exact runtime and policy paths stay mechanically mirrored and document the route-only authority, parent-acquisition trust boundary, bounded adoption and non-guarantees.
completion_witness_map:
  - {"condition_sha256":"sha256:2ff5bfde53ec4c871e04f4230f18748c992cc29976569f2cfbfff97ea9d44963","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:5bf00f210ba00c746c95a9bf3a66b8dc052673e69232f4964cd788bdc55d3f37","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:9f7598e45d2db7be57b4c82519a509ff3eca2fae6353a32a1f6c4812aa97c085","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:696638b4b3ff0baa530b18e97fb66d8290d06e94a3cbe476d894182daeb723ad","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:2cd271993a7225bf648a4309dc9cefbc15b97a4b0b2a6b35fc93e0a70c5171f4","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:1d2ed97e296975dffe6ce6d614077aec7e5a246ee8fc68e994120c074868374f","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:3e8cba08f50b89c8591043b57d107f5f6bf3a2403615134b0c61c3ea6d601afa","witness":"tests/root-plan-lifecycle.sh"}
  - {"condition_sha256":"sha256:381b5852938c02bf01bf5844b6dd654790fda8ab5a9418cad479a326c1f1f85e","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - AGENTS.md
  - template/.project-agent-workflow/AGENTS.md.jinja
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/manage-task-worktrees.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/project_workflow/plan_authoring.py
  - scripts/plan_validation_commands.py
  - docs/agent/git-retirement.yaml
  - docs/plan/checked/2026/10/01-15/440-add-owner-selected-delegated-cloud-review-mode.md
  - docs/plan/checked/2026/10/01-15/441-accept-reconstruction-successor-lineage.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - references/orchestration.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - tests/root-plan-lifecycle.sh
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The old execution history, owner and source identity remain verifiable without rewriting spent reservations, blocking findings or source_invalid, and unextended native/cloud behavior stays unchanged.
  - One exact owner-approved route-only creation increment is consumed once across approval and chain identities, keeps all review ceilings and the original deadline, and refuses races, replay and ambiguous partial publication.
  - The actual retired/deferred old-baseline path traverses exact accepted intervening commits, canonical task recreation, retained patch restoration and bounded plan reactivation through installed CLI, preserves original requirements and history, and reaches final product publication with all existing gates.
  - Root lifecycle and managed publication bind the exact adopted runtime and active-plan bytes while preserving genesis and historical receipts; no live owner is replaced, no execution budget is reinitialized and no deferred history is deleted.
  - The root and installed template runtime and policy surfaces remain aligned within nine exact product paths and accurately state authority and authenticity limits.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:bde40aeec87ec86c6557bcc8ae8de9dca2a5ca53e9b3b7bc113775b5533042e7","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:193bf81efe4add331dbdf98d14be375e4b2a8d421b1d7ce5e1392811557ab47e","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:14aba430d300de29979cbba85d309bc09acd724360d92448b4daf5dac7183dbc","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:1539f2fe8fdbb36812322c32866ec85552751ea89afbdc3fdd0b60d5549f7546","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:52aae74ac50622caba3cfa5654ac95672b056daf47a3c93fb9ef0451fa5e8d28","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - The owner approved the nine-path implementation, independent review and verified425 policy adoption on2026-10-06 at12:46UTC with the exact response quotation preserved in Validation Notes. The parent accepted v2 on the checked441 baseline. Installation still needs dedicated exact-target independent review, real validation and parent bootstrap adoption;440/441 acceptance cannot authorize this new implementation.
  - The source is now clean dev b4bcbe250ffc3ce248ea740960fe5acc28b2c9af, with Plans425 and438 deferred and Plan441 checked. Keep425 deferred during serial mechanism implementation. Parent-owned canonical reactivation and task recreation occur only after dedicated adoption, before the unchanged original deadline, and do not reset any budget.
  - Do not admit the old live-worktree/exact-current-plan assumption. Require the actual retired425 fixture: retain original and deferred full plan bytes, permit only exact legitimate lifecycle changes with all old notes retained, prove accepted intervening history and unchanged product-scope blobs/modes, restore the exact patch, and bind every actual effect to the adopted HEAD/current plan.
  - Applying the implemented mechanism requires the already approved route exception original question/answer and exact stable identifiers, frozen old state and dirty-product bytes, unchanged scope/formal/deadline and the adopted control commit. Do not fabricate or substitute a standing quotation. The reported earlier approval is retained; this plan creates no new owner quotation or blanket authority and does not treat sleep/autonomy or Plan441 approval as a deadline extension.
  - No live provider/list/product-model call, credential read/copy, authentication/OS configuration, push, PR, release or unrelated product write is authorized. Parent-acquired read-only review tasks require this logical plan own new-genesis owner selection with finite creation/formal limits and deadline; they cannot replenish425.
  - Use the unmodified source-baseline installed execution-state CLI as the acceptance authority while editing this nine-path mechanism. Do not use the new runtime to authorize its own installation, skip route/preflight or amend this run budget. Preserve every failed reservation and exact capture; return the initial route prompt to the parent before it invokes create.
checked_summary_ja: 履歴と元のbaselineを保持し、特定承認に基づくcloud route一回の追加を正式に受け付ける。

## Decisions

- Use bounded parent-direct implementation in this plan task worktree. Risk is high and scope includes authority inputs, so writable candidate delegation is unavailable; preserve parent ownership and independent review.
- Implement one cloud-route-budget-increment entrypoint and one cloud_route_budget_incremented event in the existing state command. Retain exact legacy headers, receipts, requests, owner selection and old events.
- Restrict initial admission to an active ungrouped parent-direct cloud epoch1 with a retained closed source_invalid route and no pending or unpublished operation. Grant one specified fresh route, creation+1 up to total5, zero formal increment, unchanged deadline and one grant per owner chain.
- Consume stable approval-source and chain identities in the existing bound continuation registry using a distinct exact record type; preserve old continuation records and verify paired state/registry publication before every effect. Retain partial consumption without automatic retry or refund.
- Preserve original B, plan digest and genesis; append an independently adopted exact commit and current execution-plan digest. Preserve full original/deferred plan bytes and notes, permit only exact status/reason removal and appended lifecycle notes on legitimate reactivation, and reject every manifest, requirement, task or validation change.
- Use the exact adopted HEAD, current-plan bytes and actual specifications in one common effect-facing binding through formal packet/preflight, validation, completion, checkpoint and final commit scope. Original request/receipt identifiers remain historical; packets also bind the adopted plan and event. Verify a closed exact list of independently accepted intervening commits and unchanged product-scope blobs/modes.
- Reject new same-plan continuation after an increment and prevent a different numbered-plan checkpoint claim from receiving its route token. Keep exact source ledger and event-chain verification for checked checkpoints.
- Mirror the nine exact policy/runtime paths and retain unchanged native and ordinary cloud behavior, external authority, actual validation, failure diagnosis, review and publication rules.
- Support an absent retired worktree only through existing canonical prepare with no conflicting live owner and exact saved binary-patch restoration. Retain original external state and registry paths and identities; no fresh execution genesis, state transfer or ownership-record editing is allowed.

## Tasks

- [ ] Implement narrow owner approval intake, immutable append-only event and stable one-use consumption in the existing bound continuation registry.
- [ ] Implement one common exact adopted-HEAD/current-plan binding and closed-history adoption check, including canonical retired-task recreation and exact patch restoration, preserving original genesis, source, full plan bytes, all deferred notes and external ledger identities.
- [ ] Add normal, refusal, replay, concurrent and process-crash tests plus the actual B-to-deferral/retirement-to-accepted441-to-control-adoption-to-reactivated425 fixture through route, final formal, completion, checkpoint and managed publication.
- [ ] Mirror policy and runtime, run focused witnesses, freeze the exact review target and obtain dedicated independent bootstrap review before unchanged authoritative validation and parent adoption/publication.

## Validation Notes

- Accepted v2 design is /tmp/plan425-cloud-budget-design-20261006-knjqvq5u/PLAN-INPUT-DRAFT-v2.json and ADOPTION-AFTER-441.md. This plan is authored from clean checked441 dev b4bcbe250ffc3ce248ea740960fe5acc28b2c9af through the canonical task binding and checked authoring interface.
- 425 evidence source: /tmp/plan425-cloud-execution-20261006-z05z9edz. Epoch1 raw state digest sha256:628dc76a34236729b914acdfb78dd3ec6aab63eae03a45ea063d626fcfc2d812; formal1 Medium and failed route creation3 remain retained.
- The original deadline is 1791306988 (2026-10-06 17:16:28 UTC). Installation completing after it does not make this authority usable for 425 and may not extend the deadline.
- The owner approved the nine-file implementation, independent review and subsequent425 application with 「提案の方針で進めよ。」; question Sentinel_b9ed2cb8bc448191b19c28f83b7aefdb at2026-10-06 12:39UTC and response Sentinel_fe2401355c988191af180e4f4fc5c932 at12:46UTC were read from the parent transcript. No standing_continuation_authorization is inferred from this quotation.
- The parent directed fresh delegated_cloud independent review under the installed source-baseline authority. Its new owner record concretizes finite creation5/formal2 and a six-hour deadline for this mechanism only, requested gpt-5.6-sol/high. Those operational values are parent selections, not words added to the owner quotation.
- Fixtures establish offline behavior only. They do not prove acquisition authenticity, provider execution, internal cloud retries/spend, native inheritance/tool completeness or power-loss durability.
- After parent diff/invariant acceptance and independent review, run the declared focused and authoritative checks in this task worktree activated locked environment unchanged. Do not use 425 actual ledgers or receipts as writable fixtures.
- The changed adoption boundary has only main-session advisory design review so far. Independent exact-target review and actual runtime fixtures remain required. The nine product paths and validation commands remain unchanged; no admission or source-state effect for425 is included in authoring.

- On2026-10-07 the parent deferred this plan after the old installed repair_plan gate passed. Preserve source run creation2/formal1, its failed authoritative operation, confirmed diagnosis/classification, exact retained patch and old22:59:18UTC deadline; the23:50UTC owner-approved procedure improvement is a separate controller bootstrap, not reopening this run.
