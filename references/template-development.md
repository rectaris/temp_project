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

The full `scripts/check-root-agent-policy.py` CLI enforces this unit's declared import direction through `check_plan_source_module_imports`. It parses the fixed helper path as UTF-8 data with `ast.parse`; it never imports or executes the helper. Every absolute `Import`/`ImportFrom` root name must be in the executing Python's `sys.stdlib_module_names`. Relative imports and non-stdlib aliases in mixed imports fail. Non-stdlib declarations fail even inside nested or conditional bodies. Read, UTF-8 decode and AST parse errors also fail through the existing policy diagnostic.

Run `uv run --locked python3 scripts/check-root-agent-policy.py --include-holdout` for that full policy path. The existing `--check-plan-admission` early-return path still checks one plan only. Consumer boundary and non-execution cases remain in `PlanValidationCommandsTest.test_root_policy_plan_source_import_boundary` and `PlanValidationCommandsTest.test_root_policy_plan_source_import_read_failures` in the already registered `tests/validation_tools/plan.py`.

This is a lexical declaration check for one root-only unit, not a general Python validity check or a whole-project import policy. A stdlib root name does not attest actual runtime origin: shadowing, dynamic imports, assignment aliases, callbacks, caches and complete dependency cycles remain unverified. No target execution, custom loader, registry, generated counterpart or new source-size rule is needed.

For a representative marker or parity change, read the selected helper, its explicit call, the small shared `ROOT`/`read`/`fail` definitions and the specification above. Inspect the earlier text comparison when changing the byte gate. Those references identify this maintenance scope without requiring the unrelated worker-check body in full.

The helper and checker are root-only; neither is installed in generated projects. The helper is already registered in `SOURCE_REQUIRED` in `scripts/project_workflow/copier_inventory.py`; `SOURCE_PYTHON_COMPILE` is derived from that list. These additions need no new inventory rule. Do not invent a generated counterpart for this root-only unit.

Run the actual checker with `uv run --locked python3 scripts/check-copier-template.py`, then retain both required commands, `uv run --locked scripts/lint-project-workflow.sh` and `uv run --locked tests/smoke.sh`, in the task worktree's own environment. A helper-only result is not full validation. When claiming runtime source identity, observe selected code and module origin with cold and existing caches and a different cwd; a static filename or source digest alone does not prove execution. Keep instrumented observations separate from ordinary CLI results and do not infer whole-runtime isolation or maintenance-time savings.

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
