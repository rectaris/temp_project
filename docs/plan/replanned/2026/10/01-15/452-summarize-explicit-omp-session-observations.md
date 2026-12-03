# Summarize explicit OMP session timing and incomplete evidence without authority

status: replanned
task_types:
  - template_workflow
  - security
  - skill_authoring
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Root summarize-agent-run already delegates to one managed implementation with explicit inputs, observed units, source digests, deduplication and no external effects; extend it with a separate OMP parser without changing existing metrics.","kind":"existing_mechanism"}
  - {"evidence":"Parent metadata-only scan of the selected original version3 session observed3640 lines,830 assistant records,1227 paired tool starts/results,3 retained errors and one abort. The39.8MB source exposes millisecond timestamp/completedAt/duration/ttft and ISO tool starts; no raw content was output.","kind":"bounded_prototype"}
completion_conditions:
  - Explicit version3 OMP JSONL input produces deterministic metadata-only model duration/ttft, paired tool timing, retained errors/incomplete observations and line/time/input-digest references; numeric source times are milliseconds and no raw body/credential reaches output.
  - Malformed/truncated records, missing timing, conflicting/duplicate identity, concurrent intervals and changed input remain explicit or refused; work sums, interval union, wall span and uncovered recorded span are distinct, with no inferred fee/token/reasoning/cause or acceptance.
  - Root/generated summarize-agent-run entrypoints and the small read-only investigation skill expose the same optional input path while legacy manifest resources, provenance, defaults and mandatory checks remain unchanged.
completion_witness_map:
  - {"condition_sha256":"sha256:6beab0d14d36a5ef40f4e1f29cecd799145f9d024705597b6b0e26b2c6d3bd2f","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:7536dee8f489ebfa311c873cedb6dd4cbf691363e5c7c682b5128cb823b25d2f","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:89afd8400542950fac54cbea809401d91705df81cdb94c92bcd84a192e7b28d0","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - template/.project-agent-workflow/scripts/omp_session_observations.py
  - tests/hooks/resource_summary.py
  - .codex/skills/inspect-agent-session/SKILL.md
  - .codex/skills/inspect-agent-session/agents/openai.yaml
  - template/.agents/skills/inspect-agent-session/SKILL.md
  - template/.project-agent-workflow/skills/inspect-agent-session/SKILL.md
  - template/.project-agent-workflow/skills/inspect-agent-session/agents/openai.yaml
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/summarize-agent-run.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-hooks.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A reader can reproduce metadata-only timing and incomplete-history observations from explicitly selected OMP logs through the existing root/generated summary CLI and a small read-only skill, follow line/time/digest references, distinguish concurrent sums from wall time and unknowns from success, and preserve prior resources plus all authority and mandatory validation boundaries.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0e06d8609831fc70533138741f8d8abba597fff7f3640dda7319ff3c74aa58fc","stage":"focused","witness":"python3 tests/test-hooks.py"}
primary_invariant: preserve the complete coupled source acceptance baseline
replan_sources:
  - docs/plan/active/452-summarize-explicit-omp-session-observations.md
replan_contract: docs/plan/replanned/contracts/452-explicit-omp-session-distribution-scope.json
integration_gates:
  - combined successors must satisfy every mapped source acceptance item
successor_plans:
  - docs/plan/active/453-complete-explicit-omp-session-observations.md
inherited_acceptance_digests:
  - sha256:0e06d8609831fc70533138741f8d8abba597fff7f3640dda7319ff3c74aa58fc
checked_summary_ja: 明示したOMPログの時間と未完了記録を本文公開なしで集計する

## Decisions

- Use adopted necessity-1 serial parent-direct schema8 controller and genuine execution-bound native route/final review. No writable worker; do not touch legacy stopped runs or preserved candidates.
- --omp-session means one explicit local OMP version3 JSONL input to the existing summary command. omp_session_observations.py means the single maintained parser for explicit OMP session metadata and observed interval arithmetic. Root delegates to the canonical managed implementation; legacy metrics/results are unchanged.
- Parse the known source shape only. Use a stable private snapshot/digest and metadata allowlist, source line references and explicit missing/truncated/unsupported classifications; never output prompts, bodies, tool arguments, credentials or guessed failures.
- Report directly observed duration/ttft in seconds converted from source milliseconds, paired tool intervals, interval union, wall span and uncovered observed span separately. Unmeasured costs/tokens/reasoning/causes remain not_observed.
- Keep bounded parser data/output limits diagnostic, not execution budgets. Distinguish omitted observations and incomplete source; never label partial input successful.
- inspect-agent-session means the narrow read-only workflow for explicitly selected session metadata and necessary source references. Keep the skill short, reuse existing logging/current_work normative routing, and leave adopted control bytes unchanged.
- Use existing source/inventory alignment and hook summary tests. Remove obsolete source-text/wiring assertions from touched summary tests rather than repin them. Root owner adoption is not distributed into generated projects.

## Tasks

- [ ] Publish authoring, prepare exact plan-bound worktree/source, admit prospective execution and genuine first-prompt native route before product writes.
- [ ] Implement isolated managed metadata parser and optional existing CLI integration; exercise actual source normal path and failure/concurrency/privacy counterexamples early.
- [ ] Connect the small investigation skill, distribution and meaningful consumer regressions, preserving existing root/generated resources and adopted controls.
- [ ] Obtain independent exact-current native review, run every declared focused/full command in the task environment and retain failures through existing diagnosis/reconstruction.
- [ ] Record actual original-log timing/coverage and repeated command/input work reduction separately from unproven model-speed or productivity claims; update mirrored specs/changelog after smoke.
- [ ] Commit accepted product, record controller acceptance, complete/archive and managed-publish before selecting another task; only safely separated authorized remote effects may follow.

## Validation Notes

- Current owner instruction authorizes existing unfinished product implementation and local adoption of accepted Plan451; old repetition ceilings are not prospective limits. No permission/payment/provider expansion or historical restart is inferred.
- Selected Issue31 is independent of447 unresolved advisory findings and449 stopped legacy ledger. Preserve those candidates and all original acceptance/history.
- Original log selected from this repository current-session index: session01a137a0-bcc3-7569-b313-ae13eb3f94c3, digestsha256:f29138d11de6d52701445cf5eb3829daccb8e1e528db62c6948e1f478124e2a2. Absolute private path/raw log remains local and is not committed.
- Read-only feasibility and decision audit precede admission. Existing Ruff server does not support references; root summary wrapper and consumer tests were mapped using maintained literal paths.

- Parent recorded `scope_drift` in the prospective execution `issue31-session-20261015` after observing that the new discovery bridge requires Copier ownership reservation, existing-file protection, and the mirrored validator ownership fingerprints outside this plan's published exact write scope. No outside-scope product path was written.
- The current schema8 controller protects `write_scope` and `implementation_tier` against in-place rebinding. The current Tier1 rule forbids a restructuring contract for this source. No supported owner-authorized scope/escalation transition was found; keep the single acceptance item and unaccepted product candidate intact rather than self-amend the adopted controller or silently widen scope.
- Retained candidate custody: task `452-summarize-explicit-omp-session-observations`, three product paths (`template/.project-agent-workflow/scripts/summarize-agent-run.py`, `template/.project-agent-workflow/scripts/omp_session_observations.py`, `tests/hooks/resource_summary.py`). Native final review, full product validation, acceptance, product commit and publication have not occurred.
- Diagnostic evidence remains local under that task's `.agent-artifacts/issue31/`: eight OMP consumer regressions passed; the current root CLI read the retained original version3 log successfully in 0.438 seconds and reported 830 model responses, 1227 tool replies, retained error/abort records, and separate observed interval sums, union and wall span. These results are not formal product acceptance and reveal no provider cause or model-speed benefit.
- This stop is a genuine missing write-scope/transition condition, not a count or elapsed-time ceiling. Historical stopped runs, unresolved findings, unknown consumption and the source requirement remain unchanged.
