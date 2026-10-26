# Observe explicitly selected execution journal events through the existing advisory summary

status: checked
primary_invariant: Explicit journal observations expose only source-bound operation metadata and supplied-snapshot correspondence, never controller replay, causal proof or execution authority; private bodies, legacy output and resource bounds remain preserved.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual published root summary rejected --execution-journal with exit2 and empty stdout. Its existing positional parser accepts snapshots only. Retained before capture eb6571af7fd653715f02b261b9d54fd9e092477cd7b5c73ec1ec3437b5fbbcf0. No old failed check was rerun.","kind":"reproduced_defect"}
  - {"evidence":"Explicit accepted495 journal has17 events/28768 bytes. Data-only prototype validated contiguous sequences, monotonic order and recorded event hashes against its snapshot tip; no controller replay or extra path reads. Prototype c17a0eb1eac10750020c2eefefa1d1573a6bff006be1c0267e2ea458869d9e2f.","kind":"bounded_prototype"}
  - {"evidence":"OMP observer already provides anchored no-follow stable source acquisition and strict JSON helpers; existing summary supports optional metadata views. Existing installed projection scenario runs root/fresh/all7 update lanes. Add one observer dependency to current root packaging inventories.","kind":"existing_mechanism"}
completion_conditions:
  - Explicit schema8 JSONL produces source/line/sequence/event/target metadata, recorded monotonic/elapsed values, category counts and latest observed event for its bounded prefix. Unknown, truncated, unsupported, duplicate or conflicting records never become complete or successful history.
  - Only explicitly supplied snapshots are related by genesis and exact event/target references. Emit no bodies, commands, causes, credentials or referenced paths; follow none, replay no controller, and infer no causal link or authority. Stable anchored acquisition and all existing legacy/input/output bounds remain unchanged.
  - Actual root, fresh and all supported updated installed consumers expose the same event, incompleteness, privacy and source correspondence behavior through the existing summary. New observer dependency is shipped and exercised while project-owned code, configuration, policy, histories and validation stay preserved.
completion_witness_map:
  - {"condition_sha256":"sha256:36bbe4cdf5b93698765bbbb484b022f1a1413bb8f424a8489a05c3f9268decdf","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:4e39fa4dafe10ba4bafa537ba8a7210ef8f0a4f74c2eebeebc8c0a9a74774939","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:57bc5443c69783362037545803be04b406ea29ea3e30055d3cc21ec597039c24","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/execution_journal_observations.py
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - tests/hooks/resource_summary.py
  - tests/copier-update.sh
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/summarize-agent-run.py
  - scripts/plan-execution-state.py
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/495-observe-retained-execution-references.md
  - template/.project-agent-workflow/scripts/omp_session_observations.py
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and delivered summaries expose explicit schema8 journal operation metadata, incomplete-prefix status and source-bound supplied-snapshot correspondence without causal, review or execution authority. Preserve private bodies, legacy output, safe acquisition, unchanged bounds and project-owned files across fresh and supported installed consumers.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:a941791d49b56124030c53dc25b41ac037db5f652ff135249911922ce9b131a0","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Accepted495 product3a9dc086693c7a88125b6decb3f8f35c9f8f1376 is locally published with archive tip51f70a3ee224437f6f91684f134adb789d3fff75; its exact worktree/branch are absent. Authoring must itself be validated and published before product implementation.
  - The current owner instruction authorizes three proposed workstreams, not weakening requirements or enabling unconfigured external effects. This plan implements only explicit journal observation; PR automation and measured evaluation/refactoring remain tracked separately.
checked_summary_ja: 明示した実行記録の出来事と参照を集計する

## Decisions

- Tier1, one advisory source-observation invariant and one acceptance item; use serial parent-direct necessity-1, accepted495 ancestry and the original canonical reviewer registry. Preserve every old failure, stopped source478, unresolved finding and unknown historical consumption.
- Add optional repeatable --execution-journal to existing summary, backed by a small delivered data-only observer module. Reuse existing anchored acquisition and strict JSON primitives; no new command, state ledger, provider, controller dependency or automatic file discovery.
- Expose only selected source-bound event metadata, fixed operation categories, declared hash/sequence relations, latest observed event and explicit prefix/omission diagnostics. Recorded monotonic/elapsed values are not wall-clock time, provider latency, human time or causal evidence.
- Compare only explicitly supplied schema8 snapshot genesis and retained sequence/event/target references. Label matches as metadata correspondence, never authenticated journal integrity, receipt acceptance, policy adoption or execution authority. No name/time correlation to OMP sessions.
- Incomplete tails or malformed operation metadata preserve a bounded observed prefix with diagnostics and nonzero exit; malformed genesis or unsafe acquisition reject. Never derive workflow state or allowed actions. Bounded detail omission is visible and is not an execution/review ceiling.
- Keep unflagged summary output and existing snapshot/resource/model/OMP semantics unchanged. Root-specific copier inventories stay in their existing root packaging layer; generated projects receive the observer module and mirrored logging specification.
- Use existing hooks and actual installed Copier scenarios with independent final-target review, unchanged focused/full suites, real product commit/acceptance, lifecycle and managed local publication/retirement. Workstream2 and3 remain required; no code push, external deployment, payment, runtime/account change or controller adoption follows from this plan.

## Tasks

- [x] Extend existing summary with the separate explicit journal metadata observer and source-bound supplied-snapshot correspondence.
- [x] Add consumer-visible normal/incomplete/contradictory/privacy/acquisition regressions and actual fresh/all supported installed scenarios; register the shipped dependency.
- [x] Exercise actual selected495 inputs and inert counterexamples, preserve legacy outputs, and mirror logging specification/changelog.
- [x] Obtain final-target independent clearing review and every unchanged declared focused/full witness; commit and accept only that product.
- [x] Complete/archive and managed-publish/retire the task, report actual remaining chronology/effect gaps and proceed to the other two authorized workstreams.

## Validation Notes

- Owner instruction is the current repeated quotation: 提案の3件の作業を進めよ。 The complete proposal and baseline are retained outside plans under three-proposed-workstreams-20261026/owner-scope-01.json. No repeated message creates a second task or authority increment.
- Unnumbered before CLI observation, selected source metadata, bounded prototype and decision audit remain outside numbered plans. They prove feasibility, not feature acceptance, source authenticity, causal attribution or performance improvement.
- Current-work restoration returned accepted495, advisory_only and select_next_authorized_requirement. Canonical reviewer history and unknown consumption remain retained; no stopped execution is reopened.
- Native repository_exploration resolution succeeded for two advisory source slices, but the available task interface refused an explicit profile model before dispatch. No helper process started and no alternate model/backend was used; parent continues source research inline.
- Exact provisional plan/input/index bytes stayed unchanged through the task checkout's own locked environment. Authoring lint (665 validation-tool tests and85 lifecycle tests) and smoke both exited0; complete outputs05221264810e73e1407ff56f6fc147436f75ed4d74dad4b2a6c0bd5e87c4142e anddd861bb8d9fcdf8cfe723b25fd0d2d98e5c6e94286a39e51aef6494f51315f83 are retained in the external authoring capture. These are authoring prerequisites, never product acceptance.
- Parent actual final-target CLI observes accepted495's17 operations across18 source lines in JSON and default text, with exact supplied-snapshot reference correspondence. Evidencec2495bde88b4db93bde9c2d76d99abe02a1ad90d3e6585054f17b3c1888ba167; no private body/path, controller replay, source authentication or causal claim is implied. Unflagged actual JSON/text bytes remain unchanged.
- Two exact-target independent reviews produced genuine Medium/Low findings. Two bounded same-invariant corrections retained those receipts: producer-supported colon IDs, increasing large integer monotonic values, finite nonnegative elapsed values and default-text source/prefix metadata now have actual CLI failing-before/passing-after evidence. Five consumer methods and the actual root installed-scenario smoke passed; third final-target review is pending.
- Early diagnostics passed all8 selected checks, including fresh and supported updated consumers, on the earlier target. They are not current-target declared focused/full receipts. Both original focused commands and unchanged lint/smoke remain mandatory before acceptance.
- The third review was Low-only for a stale privacy assertion after fixture IDs gained colons. A third bounded correction strengthened the actual JSON/text and installed-consumer privacy checks without changing product behavior; fourth independent exact-target review returned none. All4 genuine reviews,3 completed corrections and unknown historical consumption remain retained.
- Final-target original focused commands passed:256 hook tests and actual fresh/all supported updated installed consumers. Unchanged authoritative lint (665 validation-tool and85 lifecycle tests) and smoke passed in this task checkout's own locked environment. Complete raw output digests were verified before canonical admission; parent coveragec70a4ca37fc31a6d7eb0339061acfb06246e23ff53fff666b00be95c82cef659 retains the exact bindings.
- Product48460e30e62ac52d238448044538f9c0bff4e363 contains only the reviewed/validated ten paths and is canonically accepted. Local feedback380bf85e6a160443047857e41b9b38b2a370e85ed7eb73260a43fc79401e629b is an ignored draft only, with template revision and attribution unknown; no tracked record or policy change occurred.
- The task markers above are unpublished lifecycle-transaction bookkeeping, not observations of future archive, local publication, checkout/branch retirement, Issue synchronization or next-plan admission. Observe those effects through the original gates and managed publisher before reporting success. No code push, link change, deployment, whole-Issue completion or efficiency claim is authorized.
