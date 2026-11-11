# Copier Template Development

## Source Of Truth

- `copier.yml` defines questions, rendering settings, and update metadata.
- `template/` is the generated repository source of truth.
- `references/` explains agent behavior and template maintenance.
- `scripts/` and `tests/` provide deterministic validation.

## Root-Only Plan Source Checks

`scripts/check-copier-template.py` retains the established check order and its `ROOT`, `read` and `fail` implementations. `scripts/project_workflow/copier_plan_alignment.py` groups plan restructuring, authoring, scope-candidate, repair-validation, execution-state and validation-witness source checks instead of maintaining their bodies in the entrypoint or creating one module per function.

| Responsibility | Helper | Existing specification |
| --- | --- | --- |
| Plan restructuring script byte and mode parity | `require_plan_restructuring_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md` |
| Authoring library byte and mode parity | `require_plan_authoring_library_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Checked Authoring Input |
| Scope-candidate library byte and mode parity | `require_plan_scope_candidates_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Checked Authoring Input |
| Repair-validation library byte and mode parity | `require_plan_repair_validation_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Independent Repair Prerequisite |
| Authoring library and command markers | `require_plan_authoring_entrypoint_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Checked Authoring Input |
| Later execution-state byte, mode and required-marker checks | `require_plan_execution_state_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Independent Repair Prerequisite; `references/orchestration.md`, reviewer registry and checkpoint migration |
| Generated plan-parser and root/template validation-command witness markers | `require_plan_validation_witness_alignment` | `docs/agent/SPEC_PLAN_WORKFLOW.md`, Checked Authoring Input; `references/orchestration.md`, validation-witness migration guardian |

The entrypoint calls each helper once at its former position. Byte/mode checks receive the existing root path and failure callback; command-marker checks receive the existing text reader and failure callback. The module has no implicit root, entrypoint import, target-script import or separate I/O implementation. It uses normal package imports and the standard library, not a discovery registry or custom loader.

Keep these source checks together when maintaining the same responsibility. The earlier normalized-text comparison in `require_plan_admission_alignment` stays separate: CRLF/LF can compare equally as text but differently as bytes. Worker routing, scope and repair checks keep their own positions and contracts. This bounded placement is not a project-wide forbidden-import policy or proof of a complete dependency graph.

The full `scripts/check-root-agent-policy.py` CLI enforces the declared import direction through `check_stdlib_source_module_imports`. It parses four fixed sources as UTF-8 data with `ast.parse`: `scripts/project_workflow/copier_plan_alignment.py`, `scripts/project_workflow/decision_reuse_contract.py`, `scripts/project_workflow/mcp_scenarios.py` and `template/.project-agent-workflow/scripts/observation_inputs.py`. It never imports or executes these inspection targets. Every absolute `Import`/`ImportFrom` root name must be in the executing Python's `sys.stdlib_module_names`. Relative imports and non-stdlib aliases in mixed imports fail. Non-stdlib declarations fail even inside nested or conditional bodies. Read, UTF-8 decode and AST parse errors also fail through the existing policy diagnostic.

Run `uv run --locked python3 scripts/check-root-agent-policy.py --include-holdout` for that full policy path. The existing `--check-plan-admission` early-return path still checks one plan only. Consumer boundary and non-execution cases remain in `PlanValidationCommandsTest.test_root_policy_stdlib_source_import_boundaries` and `PlanValidationCommandsTest.test_root_policy_stdlib_source_import_read_failures` in the already registered `tests/validation_tools/plan.py`.

This is a lexical declaration check for those fixed leaves, not a general Python validity check or a whole-project import policy. A stdlib root name does not attest actual runtime origin: shadowing, dynamic imports, assignment aliases, callbacks, caches and complete dependency cycles require separate observations. No target execution, custom loader, registry, generated counterpart or new source-size rule is needed.

For a representative marker or parity change, read the selected helper, its explicit call, the small shared `ROOT`/`read`/`fail` definitions and the specification above. Inspect the earlier text comparison when changing the byte gate. Those references identify this maintenance scope without requiring the unrelated worker-check body in full.

The helper and checker are root-only; neither is installed in generated projects. The helper is already registered in `SOURCE_REQUIRED` in `scripts/project_workflow/copier_inventory.py`; `SOURCE_PYTHON_COMPILE` is derived from that list. These additions need no new inventory rule. Do not invent a generated counterpart for this root-only unit.

Run the actual checker with `uv run --locked python3 scripts/check-copier-template.py`, then retain both required commands, `uv run --locked scripts/lint-project-workflow.sh` and `uv run --locked tests/smoke.sh`, in the task worktree's own environment. A helper-only result is not full validation. When claiming runtime source identity, observe selected code and module origin with cold and existing caches and a different cwd; a static filename or source digest alone does not prove execution. Keep instrumented observations separate from ordinary CLI results and do not infer whole-runtime isolation or maintenance-time savings.

## Shared Root Validation Contracts

The responsibility assessment preceding this cutover covered 277 tracked script or executable candidates: 243 Python sources were parsed and 34 other source headers were read. Byte-identical Python headers shared a representative read, not an assumed runtime context. The following decisions use those headers, definitions and lexical dependencies; they are not a claim that every body, startup path or complete runtime dependency graph was verified.

| Existing source group and concrete examples | Placement decision and reason |
| --- | --- |
| Root policy entrypoints: `scripts/check-root-agent-policy.py`, `scripts/check-copier-template.py` | Split their shared prose/routing and offline MCP contracts below; retain each CLI's I/O, diagnostics, check order and unrelated validation families. Keep the existing `copier_plan_alignment.py` source-check owner. |
| Host discovery: `.codex/hooks/agent_log_event.py`, `template/.codex/hooks/agent_log_event.py` | Keep the thin routes into managed hooks. They are active host compatibility boundaries, not obsolete aliases to delete. |
| Managed hooks: `.project-agent-workflow/hooks/pre_tool_hardening_gate.py`, `.project-agent-workflow/hooks/semantic_guard_advisory.py` | Keep logging, hardening, advisory checks and stop enforcement in their existing roles; do not merge advisory output with enforcement authority. |
| Copier distribution and update: `.codex/skills/verify-copier-update/scripts/verify-copier-update.py`, `scripts/project_workflow/copier_inventory.py`, `scripts/adopt-to-namespaced-layout.py` | Keep generation, update validation and migration responsibilities separate. Their project-owned-file preservation boundary does not belong in the shared prose or scenario modules. |
| Checked shell and operation contracts: `scripts/project_workflow/shell_lexical.py`, `scripts/project_workflow/shell_functions.py`, `scripts/project_workflow/copier_fixture_validator.py` | Retain the existing lexer, function/execution projections and Copier contract owners rather than add a parallel parser or generic forwarding layer. |
| Lifecycle and parent authority: `scripts/create-root-plan.py`, `scripts/complete-plan.sh`, `scripts/check-publication-preflight.py` | Retain the existing manifest, receipt, lock, task-custody and publication boundaries. A shared source predicate is not a reason to relocate execution or acceptance authority. |
| Observations and reports: `scripts/agent-log-event.py`, `scripts/check-agent-log-manifest.py`, `scripts/check-harness-profile.py` | Retain existing input, observation and rendering owners. Do not add another discovery registry or infer authority from a report. |
| Optional integrations: `scripts/collect-template-feedback.py`, `scripts/context-compress.sh`, `scripts/development-direction.py` | Keep draft preparation, compression and provider-specific work separate from mandatory local validation; optional provider availability is not established by source inspection. |
| Evaluation: `scripts/agent-eval.py`, `scripts/project_workflow/agent_eval_definitions.py`, `scripts/project_workflow/agent_eval_execution.py`, `scripts/project_workflow/agent_eval_verification.py` | Retain the existing definition, execution and verification owners; offline scoring does not prove a live-provider or operational effect. |
| Frozen evaluation repositories: `evals/cases/coding-core-dev/checkpoint-recovery/repository/batch.py`, `evals/cases/coding-core-dev/cross-file-change/repository/limits.py` | Keep these benchmark inputs frozen; similar bytes are not maintained product copies or evidence of the same execution context. |
| Test domains: `tests/assert-generated-semantics.py`, `tests/copier-minimum.sh`, `tests/validation_tools/plan.py` | Keep domain tests, shared fixture support and aggregate entrypoints distinct. Test code is not another implementation owner. |
| Other local validation: `scripts/check-agent-completion.sh`, `scripts/check-codex-toml.py`, `scripts/check-external-service-policy.py` | Retain existing command, parser and validation contracts. In particular, real external-service authorization must not be replaced by the offline MCP fixture evaluator. |

`scripts/project_workflow/decision_reuse_contract.py` owns the fixed decision-reuse/assumption declarations, instruction formatting and conservative Markdown/owner-return predicates. `scripts/project_workflow/mcp_scenarios.py` owns the fixed scenario identifiers, condition-to-action evaluation and blank-binding mutations. Both use only the standard library and have no implicit repository root, file reads, provider calls or execution authority.

Both Root checkers use ordinary package imports and explicit module-qualified calls. Their existing `ROOT`, `read`, `fail`, fixture parsing and error boundaries stay in the entrypoints. The original check order remains distinct: Root checks decision-reuse before MCP, while Copier checks MCP before decision-reuse. Do not restore the removed whole-Root-entrypoint loaders, aliases or re-exports just to obtain shared predicates. The Root policy CLI's own-script package lookup retains its supported isolated-interpreter startup; this adds no isolated-startup guarantee for Copier or whole-runtime isolation.

Each entrypoint's `_ensure_shared_contracts` establishes the ordinary module-qualified bindings once, only when a real shared semantic consumer needs them. Root's single-plan admission/help and Copier's inventory-print modes do not initialize unused shared dependencies. Root main keeps required-file and fixed-source AST inspection before semantic use; Copier keeps its inventory dispatch, required-source checks and preceding per-consumer data checks at their original positions. A missing or malformed unused helper must not preempt an early mode, and static rejection must not execute a forbidden helper import first.

At that actual use, `_checked_shared_contracts` verifies the own fixed package directory and selected modules' file/spec origins. Foreign cached ownership refuses through the caller's existing diagnostic. Only already cached shared modules are refreshed with standard `importlib.reload`; non-import bindings are cleared first so removed declarations cannot survive. Python's import metadata and the same module/dictionary identity are retained, both callers see current rules, and cold imports are not repeated. This adds no cache, registry, source compiler/executor, custom loader, duplicate semantic owner or inspection-time execution. These guards belong to caller-side semantic initialization, not the pure contracts or inert selector.

This refresh retains Python's existing bytecode invalidation semantics. It is not proof against arbitrary hostile in-process mutation, concurrently active threads, forged same-metadata bytecode or load races; those broader startup findings remain separate. Real-package regressions exercise foreign package/module refusal, healthy warm reuse, changed/removed rules and both sibling-entrypoint consumers without weakening the ordinary CLI or mandatory copy/update gates.

`scripts/validate-changes.py:normative_registrations` reads exactly two fixed owners as AST data: `REQUIRED_ROOT_FILES` only from the Root policy entrypoint, and the two reference declarations only from `decision_reuse_contract.py`. It never imports either inspected source. Missing, duplicate, malformed or non-regular declarations retain the conservative empty registration result and unresolved full-validation coverage; similarly named declarations in the wrong owner do not register paths.

Both new modules are Root-only `SOURCE_REQUIRED` entries in `scripts/project_workflow/copier_inventory.py`, and `SOURCE_PYTHON_COMPILE` remains derived from that list. Generated projects do not ship these Root checkers or consume their declarations: no unused generated helper, copy overlay or generated-selector rewrite is needed. Existing generated policy and validation behavior remain covered by the mandatory fresh-copy/update checks.

| Representative change | Implementation and explicit callers to read | Direct requirements and validation |
| --- | --- | --- |
| Change a Markdown carrier or routed-instruction acceptance rule | `decision_reuse_contract.py`: `markdown_*`, `owner_return_reference_present`, instruction declarations/formatter; Root `require_markdown_prose`, `check_owner_return_conditions`, `check_decision_reuse_scenarios`; Copier `require_decision_reuse_alignment` | `docs/agent/SPEC_DECISION_AUDIT.md`, `docs/agent/SPEC_PLAN_WORKFLOW.md` owner-approved boundaries and `.codex/skills/decision-audit/references/implementation-preflight.md`; run `uv run --locked python3 tests/test-validation-tools.py` and the full Root policy command above. |
| Add or change an offline MCP condition-to-action case | `mcp_scenarios.py`: identifiers, evaluator, binding predicates/mutations; Root `check_mcp_execution_context`; Copier `require_mcp_execution_context_contract`; `tests/fixtures/mcp-ops/scenarios.json` | `docs/agent/SPEC_EXTERNAL_SERVICES.md` and `.codex/skills/mcp-ops/references/provider-call-execution-context.md`; run the full Root policy command and `uv run --locked python3 scripts/check-copier-template.py`. An evaluator result never authorizes a real provider call. |

These routes identify the relevant definitions, callers, fixture and normative sections without requiring the unrelated lifecycle or worker-check bodies in full. Both sibling-entrypoint effects and the warm-source ownership regressions live in `tests/validation_tools/plan.py`; fixed-owner inert-selection coverage stays in `tests/validation_tools/changes.py`.

Add future prose/routing predicates or offline MCP rules to their respective owner; keep file reads and failure reporting at the callers, and never make a leaf import an entrypoint or another authority subsystem. A genuinely different responsibility needs its own concrete placement decision, not a generic plugin registry or one module per function. Keep the narrow fixed-leaf import check; it is not a repository-wide import ban.

For a cutover, retain matched ordinary CLI success/refusal outputs and check order separately from actual selected-code/module-origin observations under cold/populated caches, another cwd and supported isolated startup. Then obtain independent review of the complete final diff and run all declared focused checks, including `uv run --locked tests/copier-update.sh --require-copier`, plus the unchanged mandatory lint/smoke pair. A helper, test or inventory result alone does not complete the responsibility assessment, prove a complete graph or demonstrate lower reading/maintenance cost.

## Managed Checked-Repair History Regression

`NecessityExecutionTest.test_checked_repair_resume_restores_after_managed_publication` in `tests/test-plan-execution-state.py` composes the existing real CLI paths: a stopped managed source, a separately accepted checked repair, fresh `checked_repair_resume` in the original task, actual producer publication/retirement, and advisory restoration from another managed task. It preserves the stopped state/journal, original candidate and both accepted records; corrupting the actually selected relocated transcript refuses restoration, while restoring its exact bytes succeeds. The receiver cannot inherit the retired source task's effect custody.

For this boundary, read that method and its short local manager helpers, then the existing `setup_policy`, `governed_checkout`, `confirm_current_repair_failure`, `initialize_plan` and `accept_and_archive` helpers. Follow the existing Independent Repair Prerequisite in `docs/agent/SPEC_PLAN_WORKFLOW.md`, task ownership in `docs/agent/SPEC_GIT_RETIREMENT.md`, and the referenced `current-work`/manager entrypoints rather than the unrelated historical test bodies in full.

The receipts are explicitly offline fixture inputs, not live-provider reviews or operational adoption. Metadata authoring and both producer tasks use actual manager publication; the no-change reader uses the existing fixture teardown, not an empty-commit publication. This is one composed consumer boundary, not proof of all lifecycle cases or an investigation-time improvement.

Run the already registered full focused command `uv run --locked python3 tests/test-plan-execution-state.py`; retain the mandatory lint/smoke pair above in the task's own locked environment and obtain independent review of the exact final product. A selected-method diagnostic or this offline path never replaces those gates.

## Update-Safe Design

- Treat preservation of downstream product code, repository policy, configuration, plan history, and validation viability as a template-development invariant for every supported copy and update path.
- Keep `.copier-answers.yml` generated and committed in downstream repositories.
- Version this template repo with Git tags before recommending `copier update`.
- Keep replaceable workflow content under `.project-agent-workflow/`.
- Use `_skip_if_exists` for root entrypoints and mutable repository state that Copier seeds but does not own after creation.
- Seed `docs/agent/harness-profile.json` only during an initial copy. Updates exclude that path, so an existing selection is preserved and an intentionally missing selection is not recreated.
- Put domain-specific content under generated `docs/agent/` or another declared project extension, not in the managed core.
- Keep host-discovered bridge files small and route them to the managed core.
- Treat `*.rej` files from `copier update` as manual review blockers.
- Reject an update fixture that leaves unresolved conflicts, unclassified tracked-file deletion, or broken repository-specific validation even when Copier exits successfully.
- Use a versioned pre-update guard and a separate adoption command when a breaking layout change would otherwise delete or conflict with legacy same-path files.
- Keep adoption commands narrow, recoverable, and covered by fixtures from supported tags.
- Require `--trust` for every documented copy and update command because the template always runs the post-render agent-profile normalization task.
- Explain that `--trust` authorizes template tasks but does not establish that an update is safe to commit.

### Initial Copy and Update Validation

The default `validate-copier-update.py --destination PATH` command and `validate(path)` library call require the exact-root Git worktree and its committed ownership baseline. Git absence is no longer an implicit copy exemption. The existing `--before-update` mode still requires an exact-root, clean worktree.

Only a deliberate fresh copy before Git initialization uses `--initial-copy` or `validate(path, initial_copy=True)`. The CLI flag is mutually exclusive with `--before-update`; never use it to validate an update. Existing repositories and enclosing Git worktrees are refused in copy mode.

Copy mode accepts only exit128, empty stdout and a complete known C-locale absence diagnostic, including the filesystem-boundary form with a canonical ancestor path. It first inspects the canonical destination and every canonical ancestor for any reserved `.git` entry without following that entry. Markers and inspection uncertainty refuse; arbitrary product names such as `HEAD`, `objects` and `refs` are not banned.

This is explicit caller intent, not proof of erased repository history, every bare layout outside ambient Git discovery, or an atomic filesystem snapshot. Once a worktree is established, a later Git error cannot exempt committed ownership validation. Git transport, startup and other remaining caller guarantees are tracked separately in the process-boundary audit.

## Managed Boundaries

Copier-managed:

- `.project-agent-workflow/` policy, Skills, hooks, and scripts
- generated generic `.agents/skills/*/SKILL.md` discovery bridges
- legacy `.codex/hooks/*.py` compatibility bridges
- `.github/workflows/project-agent-workflow.yml`
- optional CI autofix workflow and prompt

Codex helper agents are installed by default and recorded in generated docs/config.

`codex_hooks_mode` separates installed hook scripts from active `.codex/hooks.json` wiring.

External-service modules use `docs/agent/external-services.yaml`; the restricted default authorizes no operation by itself, while an explicitly selected task-scoped profile authorizes task-required ordinary operations only after runtime provider configuration and effect checks pass.

Repository-owned:

- root `AGENTS.md`, `README.md`, `.gitignore`, `.codex/config.toml`, and `.codex/hooks.json`
- seeded `.codex/agents/*.toml` helper-agent definitions, including any `model` and `model_reasoning_effort` value the project has already declared, except the retired `gpt-5.3-codex-spark` model; the template supplies those two fields only when they are absent
- `.agents/skills/` entries whose names do not collide with generated generic skills
- `docs/agent/` project policy and external-service settings
- `docs/plan/` active state and history
- product specs, UI wording, domain data contracts, and local validation adapters

The post-render profile task may insert only an absent `model` or `model_reasoning_effort` in seeded helper-agent definitions, and may replace only a declared retired `gpt-5.3-codex-spark` model with `gpt-5.6-terra`.

That replacement keeps a declared `model_reasoning_effort` and supplies `medium` only when the field is absent. It leaves the exact v1.2.1 workspace-write `sequential_plan_worker.toml` for the v1.4.2 migration, which replaces that whole profile with the read-only Terra profile.

It must preserve every other declared model field, instructions, and every unrelated project-owned field.

## Validation-Witness Migration Boundary

Before any Copier v1.4.5 before-update or after-update migration step, read the whole validation-witness migration guardian rule in `references/orchestration.md` and follow it there. That document is the single normative home of the rule; this page does not restate it, and no summary of it authorizes an update.

## Release Flow

Follow [../.codex/skills/release-project/references/workflow.md](../.codex/skills/release-project/references/workflow.md) for the full runbook, including version selection, downstream verification, per-effect authorization, and recovery from an interrupted release. The steps below are its outline.

1. Change `copier.yml`, `template/`, references, or tests.
2. Run `uv sync --locked` in the task worktree, unless `scripts/manage-plan-worktrees.py prepare` already reported its `.venv` as synced.
3. Run `uv run --locked copier --version`.
4. Run `uv run --locked scripts/lint-project-workflow.sh`.
5. Run `uv run --locked tests/smoke.sh`.
6. Run `uv run --locked tests/test-hooks.py`.
7. Run `uv run --locked tests/copier-update.sh`, including the direct-update guard and recopy-based pre-v1 adoption lanes.
8. Generate at least one sample project with Copier when the CLI is available.
9. Commit the change.
10. Tag stable template versions for downstream `copier update`.
11. Push `main` and tags to GitHub.

## CI Expectations

- Use `uv sync` before running generated-project checks.
- Run smoke and update tests with `REQUIRE_COPIER=1`.
- Treat generated `*.rej` files as release blockers.
- Keep `git diff --check` as the final whitespace gate.
