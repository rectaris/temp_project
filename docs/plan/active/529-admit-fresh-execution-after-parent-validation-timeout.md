# Add bounded same-plan source admission after parent validation timeout

status: in_progress
primary_invariant: A fresh same-plan execution after bound parent-terminated authoritative validation preserves the stopped source, protected requirements, safety, validation authority and cumulative history, and earns all new target-bound evidence without reopening or resetting the source.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
  - read_only_delegation
  - referent_first
review_class: C
human_design_required: yes
human_approval_status: approved
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Published1129010 supplies the exact owner-approved offline maintenance procedure. Actual owner selectionac6a1838 authorizes separate development, not adoption/source retry. Original policy own lint9dcb637a and smoke0 passed, exact normal publication/retirement033ea43c; preserve adopted7501.","kind":"existing_mechanism"}
  - {"evidence":"Parent read-only observation4a705785 used the adopted frozen reader to verify actual stopped521 state/pointer/target301ddd63 and exact failure capture/process/forensic/time/command bindings. Baseline867b8155 preserves old registry/notes/product bytes and the absent lifecycle-file fact; no validator or model rerun.","kind":"bounded_prototype"}
  - {"evidence":"Existing necessity_init/prior_states own canonical pointer, private readers, locks, retained ancestry/registry/cumulative checks and empty new work. Existing published_policy preserves owner/safety except adoption pin; existing lifecycle-body parser verified saved notes and unnumbered metadata hold791c6d9f.","kind":"existing_mechanism"}
  - {"evidence":"tests/copier-update.sh1745-1782 already performs real fresh copy and versioned updated installed-controller cases through test-plan-execution-state.py --installed-scripts. Reuse those independent delivery paths; current source alignment and no new module keep all seven product paths enumerable.","kind":"existing_mechanism"}
completion_conditions:
  - Both existing entrypoints admit eligible explicit same-plan parent-timeout evidence into a fresh genesis, retaining old source state/journal/candidate/saved notes/registry, exact prior history and unknowns, with no inherited route/review/validation credit.
  - Missing, false143/non-timeout, tampered, aliased, unsafe, wrong-state/plan/policy/spec/authority evidence refuses before new effects; ordinary first initialization, existing accepted/repair/replan transitions and ordinary registry creation stay unchanged.
  - The same substantive control cases pass through actual fresh-copy and versioned-update installed consumers, including default initialization and registry behavior, without skipped Copier, source mutation, unsafe fallback or a new runtime owner.
completion_witness_map:
  - {"condition_sha256":"sha256:ad42c49f6cacda8706b9d94f717d9554475837dba237789adf2c4b8644a8866a","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:706eba109c7d654df14faaa2c9e3270940f3292b8febebd64d69678e604a1458","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:bdb5af7422f8076d4b5d33c9500db08d90503698d2ddca4d98eb90094c508a67","witness":"sh tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - tests/test-plan-execution-state.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - CHANGELOG.md
  - tests/copier-update.sh
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/521-observe-declared-prior-execution-links.md
  - scripts/project_workflow/repair_validation.py
  - template/.project-agent-workflow/scripts/repair_validation.py
  - scripts/restructure-plan.py
  - scripts/project_workflow/native_review_inputs.py
  - scripts/complete-plan.sh
  - scripts/finalize-active-plan.sh
  - scripts/manage-plan-worktrees.py
  - tests/prepare-smoke-source.py
  - tests/fixtures/python.answers.yml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - .agents/skills/capability-delegate/SKILL.md
  - references/orchestration.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
focused_validation:
  - python3 tests/test-plan-execution-state.py
  - sh tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Explicit bound parent-timeout provenance and an exact confirmed stopped same-plan source enable only a fresh execution, preserving source records, protected plan/policy/safety/validation boundaries and cumulative known/unknown history while requiring all new target-bound evidence.
  - Root and delivered fresh/versioned-update controllers preserve ordinary initialization, registry creation and existing transitions, reject ineligible new evidence before effects, retain original history and require unchanged full validation without operational adoption.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:21fb2de71eb756665672cb978b132c1bd3e73e103f1b09f4605e5ece249ac8bc","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:dfdc0583e3763ecf77b1204575ea19179efa50e548c5cf2c9ec82aafd2f5cb9b","stage":"focused","witness":"sh tests/copier-update.sh --require-copier"}
integration_gates:
  - Original521 remains canonically deferred and its stopped implementation checkout/state/pointer/journal/registry/candidate/notes unchanged; this separate control plan is not its repair, successor, acceptance or fresh operational execution.
  - Use only published1129010 conditional parent-owned offline maintenance acceptance; no replacement execution ledger, candidate self-authorization, new provider/account/payment/permission or adopted-pin change.
checked_summary_ja: 親timeoutの履歴を保持する同一計画の新規実行入口を追加する

## Decisions

- Follow actual owner selection 制御側の補修を追加/ac6a1838 and published1129010 conditions743-762. This is separately approved Tier2/high-risk parent-direct offline development, not original521 repair/replan, Tier1 successor/descope, failure clearance or adoption.
- Add --parent-timeout-evidence to init and prepare-parent-direct only for the exact currently pointed confirmed diagnosis_required same-plan source. Ordinary first init, existing accepted/repair/replan transitions and ordinary registry creation stay unchanged. Reject irrelevant/mixed/legacy/group inputs before effects; never fallback.
- Place small verification functions beside existing retained-source transitions in the mirrored controllers. Reuse current owned outside-repository readers, stable hashes, manifests, published policy/history checks and index/source locks; add no module, service, alternative controller, ledger or synthetic receipt.
- Bind original source genesis/chain, failed authoritative target/command prefix, post-failure diagnosis receipt/invariant, already-bound raw capture/process/forensic observation, original candidate patch/saved plan and actual non-placeholder owner instruction. A truthful parent no-defect/no-boundary-change decision is not machine proof of product correctness or independent OS reproduction.
- Reject missing, tampered, non-timeout143, wrong-state/plan, unsafe ownership/link/path/alias/new-destination, timestamp/command/cwd/environment, policy/spec or authority evidence before any new artifact/registry effect. Keep original current pointer/source and references stable under the existing locks and revalidate before publication.
- Preserve protected source manifest, requirement/acceptance/Tier/scope/validation/spec paths, task text, checked_summary_ja and saved append-only notes. Keep exact published-plan admission. Allow only the canonical workflow-spec delta matching the separately adopted control commit; other required specs unchanged. Reuse published_policy without broadening owner/safety/history compatibility.
- Store and revalidate one concrete prior_execution reference for the new validated source relation; preserve retained ancestry, canonical registry identity, cumulative known counters and historical unknowns. Fresh current_work receives no old route/review/focused/authoritative credit; require new target-bound route/review and original full validation. Never reopen or reclassify the old source.
- Extend deterministic consumer-visible boundary tests in NecessityExecutionTest. Run the substantive Root fixture and actual fresh_refresh_out/earliest updated installed consumers from tests/copier-update.sh so that witness covers every delivered layout. Retain --installed-scripts confinement and synthetic-receipt limits. Do not add source-text, forwarding, copies, incidental-default or bare not-throw tests. Separately observe real parent-deadline process/CLI smoke, never rerun original521 validator/model payload.
- Preserve original retained bytes against867b8155 throughout maintenance. Do not advance its working context, merge its dirty CHANGELOG, reactivate it or change its execution records. Canonical serial source deferral is an unnumbered authoring prerequisite, not implementation work or original-run permission.
- Use parent-owned actual source/diff/attempt/failure/review/validation evidence under the published exception rather than self-authorizing prospective execution events. Obtain genuine fresh independent exact-code native clearance through Orca; keep the old registry unchanged, raw provenance local and every real refusal/unknown explicit. Design review831bcf3e is not code-review credit.
- Run declared focused and unchanged authoritative commands in this exact task own locked environment; long child captures3500s/tool3600s in separate calls. Read the whole v1.4.5 guardian before relevant disposable Copier steps. Formal failure keeps its required diagnosis stop, never a silent repair or validator replay.
- Update CHANGELOG only after changed-code smoke. Resolve every High/Medium, accept only exact independently cleared/validated scoped product commit, append evidence, preserve admitted Japanese summary and use unchanged complete/finalize/managed publication/retirement. Keep adopted7501 and source operational use reserved for a separate owner decision.
- No remote push, PR/merge/release/deploy, new provider/account/payment/config/permission, other-project update, source retry or old refusal resend/rephrase/substitution. Issue mutation is not granted by this maintenance plan; parent owns any separately authorized later Issue reflection.

## Tasks

- [ ] Publish and retire this checked-authoring transaction with canonical source521 deferred and exact saved notes; prepare a distinct bound implementation checkout and own environment. Bind original source retention867b8155 and keep candidate control offline without a replacement execution ledger.
- [ ] Implement strict optional input, source relation/history validation and first-effect guards in both mirrored controllers; preserve ordinary entrypoints/defaults and plan/policy/spec safety. Extend meaningful existing controller tests and fresh/update consumer invocations; mirror the documented conditional contract.
- [ ] Observe actual changed-code positive and assumption-breaking CLI behavior, including real parent timeout versus non-timeout143 and old-source immutability/default cases. Label synthetic receipts honestly; only then update CHANGELOG. Do not operate on original521 or adopt the control.
- [ ] Obtain genuine independent exact-code native clearance, resolve all High/Medium and pass both complete declared focused commands plus unchanged own-locked authoritative lint/smoke. Preserve every attempt/refusal and original source bytes; commit only the exact accepted scoped product.
- [ ] Append actual acceptance/closure evidence without rewriting admitted summary or prior notes; use unchanged normal completion, finalization and managed local publication, then verify exact implementation checkout/temp branch absent. Keep old521 deferred/unaccepted and pin unchanged; later operational adoption/fresh-source work remain separately authorized.

## Validation Notes

- Actual separate owner development instructionac6a1838 and exact published policy1129010/retirement033ea43c govern this transaction only. The original policy-only own lint9dcb637a and smoke0 are not current product validation or a rerun/pass of old521 failure.
- Original521 failureb3217ac6/143 and confirmed immediate diagnosiscc9f13f8/receiptee5a28b6 remain diagnosis_required with exact target301ddd63 and saved plan19b06bd9. Actual bounded read-only binding4a705785 and retention867b8155 preserve old history/registry/product/notes and explicit absent lifecycle-file evidence, not OS reproduction or product correctness.
- Implementation decision source1f4c15b6/target1f4530e6 fixes8 concrete referents and3 real unresolved facts. Actual failed01b1b3689a exposed ambiguous normal initialization wording and remains failed; revised independent original831bcf3e clears only design/Japanese/serial authoring, not implementation, API, code receipt, live custody or adoption.
- Actual revised review status relay was refused by PreToolUse and never retried. Parent recovered the complete5570-byte original read-only from its selected primary transcript record2063fb6c; the function-body read refusal and unverified native provider/model runtime identity remain limits. Required semantic contract check0 followed actual original inspection; old registry unchanged.
- In this authoring checkout, existing shared lifecycle lock/full canonical parser applied only provisional source521 deferred metadata and preserved all exact saved notes/fields and old8 deferred index rows, record74996891. Original stopped physical checkout/state/pointer/registry/candidate/notes and lifecycle absence stayed unchanged; no Source classification/retry/shelve/successor/adoption.
- The new numbered plan, scoped structural correspondence, original authoring validation and local publication/retirement still require their actual results. No controller code, focused/product authoritative validation, product review, source acceptance or Issue completion has occurred at admission drafting.
- Checked authoring input22f5524d rendered529 under the shared allocator; numbered admission passed0. Parent accepted semantic correspondence to all7 product paths,3 completion conditions and2 acceptance items, including substantive Root cases within the Copier witness alongside real fresh/versioned-update consumers. Design review831bcf3e remains design-only; product behavior is unverified.
- Original authoring lint01 failed1, not timeout, capture11014546: one clone/overlay test omitted the new untracked529 while copying the tracked index naming it. Parent recorded diagnosis_required52f592d1 before effects. Fresh independent native diagnosise63c4107 confirmed one source-fixture completeness invariant; parent accepteda61bbfb2 under the existing prospective correction procedure666-677. Only exact existing529 bytes were registered in Git; no validator, requirement, source521 record or file content changed.
- Subsequent complete own-locked authoring lint02 passed0, capture1915cc04,1576.360755779s; original own-locked authoring smoke01 passed0, captured8f5bfeb,141.445398781s. Both used separate3500s parent captures. Earlier failure/diagnosis remain retained; all original521 bound bytes and absent lifecycle-file fact remain unchanged. These results authorize only the exact authoring transaction's normal commit/publication, not product acceptance, old-source retry, adoption or Issue completion.
