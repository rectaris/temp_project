# Complete explicit OMP session observations with collision-safe skill distribution

status: checked
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/452-summarize-explicit-omp-session-observations.md
replan_contract: docs/plan/replanned/contracts/452-explicit-omp-session-distribution-scope.json
successor_plans:
  - docs/plan/active/453-complete-explicit-omp-session-observations.md
inherited_acceptance_digests:
  - sha256:0e06d8609831fc70533138741f8d8abba597fff7f3640dda7319ff3c74aa58fc
integration_source_ids:
  - 452
integration_gates:
  - The complete successor product must satisfy the unchanged mapped source acceptance and existing non-destructive Copier, privacy, review, validation and authority boundaries.
primary_invariant: An explicit local session report preserves observed units, source identity and incomplete evidence without disclosing raw content or granting execution, acceptance or external authority.
task_types:
  - template_workflow
  - security
  - skill_authoring
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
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
  - copier.yml
  - template/.project-agent-workflow/ownership.yaml
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - scripts/check-root-agent-policy.py
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/summarize-agent-run.py
  - references/template-development.md
  - references/validation.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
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
checked_summary_ja: 明示ログの集計と既存ファイルを保護するskill配布を完了する

## Decisions

- Use adopted necessity-1 serial parent-direct schema8 controller and genuine execution-bound native route/final review. No writable worker; do not touch legacy stopped runs or preserved candidates.
- --omp-session means one explicit local OMP version3 JSONL input to the existing summary command. omp_session_observations.py means the single maintained parser for explicit OMP session metadata and observed interval arithmetic. Root delegates to the canonical managed implementation; legacy metrics/results are unchanged.
- Parse the known source shape only. Use a stable private snapshot/digest and metadata allowlist, source line references and explicit missing/truncated/unsupported classifications; never output prompts, bodies, tool arguments, credentials or guessed failures.
- Report directly observed duration/ttft in seconds converted from source milliseconds, paired tool intervals, interval union, wall span and uncovered observed span separately. Unmeasured costs/tokens/reasoning/causes remain not_observed.
- Keep bounded parser data/output limits diagnostic, not execution budgets. Distinguish omitted observations and incomplete source; never label partial input successful.
- inspect-agent-session means the narrow read-only workflow for explicitly selected session metadata and necessary source references. Keep the skill short, reuse existing logging/current_work normative routing, and leave adopted control bytes unchanged.
- Use existing source/inventory alignment and hook summary tests. Remove obsolete source-text/wiring assertions from touched summary tests rather than repin them. Root owner adoption is not distributed into generated projects.
- Use existing root reusable-skill parity registration, Copier ownership and skip-if-exists protection, and mirrored validator fingerprints; no new discovery or validation authority.
- Retain the exact stopped source and all three dirty product paths through schema4 promotion to this Tier2 parent-direct successor; the controller closure and generated unadopted seed stay unchanged.

## Tasks

- [x] Publish the exact reconstruction contract and retained candidate snapshot, then admit its fresh prospective parent-direct execution and genuine native route without reopening the source ledger.
- [x] Finish parser, existing summary CLI and privacy/missing/concurrency counterexamples; preserve legacy metrics.
- [x] Finish the small root/generated skill and source inventories, ownership, existing-file collision protection and validator fingerprints; exercise actual installed CLI and preexisting bridge.
- [x] Obtain exact-target native independent review and all declared focused/full witnesses; retain every actual failure through diagnosis/classification.
- [x] Commit accepted product, record committed implementation acceptance, complete/archive, managed-publish and retain source provenance before selecting further product work.

## Validation Notes

- Current owner instruction authorizes existing unfinished product implementation and local adoption of accepted Plan451; old repetition ceilings are not prospective limits. No permission/payment/provider expansion or historical restart is inferred.
- Selected Issue31 is independent of447 unresolved advisory findings and449 stopped legacy ledger. Preserve those candidates and all original acceptance/history.
- Original log selected from this repository current-session index: session01a137a0-bcc3-7569-b313-ae13eb3f94c3, digestsha256:f29138d11de6d52701445cf5eb3829daccb8e1e528db62c6948e1f478124e2a2. Absolute private path/raw log remains local and is not committed.
- Read-only feasibility and decision audit precede admission. Existing Ruff server does not support references; root summary wrapper and consumer tests were mapped using maintained literal paths.
- Owner selected Plan452限定の移行を認可 and clarified that requirement-preserving reconstruction is autonomous. This is the bounded exception for the Tier1 source; no old stop, finding, consumption or requirement is reset.
- The existing reusable-skill parity registry is the additional registration consumer, not a new product requirement or authority. Full exact scope is checked before any new product write.
- Three inherited product files are unaccepted prototype work. Earlier eight diagnostic cases and original-log CLI smoke are feasibility evidence only; final review/validation must bind the final successor target.
- Admission-time prototype status above is retained history. Parent accepted the complete19-path product at commit ca6839a321bd5da9ea658b6197cdd151a30ce42e, against exact patch sha256:8dae28bad2fffa89a198515b703973e1ab33d9c636c5cf74d8b9a4ef532c2c02 and published source0d460ed7c4c564334ee1875d480305abc149224d.
- Run issue31-session-453-20261015 retains the stopped452 predecessor, schema4 reconstruction, canonical reviewer registry and all correction/review evidence. The source stop was not reopened; unknown historical consumption remains unknown. The adopted controller closure and generated unadopted seed were not changed.
- Latest genuine native review6 returned REVIEW-VERDICT: none on the exact accepted target, with one fresh read-only change_reviewer helper and root independent inspection. Earlier Medium/Low findings and failing-before/passing-after diagnostic consumers remain retained; old count ceilings did not stop necessary correction or review.
- Focused witnesses on that final target: python3 tests/test-hooks.py passed245 tests; python3 scripts/check-copier-template.py passed. Declared authoritative commands scripts/lint-project-workflow.sh and tests/smoke.sh both exited0, captured through this task worktree's uv run --locked environment in final-authoritative-453.json.
- Real root/generated CLI paths, isolated fresh installation, versioned Copier update and exact existing-bridge byte preservation passed. Numeric overflow/underflow, incomplete endpoints, uncorrelated records, identity conflicts, unsupported metadata, missing timing, bounded text evidence and directory-substitution counterexamples are covered. Runtime socket/process guards exercise valid and partial CLI input without restoring obsolete source-text assertions.
- The selected original source retained830 responses,1227 requests and1227 replies,4 model error/abort observations and2057 measured intervals. Recorded sum72061.38599348068s, union72044.36399507523s, wall74722.16199994087s and uncovered2677.7980048656464s remain different observation boundaries; no idle, process-lifetime, price or causal claim follows.
- Actual mixed-input CLI accepts32 total files including evidence and refuses33. The mirrored specification now describes that existing behavior without changing admission limits.
- Parent performed every product write, integration, validation acceptance and commit. Read-only adoption reviewers, Issue33/32 scouts and native review helpers had write_scope=[]; their claims were advisory and checked against originals and actual commands.
- Task markers are the provisional closing-transaction state until managed publication succeeds. Parent must pass the completion/archive gates, archive through the existing scripts and publish exact task452 through its manager; a private product or archive commit alone is not a publication or retirement receipt.
- Remote publication is not claimed. Against public baseline b1eae00c7a60f2d5dca3a37f64bfa1b656537a26, nine selected base blobs differ and the unchanged task patch fails content application in a disposable sparse preflight. An adapted port requires its own exact-target verification; neither accumulated private history nor earlier successful targets may be substituted.
