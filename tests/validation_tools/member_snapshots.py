"""Offline exact-plan role, identity and retained-recovery regressions."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from .support import ROOT, load_module

# Exact original plan bytes from the published plan435 source 44e292fc49fc3d346ab0e25d3d1e0a8d39f58579.
# These offline fixtures are not live plan activation or execution evidence.
ORIGINAL_PLAN_BYTES = {
    366: b'# Format the initial Python validation tools with a guarded writer and a read-only check\n\nstatus: backlog\nprimary_invariant: The declared validation scripts use one pinned format, while formatting preserves their parsed behavior and writes only explicitly authorized files.\ntask_types:\n  - template_workflow\n  - security\nreview_class: B\nhuman_design_required: no\nhuman_approval_status: not_required\nimplementation_tier: 2\nimplementation_risk: ordinary\nimplementation_ambiguity: ordinary\nplan_purpose: implementation\nfeasibility_evidence:\n  - {"evidence":"At d61b41e Ruff 0.15.7 `format --check --isolated --target-version py311` reports scripts/render-plan-overview.py and both validate-changes.py copies as needing formatting and the other three targets as formatted; no source was rewritten.","kind":"bounded_prototype"}\n  - {"evidence":"Formatting scripts/validate-changes.py as-is rewrites its active plan index grammar block, which check-copier-template.py requires to be byte-identical across twelve sources, ten of them outside this plan\'s targets, so the unprotected formatter output fails the template check.","kind":"reproduced_defect"}\n  - {"evidence":"With `# fmt: off` before the grammar start marker and `# fmt: on` after the end marker, Ruff 0.15.7 left the block byte-identical, kept ast.dump equal, and a second --check pass reported the output formatted.","kind":"bounded_prototype"}\n  - {"evidence":"Checked plan 353 ships the pip/uv Ruff 0.15.7 pin, paired tools/python-quality directories, python3 -I launch with a sysconfig Ruff lookup, the worktree guard for writes and PYTHON_ISOLATED_SCRIPT_ARGUMENTS; lint-python.py is also listed in SESSION_SERIAL_COMMANDS. This plan reuses all of them.","kind":"existing_mechanism"}\ncompletion_conditions:\n  - `python3 -I scripts/format-python.py --check` checks exactly the six root targets and the generated command the three managed targets with Ruff 0.15.7 and only the paired ruff-format.toml, fails on unformatted, missing or extra targets, a wrong Ruff version or malformed settings, and writes nothing.\n  - --write requires the live task-worktree guard and explicit file operands, checks every operand against the fixed target inventory and rejects symlink escapes before the first write, and one invalid operand prevents every write.\n  - After formatting, all six targets pass --check and a second --write pass changes no byte; a committed pre-format fixture formatted by the real Ruff keeps ast.dump, comment tokens and string values unchanged.\n  - Root required lint and generated CI run the check through python3 -I, both allowlists admit only that --check form, format-python.py is session-serial like lint-python.py, and the change-aware selector behavior is unchanged.\n  - Paired entrypoints, ruff-format.toml and format-targets.json are registered and byte-equal under the documented mapping, the lint-only ruff.toml is unchanged, and the grammar block and both check-codex-toml.py copies stay aligned.\n  - A real Copier update installs the managed formatter, its settings and the formatted managed targets while preserving product code, product formatter and dependency settings, project-owned policy and previously required validation.\ncompletion_witness_map:\n  - {"condition_sha256":"sha256:6421cfcb8bb512d768ddd79e927014a61cc87eecb35b3b5344e461fa1b0a3665","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:39649b5da35a99384b10cff851a00e070b3e7425cf69a6522178ecc4140cd4ce","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:bbc67ecffbf84cf9f1ad3b729316a3ac30b60006ccf9208cd4c7fc89b3e40699","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:7626d90fc43f0c92c5b00720c3990e1c0e6b558d679a377f36883e1e0250cd59","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:4ac52444a7c9da13ecb31f6dcac5f0bf96904c60f840c37c785e2eafba368cd1","witness":"python3 scripts/check-copier-template.py"}\n  - {"condition_sha256":"sha256:aedab337f81e8e8519c8e9668e0b7fc4f24c4ba2bd9de48d906fa2e547579049","witness":"tests/copier-update.sh --require-copier"}\nwrite_scope:\n  - tools/python-quality/ruff-format.toml\n  - template/.project-agent-workflow/tools/python-quality/ruff-format.toml\n  - tools/python-quality/format-targets.json\n  - template/.project-agent-workflow/tools/python-quality/format-targets.json\n  - scripts/format-python.py\n  - template/.project-agent-workflow/scripts/format-python.py\n  - scripts/check-codex-toml.py\n  - template/.project-agent-workflow/scripts/check-codex-toml.py\n  - scripts/render-plan-overview.py\n  - template/.project-agent-workflow/scripts/render-plan-overview.py\n  - scripts/validate-changes.py\n  - template/.project-agent-workflow/scripts/validate-changes.py\n  - scripts/lint-project-workflow.sh\n  - template/.github/workflows/project-agent-workflow.yml\n  - scripts/plan_validation_commands.py\n  - template/.project-agent-workflow/scripts/plan_validation_commands.py\n  - scripts/parallel-plan-state.py\n  - template/.project-agent-workflow/scripts/parallel-plan-state.py\n  - scripts/project_workflow/copier_inventory.py\n  - scripts/check-copier-template.py\n  - tests/test-validation-tools.py\n  - tests/validation_tools/python_format.py\n  - tests/validation_tools/generated.py\n  - tests/validation_tools/plan.py\n  - tests/validation_tools/worktrees.py\n  - tests/fixtures/python-format/unformatted-source.txt\n  - references/validation.md\n  - template/.project-agent-workflow/docs/agent/SPEC_VALIDATION.md.jinja\n  - tests/copier-update.sh\n  - tests/fixtures/orchestration/copier-update-source-inventory.txt\npreservation_scope:\n  - none\ncontext_files:\n  - AGENTS.md\n  - scripts/AGENTS.md\n  - tests/AGENTS.md\n  - scripts/lint-python.py\n  - tools/python-quality/ruff.toml\n  - docs/plan/checked/2026/09/16-31/353-enforce-bounded-python-lint.md\nrequired_specs:\n  - docs/agent/SPEC_PLAN_WORKFLOW.md\n  - docs/agent/SPEC_SECURITY.md\n  - references/validation.md\n  - references/orchestration.md\n  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md\n  - docs/agent/SPEC_USER_COMMUNICATION.md\nfocused_validation:\n  - python3 tests/test-validation-tools.py\n  - python3 scripts/check-copier-template.py\n  - tests/copier-update.sh --require-copier\nvalidation:\n  - scripts/lint-project-workflow.sh\n  - tests/smoke.sh\nacceptance:\n  - A contributor can apply the agreed Python format mechanically and detect drift locally or in CI, with an idempotent change confined to the selected files and no behavior or project-owned content changes.\nvalidation_witness_schema: 1\nvalidation_witness_map:\n  - {"acceptance_sha256":"sha256:c4cef9d8d978fe1dc05c122cf8f3f1ac7c25980e5997184c8279c5f6681ac151","stage":"focused","witness":"python3 tests/test-validation-tools.py"}\nintegration_gates:\n  - docs/plan/checked/2026/09/16-31/353-enforce-bounded-python-lint.md\nchecked_summary_ja: \xe6\xa4\x9c\xe8\xa8\xbc\xe7\x94\xa8Python\xe3\x82\xb9\xe3\x82\xaf\xe3\x83\xaa\xe3\x83\x97\xe3\x83\x886\xe4\xbb\xb6\xe3\x81\xae\xe6\x9b\xb8\xe5\xbc\x8f\xe3\x82\x92Ruff\xe3\x81\xa7\xe7\xb5\xb1\xe4\xb8\x80\xe3\x81\x97\xe3\x80\x81\xe6\x95\xb4\xe5\xbd\xa2\xe6\xbc\x8f\xe3\x82\x8c\xe3\x82\x92\xe3\x83\xad\xe3\x83\xbc\xe3\x82\xab\xe3\x83\xab\xe3\x81\xa8CI\xe3\x81\xa7\xe6\xa4\x9c\xe6\x9f\xbb\xe3\x81\x99\xe3\x82\x8b\xe3\x80\x82\n\n## Decisions\n\n- Run this plan before plan 365. It needs only plan 353\'s Ruff installation, and the two plans share their validation wiring files, so they execute serially.\n- Implement parent-direct with the existing execution ledger, adversarial preflight and independent-review gates. Keep the authoritative commands scripts/lint-project-workflow.sh and tests/smoke.sh; their content gains the format check, their invocation does not change.\n- Store format settings in a separate paired tools/python-quality/ruff-format.toml: required-version ==0.15.7, line length 88, four-space indentation, double quotes, LF line endings, target Python 3.11, preview off and docstring-code formatting off. Leave the lint-only ruff.toml and scripts/lint-python.py unchanged, because lint-python.py requires that file to equal its fixed settings.\n- Invoke Ruff only with --config pointing at ruff-format.toml, resolve it through sysconfig as lint-python.py does, launch every caller with python3 -I, and keep format-python.py standard-library only.\n- Store the explicit paired target lists in format-targets.json. The generated targets are the three managed .project-agent-workflow/scripts files.\n- --check is the read-only default. --write requires the existing task-worktree guard plus explicit file operands that are all preflighted against the target inventory before the first write; no implicit full-set write exists.\n- Protect the shared active plan index grammar block in both validate-changes.py copies with `# fmt: off` before its start marker and `# fmt: on` after its end marker. This is the only permitted non-formatter edit in the targets; the block bytes stay identical to the other ten sources.\n- Apply only formatter output to the targets otherwise. Keep imports, logic and existing suppressions, and keep Jinja sources, plan records, recorded evidence and downstream product files outside formatting.\n- Record the one-time equivalence of the six real targets in Validation Notes from a throwaway comparison of pre-format and formatted ast.dump, comment tokens and string values; the durable test uses the committed pre-format fixture.\n\n## Tasks\n\n- [ ] Resolve plan 353\'s checked archive, rerun the Ruff check and the fmt: off prototype on the six targets at the current HEAD, and capture their pre-format bytes outside the repository.\n- [ ] Add the paired ruff-format.toml and format-targets.json files and the paired format-python.py entrypoints.\n- [ ] Wire the check into root required lint, the generated workflow and both allowlists as a python3 -I --check form, and register format-python.py in both session-serial command lists.\n- [ ] Add the fmt: off/on markers around both grammar blocks, apply the formatter to the six targets, verify equivalence and a zero-diff second pass, and record the result in Validation Notes.\n- [ ] Add PythonFormatTest: real Ruff on the committed pre-format fixture, the real targets and rendered managed targets; missing and extra targets, paths outside the inventory, symlink escapes, mixed valid and invalid write requests with no partial writes, wrong versions and malformed settings.\n- [ ] Register every new file and mirror relation in the inventory and template checker, extend the generated-layout and plan-command tests, and update root and generated validation guidance.\n- [ ] Extend the update-source inventory and real update scenarios, reading the whole v1.4.5 migration guardian rule in references/orchestration.md before running the update suite.\n- [ ] Review the tooling change and the formatted source as distinct parts, run the focused checks, then the full validation suite once, and publish through the ordinary lifecycle.\n\n## Validation Notes\n\n- Pre-activation review at d61b41e: the original plan depended on plan 365 without needing its output, put format settings into the lint-only ruff.toml that lint-python.py rejects, and would have broken the grammar-block alignment. Those three points are resolved above.\n',
    368: b'# Generate evidence-bound project diagrams and refresh configured artifacts before plan completion\n\nstatus: backlog\nprimary_invariant: A configured diagram is rendered only from graph data whose every node and edge cites a current source digest, a refused render leaves prior output byte-identical, and an unconfigured project completes plans exactly as before.\ntask_types:\n  - template_workflow\n  - skill_authoring\n  - planning_docs\nreview_class: A\nhuman_design_required: no\nhuman_approval_status: not_required\nimplementation_tier: 2\nimplementation_risk: ordinary\nimplementation_ambiguity: ordinary\nplan_purpose: implementation\nfeasibility_evidence:\n  - {"evidence":"Both complete-plan.sh copies already run an optional check guarded by the presence of its script (scripts/referent-contract.py) before the ready transition, and tests such as tests/root-plan-lifecycle.sh copy complete-plan.sh alone into fixtures, so an artifact check that is a no-op when its script or configuration is absent keeps those fixtures valid.","kind":"existing_mechanism"}\n  - {"evidence":"docs/agent/** is seeded_project_owned in ownership.yaml, so a template/docs/agent/project-artifacts.json.jinja seed is preserved on update, and .agent-artifacts/ is ignored by template/.gitignore.jinja.","kind":"existing_mechanism"}\n  - {"evidence":"Checked plan 107 registered a vendored skill through ownership.yaml, both validate-copier-update.py copies, copier_inventory.py, check-root-agent-policy.py, check-copier-template.py, assert-generated-semantics.py, smoke.sh, copier-update.sh and the update-source inventory.","kind":"existing_mechanism"}\n  - {"evidence":"tests/test-validation-tools.py imports test modules from tests/validation_tools/ and is an admitted validation command, so the artifact tests need no new allowlist entry.","kind":"existing_mechanism"}\ncompletion_conditions:\n  - project-artifacts.py render writes a Mermaid flowchart for kind concept and an erDiagram for kind relational from graph JSON whose every node and edge cites a repository path and SHA-256, deterministically and by atomic replacement.\n  - A stale or missing citation, an absolute, traversing, symlinked or out-of-root path, or malformed graph data refuses the render and leaves the prior output byte-identical.\n  - complete-plan.sh runs project-artifacts.py check before the ready transition only when the script and the project configuration exist and enable an artifact; a stale configured artifact stops completion, and an absent or empty configuration changes nothing.\n  - Root and generated project-artifacts skills, bridge and specification stay aligned, the generated configuration seed defaults to no artifacts, and the root skill set passes parity.\n  - Every new managed file is registered in the inventory and ownership records, and the template checker passes.\n  - A real Copier update installs the project-artifacts additions and preserves an edited project-owned artifact configuration and existing workflow behavior.\n  - Both validation-command allowlists admit `python3 tests/test-web-demo-live.py` as a plain Python test entrypoint and still refuse every other new form.\ncompletion_witness_map:\n  - {"condition_sha256":"sha256:8735b3e81ecf94d2452fc0f6e45ed89a5a2ca4be0b1fba893d94bcc4fa6d3d1d","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:50c7cf84047c1a1dea61ec41a769151a78530da5a9e02b6735c50eba45d14971","witness":"python3 tests/test-validation-tools.py"}\n  - {"condition_sha256":"sha256:2f2d3e9faab1aacc3abd61c7d4731cdea3d6b964d8c471aee901c768847c75fe","witness":"tests/root-plan-lifecycle.sh"}\n  - {"condition_sha256":"sha256:c2875cb04a651ff2704dc07b1c868dca8d4ab039c603838938fcbbb30ad438b8","witness":"python3 scripts/check-root-agent-policy.py"}\n  - {"condition_sha256":"sha256:2159ad317e2cfb6583816c5c07d167c6530205f28bbaec9132fff4c1849d625d","witness":"python3 scripts/check-copier-template.py"}\n  - {"condition_sha256":"sha256:6930da986db843c879632e8f0ca96674388a6d221033d1f9504604efbc0fd902","witness":"tests/copier-update.sh --require-copier"}\n  - {"condition_sha256":"sha256:5740326496a03205b2137f4e73a7ec7828905f5b9f8e774bdc1a6fad927200d5","witness":"python3 tests/test-validation-tools.py"}\nwrite_scope:\n  - scripts/project-artifacts.py\n  - template/.project-agent-workflow/scripts/project-artifacts.py\n  - docs/agent/SPEC_PROJECT_ARTIFACTS.md\n  - template/.project-agent-workflow/docs/agent/SPEC_PROJECT_ARTIFACTS.md\n  - tests/validation_tools/project_artifacts.py\n  - template/docs/agent/project-artifacts.json.jinja\n  - docs/agent/spec-index.yaml\n  - template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja\n  - .codex/skills/project-artifacts/SKILL.md\n  - .codex/skills/project-artifacts/agents/openai.yaml\n  - .codex/skills/project-artifacts/references/configuration.md\n  - template/.project-agent-workflow/skills/project-artifacts/SKILL.md\n  - template/.project-agent-workflow/skills/project-artifacts/agents/openai.yaml\n  - template/.project-agent-workflow/skills/project-artifacts/references/configuration.md\n  - template/.agents/skills/project-artifacts/SKILL.md\n  - scripts/complete-plan.sh\n  - template/.project-agent-workflow/scripts/complete-plan.sh\n  - tests/root-plan-lifecycle.sh\n  - scripts/lint-project-workflow.sh\n  - scripts/plan_validation_commands.py\n  - template/.project-agent-workflow/scripts/plan_validation_commands.py\n  - README.md\n  - template/.project-agent-workflow/README.md\n  - template/.project-agent-workflow/ownership.yaml\n  - scripts/validate-copier-update.py\n  - template/.project-agent-workflow/scripts/validate-copier-update.py\n  - scripts/project_workflow/copier_inventory.py\n  - scripts/check-copier-template.py\n  - scripts/check-root-agent-policy.py\n  - tests/assert-generated-semantics.py\n  - tests/smoke.sh\n  - tests/copier-update.sh\n  - tests/fixtures/orchestration/copier-update-source-inventory.txt\n  - tests/test-validation-tools.py\npreservation_scope:\n  - none\ncontext_files:\n  - AGENTS.md\n  - scripts/AGENTS.md\n  - tests/AGENTS.md\n  - copier.yml\n  - docs/plan/checked/2026/09/01-15/107-complete-natural-japanese-copilot.md\nrequired_specs:\n  - docs/agent/SPEC_PLAN_WORKFLOW.md\n  - docs/agent/SPEC_SECURITY.md\n  - docs/agent/SPEC_SKILL_AUTHORING.md\n  - docs/agent/SPEC_REFERENT_FIRST.md\n  - references/orchestration.md\n  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md\n  - docs/agent/SPEC_USER_COMMUNICATION.md\nfocused_validation:\n  - python3 tests/test-validation-tools.py\n  - tests/root-plan-lifecycle.sh\n  - python3 scripts/check-root-agent-policy.py\n  - python3 scripts/check-copier-template.py\n  - tests/copier-update.sh --require-copier\nvalidation:\n  - scripts/lint-project-workflow.sh\n  - tests/smoke.sh\nacceptance:\n  - Changed specifications or data structures produce evidence-bound conceptual Mermaid diagrams and ER diagrams where a relational model applies; stale evidence and unsafe paths refuse without overwriting prior output.\n  - Root and generated skills, ownership, routing and completion wiring remain aligned; Copier copy and update preserve project-owned configuration and existing workflow behavior.\nvalidation_witness_schema: 1\nvalidation_witness_map:\n  - {"acceptance_sha256":"sha256:9ab18d3632eaa400788b035f86dde7d3d2b12f8f0270cf1e31758914c702dd71","stage":"focused","witness":"python3 tests/test-validation-tools.py"}\n  - {"acceptance_sha256":"sha256:96ea69c75ea5f16a959af889e6a4e161abb7b8982bf7f583d7c24839c53fc4e2","stage":"focused","witness":"tests/copier-update.sh --require-copier"}\nchecked_summary_ja: \xe4\xbb\x95\xe6\xa7\x98\xe3\x81\xa8\xe3\x83\x87\xe3\x83\xbc\xe3\x82\xbf\xe6\xa7\x8b\xe9\x80\xa0\xe3\x81\xae\xe5\xa4\x89\xe6\x9b\xb4\xe3\x81\xab\xe6\xa0\xb9\xe6\x8b\xa0\xe4\xbb\x98\xe3\x81\x8d\xe3\x81\xaeMermaid\xe5\x9b\xb3\xe3\x81\xa8ER\xe5\x9b\xb3\xe3\x82\x92\xe8\xbf\xbd\xe5\xbe\x93\xe3\x81\x95\xe3\x81\x9b\xe3\x80\x81\xe5\xae\x8c\xe4\xba\x86\xe5\x89\x8d\xe3\x81\xab\xe9\xae\xae\xe5\xba\xa6\xe3\x82\x92\xe6\xa4\x9c\xe6\x9f\xbb\xe3\x81\x99\xe3\x82\x8b\xe3\x80\x82\n\n## Decisions\n\n- Implement parent-direct because completion lifecycle and validation registration are parent-owned authority. Initialize an external execution ledger and obtain independent review before focused and authoritative validation.\n- Use the owner-selected trigger: specification and data-model changes refresh diagrams at task completion.\n- Seed a project-owned docs/agent/project-artifacts.json with schema_version 1 and an empty diagrams list. Each diagram names an id, a kind of concept or relational, a graph JSON path and a Mermaid output path, both under docs/diagrams/.\n- Agents write the graph JSON from the configured specifications; the script never infers concepts or ORM schemas. It verifies every citation digest, renders deterministic Mermaid, and replaces output atomically.\n- Keep graph JSON and Mermaid output reviewable in Git. Keep Stop hooks read-only and add no hook.\n- Make the completion check a no-op when the script or configuration is absent or lists no artifact, so existing fixtures and unconfigured projects complete unchanged.\n- Put the tests in tests/validation_tools/project_artifacts.py under tests/test-validation-tools.py instead of adding a new validation command.\n- Admit `python3 tests/test-web-demo-live.py` in both validation-command allowlists here, so the dependent Web demo plan 391 can declare its live witness before it starts. Plan 391 creates that file; running the entry earlier fails because the file is absent.\n- Register every new managed file the way checked plan 107 registered a vendored skill: ownership.yaml copier_managed bridge entries with the matching CURRENT_OWNERSHIP_SHA256 in both validate-copier-update.py copies, SOURCE_REQUIRED and GENERATED_REQUIRED entries, root skill parity in check-root-agent-policy.py, generated bridge assertions, smoke coverage and the versioned copier-update source inventory.\n\n## Tasks\n\n- [ ] Implement graph and configuration validation, citation freshness, path safety and atomic Mermaid rendering in the paired project-artifacts.py commands.\n- [ ] Add ProjectArtifactsTest with adversarial fixtures and register it in tests/test-validation-tools.py.\n- [ ] Wire the conditional check into both complete-plan.sh copies and extend tests/root-plan-lifecycle.sh for configured, stale and unconfigured cases.\n- [ ] Add the project-artifacts skill with its configuration reference, the root and generated specification, the spec-index route and the generated configuration seed.\n- [ ] Admit the plan 391 live-demo entry in both allowlists and extend the plan-command tests.\n- [ ] Register every new file and bridge, and update README script entries.\n- [ ] Extend the update-source inventory and real update scenarios, reading the whole v1.4.5 migration guardian rule in references/orchestration.md before running the update suite, and assert preserved project-owned bytes and existing validation.\n- [ ] Obtain independent review of the exact in-scope patch, run the focused checks, then the full validation suite once, and publish through the ordinary lifecycle without pushing.\n\n## Validation Notes\n\n- Pre-activation review at d61b41e split the original plan 368 into this plan and the three plans named in docs/plan/backlog/README.md, because its four features share no invariant, its write scope missed the registration files every comparable checked plan touched, and its node --test witnesses are not admitted validation commands.\n',
    425: b'# Discover the public OpenCode Go model list into a machine-local catalog and report model ids added or removed since the previous discovery\n\nstatus: backlog\nprimary_invariant: Discovery reads only the fixed public OpenCode Go model list without any credential after an exact per-call authorization, admits only bounded exact model ids, and changes nothing except one machine-local catalog outside the repository.\ntask_types:\n  - harness_evaluation\n  - external_services\n  - security\nreview_class: B\nhuman_design_required: no\nhuman_approval_status: not_required\nimplementation_tier: 2\nimplementation_risk: high\nimplementation_ambiguity: ordinary\nplan_purpose: implementation\nfeasibility_evidence:\n  - {"evidence":"An unauthenticated GET of https://opencode.ai/zen/go/v1/models on 2026-10-02 returned application/json shaped as object list with 43 data entries, each holding only id, object, created and owned_by; every created value was the same 1790951838, so the list carries no release date, protocol, price or data-use metadata.","kind":"bounded_prototype"}\n  - {"evidence":"The OpenCode Go documentation at https://opencode.ai/docs/go names https://opencode.ai/zen/go/v1/models as the source of the full model list and assigns each model to a chat/completions, responses or messages endpoint in a separate table.","kind":"existing_mechanism"}\n  - {"evidence":"SPEC_EXTERNAL_SERVICES.md authorizes for service opencode_go only inference.chat_completions at the fixed chat/completions URL, so listing needs its own documented read operation and exact target; require_typesafe_root_only in check-copier-template.py is the existing pattern for a root-only external-service rule.","kind":"existing_mechanism"}\n  - {"evidence":"opencode_go_transport.validate_model is the existing exact model-id check, scripts/agent-eval.py dispatches subcommands through one argparse entrypoint, and python3 tests/test-agent-eval.py is an allowlisted focused witness run by lint-project-workflow.sh.","kind":"existing_mechanism"}\ncompletion_conditions:\n  - agent-eval.py models discover authorizes opencode_go read models.list for exactly https://opencode.ai/zen/go/v1/models, then sends one GET with no credential, cookie or proxy; it refuses a redirect, a non-200 status, a body over 1 MiB, a shape other than a list object with a data array, a duplicate or inexact id and over 256 entries, and a denied authorization sends nothing.\n  - Discovery atomically replaces one mode-0600 catalog under the machine-local state directory outside every repository, recording each id with its first-seen and last-seen times and the SHA-256 of the fetched body, and prints the ids added and removed since the previous catalog; any refusal leaves the previous catalog byte-identical.\n  - Root SPEC_EXTERNAL_SERVICES.md documents the root-only operation models.list with read access, ordinary effect, the exact list URL and no credential, check-copier-template.py refuses a generated external-service file that names models.list, and evals/README.md documents discover.\n  - agent_eval_models.py is registered in the root source inventory and nothing under template/ changes.\ncompletion_witness_map:\n  - {"condition_sha256":"sha256:071f4027c5c9eef5debd42cf0f822b366f3983048b8dc778decc520d8242ae75","witness":"python3 tests/test-agent-eval.py"}\n  - {"condition_sha256":"sha256:3dbcc5ed9908eb2cf59438bd950cf63407e069300bdbe207a203eddc9a076341","witness":"python3 tests/test-agent-eval.py"}\n  - {"condition_sha256":"sha256:0a2c32fe098d4c3238a1c9124505226ee774db06d0fb421c74dff43773e7e79c","witness":"python3 scripts/check-copier-template.py"}\n  - {"condition_sha256":"sha256:a3a85c4ee96412c1dec5b8e27558ce47ad08d29453c9536c994c8db8738512fb","witness":"python3 scripts/check-copier-template.py"}\nwrite_scope:\n  - scripts/agent-eval.py\n  - scripts/project_workflow/agent_eval_models.py\n  - tests/test-agent-eval.py\n  - scripts/project_workflow/copier_inventory.py\n  - scripts/check-copier-template.py\n  - docs/agent/SPEC_EXTERNAL_SERVICES.md\n  - evals/README.md\npreservation_scope:\n  - none\ncontext_files:\n  - AGENTS.md\n  - scripts/AGENTS.md\n  - tests/AGENTS.md\n  - scripts/project_workflow/opencode_go_backend.py\n  - scripts/project_workflow/opencode_go_transport.py\n  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md\n  - scripts/check-external-service-policy.py\n  - docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md\nrequired_specs:\n  - docs/agent/SPEC_HARNESS_EVALUATION.md\n  - docs/agent/SPEC_EXTERNAL_SERVICES.md\n  - docs/agent/SPEC_SECURITY.md\n  - docs/agent/SPEC_AGENT_LOGGING.md\n  - docs/agent/SPEC_PLAN_WORKFLOW.md\n  - docs/agent/SPEC_USER_COMMUNICATION.md\n  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md\nfocused_validation:\n  - python3 tests/test-agent-eval.py\n  - python3 scripts/check-copier-template.py\nvalidation:\n  - scripts/lint-project-workflow.sh\n  - tests/smoke.sh\nacceptance:\n  - Listing the available OpenCode Go models needs no credential and writes nothing to any repository.\n  - New and removed model ids since the previous discovery are reported exactly, and a failed discovery never changes the catalog.\n  - The list operation is documented and usable only in this repository, and generated projects gain no model-listing rule.\nvalidation_witness_schema: 1\nvalidation_witness_map:\n  - {"acceptance_sha256":"sha256:da38728fa33bf9157acaa7387f734d806f149117ffc4773e01b8d5b6930c66cb","stage":"focused","witness":"python3 tests/test-agent-eval.py"}\n  - {"acceptance_sha256":"sha256:878171d22d49c3800d00832afb85a58157f8a8017fa73554f9e8872049d1b8ac","stage":"focused","witness":"python3 tests/test-agent-eval.py"}\n  - {"acceptance_sha256":"sha256:ff86782a4d81df47ad05943281dea48738b3bc9232b03582efb3583b64f4b95f","stage":"focused","witness":"python3 scripts/check-copier-template.py"}\nintegration_gates:\n  - docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md must reach a checked archive before this plan starts, because both plans change scripts/agent-eval.py and tests/test-agent-eval.py.\nchecked_summary_ja: OpenCode Go \xe3\x81\xae\xe5\x85\xac\xe9\x96\x8b\xe3\x81\xae\xe3\x83\xa2\xe3\x83\x87\xe3\x83\xab\xe4\xb8\x80\xe8\xa6\xa7\xe3\x82\x92\xe5\x8f\x96\xe5\xbe\x97\xe3\x81\x97\xe3\x81\xa6\xe3\x81\x93\xe3\x81\xae\xe6\xa9\x9f\xe6\xa2\xb0\xe3\x81\xa0\xe3\x81\x91\xe3\x81\xae\xe4\xb8\x80\xe8\xa6\xa7\xe3\x81\xab\xe4\xbf\x9d\xe5\xad\x98\xe3\x81\x97\xe3\x80\x81\xe5\x89\x8d\xe5\x9b\x9e\xe3\x81\x8b\xe3\x82\x89\xe3\x81\xae\xe8\xbf\xbd\xe5\x8a\xa0\xe3\x81\xa8\xe5\x89\x8a\xe9\x99\xa4\xe3\x82\x92\xe5\xa0\xb1\xe5\x91\x8a\xe3\x81\x99\xe3\x82\x8b\xe3\x80\x82\n\n## Decisions\n\n- Keep the whole model-evaluation series root-only like the agent-eval controller; the generated template gains nothing.\n- Use only the public list endpoint without the plan credential, because it answered without authentication; the catalog proves only what the gateway lists, not what the subscription admits, and the plan says so in the README.\n- Store the catalog under ~/.local/state/project-agent-workflow/model-catalog/opencode-go.json with a lock, never under the repository, and inject the state root and the fetcher in tests.\n- Treat the fetched body as untrusted: bounded bytes, strict JSON with duplicate-key refusal, exact shape, exact ids; ignore created because it is not a release date.\n\n## Tasks\n\n- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.\n- [ ] Add the models.list section to root SPEC_EXTERNAL_SERVICES.md and its root-only template guard.\n- [ ] Implement discover with the authorization call, bounded fetch, strict parsing, atomic catalog and diff output.\n- [ ] Add fake-fetcher cases for success, additions and removals, redirect, status error, oversize, malformed and duplicate entries, invalid ids, denied authorization and unchanged catalog on failure; document discover in evals/README.md.\n- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.\n\n## Validation Notes\n\n- Owner instruction on 2026-10-02, \xe3\x80\x8c\xe6\x8f\x90\xe6\xa1\x88\xe3\x81\xae\xe6\x96\xb9\xe9\x87\x9d\xe3\x81\xa7\xe3\x83\x97\xe3\x83\xa9\xe3\x83\xb3\xe3\x82\x92\xe4\xbd\x9c\xe6\x88\x90\xe3\x81\x9b\xe3\x82\x88\xe3\x80\x82\xe3\x80\x8d, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.\n- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.\n',
}
ORIGINAL_PLAN_DIGESTS = {
    366: 'sha256:e4a2f2f01ca2d5a157c5833bad0da3912fe2902641e6e4905f3142c8165b6d8c',
    368: 'sha256:c3ac58abc9e07230415084d36b804cdc50858454f8e4a8985a9b4693c2f0cd99',
    425: 'sha256:d8e2a40acd304ffd2ac85f86c33b2a53c343529a570b2f4c6deb2d19fa504460',
}


class MemberSnapshotsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(ROOT / "scripts/project_workflow/member_snapshots.py", "member_snapshots_tests")
        cls.a = cls.module.a
        # Stage D-5R B4 (#136): the template planlib retired with the
        # template plan machinery. The fixture parser is the pinned
        # v1.6.0 bytes under tests/fixtures/member-snapshots/ — the
        # parser a member snapshot of that era contains — so this
        # class no longer depends on any live planlib.
        cls.planlib = load_module(ROOT / "tests/fixtures/member-snapshots/planlib.py", "member_snapshot_fixture_planlib")
        # Stage D-5R B5 retired the root wrapper; the snapshots are
        # built with the era initial_state, so the state module is the
        # pinned wrapper/core pair beside the fixture planlib
        # (Amendment 11).
        cls.state = load_module(ROOT / "tests/fixtures/member-snapshots/plan-execution-state.py", "member_snapshot_fixture_state")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="member-snapshot-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.run_git("init", "-q", "-b", "dev")
        self.run_git("config", "user.name", "Offline fixture")
        self.run_git("config", "user.email", "fixture@example.invalid")
        self.run_git("remote", "add", "origin", "https://example.invalid/offline-snapshot-fixture")
        self.plans = {}
        names = {366: "format-initial-python-validation-tools", 368: "generate-evidence-bound-project-diagrams",
                 425: "discover-opencode-go-models-into-a-local-catalog"}
        for number, slug in names.items():
            raw = ORIGINAL_PLAN_BYTES[number]
            self.assertEqual(self.a.digest(raw), ORIGINAL_PLAN_DIGESTS[number])
            path = f"docs/plan/active/{number}-{slug}.md"
            self.write(path, raw)
            plan = self.planlib.parse_manifest_text(raw.decode())
            self.plans[number] = (path, raw, plan)
            for relative in plan["required_specs"]:
                # The historical plans declare the workflow spec by its
                # pre-rename name; it shipped as SPEC_PRESERVED_PLANS.md
                # (#136 D-4 B5) until the root copy retired in D-5R B3
                # and the template copy in B4. Resolve the source
                # lookup only — the fixture keeps the declared path,
                # plan bytes, and digests untouched — and fall back to
                # the pinned fixture bytes (stage D-5R B4, Amendment 7)
                # when no live tree ships the spec under either name.
                source = ROOT / relative
                if not source.exists() and Path(relative).name == "SPEC_PLAN_WORKFLOW.md":
                    source = ROOT / (relative[: -len("SPEC_PLAN_WORKFLOW.md")]
                                     + "SPEC_PRESERVED_PLANS.md")
                if not source.exists() and Path(relative).name == "SPEC_PLAN_WORKFLOW.md":
                    source = ROOT / "tests/fixtures/member-snapshots/SPEC_PRESERVED_PLANS.md"
                self.write(relative, source.read_bytes())
            for relative in plan["write_scope"]:
                if not (self.repo / relative).exists():
                    self.write(relative, b"offline product fixture\n")
            for command in plan["focused_validation"] + plan["validation"]:
                for token in command.split():
                    if "/" in token and not (self.repo / token).exists():
                        self.write(token, b"# offline reference fixture; never executed\n")
        for relative in ("scripts/plan-execution-state.py", "scripts/execution-state-core.py",
                         "scripts/plan_validation_commands.py"):
            # The wrapper retired at the root in stage D-5R B5; the
            # fixture keeps its historical path and writes the pinned
            # era bytes (see setUpClass). The core is pinned beside it:
            # the era wrapper binds the era core's full surface (incl.
            # admit_maintenance_reviewer_session), which the narrowed
            # live core no longer carries (round 7, Amendment 18). The
            # validation-command parser is pinned from the same source
            # commit: the historical plans' vectors name commands the
            # live allowlist no longer carries (round 9, Amendment 20).
            source = ROOT / "tests/fixtures/member-snapshots" / Path(relative).name
            self.write(relative, source.read_bytes())
        # The snapshot's parser sits at its historical template path,
        # with the pinned v1.6.0 fixture bytes (see setUpClass).
        self.write("template/.project-agent-workflow/scripts/planlib.py",
                   (ROOT / "tests/fixtures/member-snapshots/planlib.py").read_bytes())
        self.run_git("add", ".")
        self.run_git("commit", "-qm", "Explicit offline exact-plan fixture")
        self.source = self.run_git("rev-parse", "HEAD").strip()
        self.tree = self.run_git("rev-parse", "HEAD^{tree}").strip()
        self.bundle = self.base / "authority"
        self.authority = self.a.materialize(self.repo, self.bundle, self.source, "refs/heads/dev", "fixture-authority")

    def run_git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE).decode()

    def write(self, relative, data):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def request(self, number=366, *, suffix="one", tree=None):
        path, raw, plan = self.plans[number]
        ledger_path = self.base / (suffix + "-ledger.json")
        state = self.state.initial_state(run_id="offline-" + suffix, plan_path=path,
                                        plan_digest=self.a.digest(raw), source_head=self.source,
                                        invariant_digest=self.a.digest(plan["primary_invariant"].encode()),
                                        lifecycle_path=self.base / (suffix + "-lifecycle.json"),
                                        implementation_mode="parent_direct")
        self.a.write_new(ledger_path, self.a.canonical(state))
        value = {"schema_version": 1, "repository": str(self.repo), "destination": str(self.base / suffix),
                 "authority_bundle": str(self.bundle), "authority_digest": self.authority["manifest_digest"],
                 "accepted_commit": self.source, "accepted_ref": "refs/heads/dev",
                 "candidate_tree": tree or self.tree, "member_id": str(number),
                 "plan_path": path, "ledger_path": str(ledger_path),
                 "ledger_genesis_digest": state["genesis_digest"], "operation_id": "offline-" + suffix}
        request_path = self.base / (suffix + "-request.json")
        self.a.write_new(request_path, self.a.canonical(value))
        return self.module.request_record(request_path)

    def changed_tree(self, path, data):
        self.write(path, data)
        self.run_git("add", "--", path)
        return self.run_git("write-tree").strip()

    def test_exact_plans_preserve_raw_vectors_commands_and_explicit_roles(self):
        for number in (366, 368, 425):
            with self.subTest(number=number):
                path, raw, plan = self.plans[number]
                request = self.request(number, suffix="member" + str(number))
                before = Path(request["ledger_path"]).read_bytes()
                output = self.module.materialize(request)
                manifest = self.module.verified(request, output["manifest_digest"])
                self.assertEqual(manifest["plan"]["raw_digest"], self.a.digest(raw))
                for key in ("acceptance", "required_specs", "write_scope", "focused_validation", "validation"):
                    self.assertEqual(manifest["plan"][key], plan[key])
                self.assertEqual([item["raw"] for item in manifest["commands"]],
                                 plan["focused_validation"] + plan["validation"])
                self.assertEqual(Path(request["destination"]).joinpath("governing", path).read_bytes(), raw)
                self.assertEqual(Path(request["ledger_path"]).read_bytes(), before)
                self.assertIs(output["execution_authorized"], False)
                self.assertIs(output["member_write_admitted"], False)

    def test_own_spec_output_does_not_change_governing_or_fixed_validation(self):
        for number, path in ((366, "references/validation.md"), (425, "docs/agent/SPEC_EXTERNAL_SERVICES.md")):
            original = (self.repo / path).read_bytes()
            tree = self.changed_tree(path, b"candidate specification output\n")
            # Reset the unrelated previous member change before the next tree.
            if number == 425:
                self.run_git("reset", "-q", "HEAD", "--", "references/validation.md")
                tree = self.run_git("write-tree").strip()
            request = self.request(number, suffix="spec" + str(number), tree=tree)
            result = self.module.materialize(request)
            for role, expected in (("governing", original), ("validation", original),
                                   ("candidate", b"candidate specification output\n")):
                resolved = self.module.resolve(request, result["manifest_digest"], role, path)
                self.assertEqual(Path(resolved["path"]).read_bytes(), expected)

    def test_validation_entrypoint_candidate_is_data_and_other_member_live_edits_are_ignored(self):
        path = "tests/test-validation-tools.py"
        original = (self.repo / path).read_bytes()
        tree = self.changed_tree(path, b"candidate validator product\n")
        request = self.request(366, tree=tree)
        output = self.module.materialize(request)
        self.write(path, b"foreign live mutation\n")
        self.assertEqual(Path(self.module.resolve(request, output["manifest_digest"], "validation", path)["path"]).read_bytes(), original)
        self.assertEqual(Path(self.module.resolve(request, output["manifest_digest"], "candidate", path)["path"]).read_bytes(), b"candidate validator product\n")
        with self.assertRaises(ValueError):
            self.module.resolve(request, output["manifest_digest"], "governing", path)

    def test_outside_scope_and_symlink_candidate_refuse_before_storage(self):
        tree = self.changed_tree("foreign.txt", b"outside scope")
        request = self.request(tree=tree)
        with self.assertRaises(ValueError):
            self.module.materialize(request)
        self.assertFalse(Path(request["destination"]).exists())
        self.run_git("reset", "-q", "HEAD")
        path = self.plans[366][2]["write_scope"][0]
        (self.repo / path).unlink()
        (self.repo / path).symlink_to("/tmp/outside")
        self.run_git("add", "--", path)
        request = self.request(suffix="symlink", tree=self.run_git("write-tree").strip())
        with self.assertRaises(ValueError):
            self.module.materialize(request)

    def test_changed_manifest_blob_mode_and_unknown_files_refuse_without_deletion(self):
        for mutation in ("blob", "mode", "extra", "pin"):
            request = self.request(suffix=mutation)
            output = self.module.materialize(request)
            root = Path(request["destination"])
            target = root / "candidate" / self.plans[366][0]
            pin = output["manifest_digest"]
            if mutation == "blob":
                target.chmod(0o600)
                target.write_bytes(b"changed")
                target.chmod(0o400)
            elif mutation == "mode":
                target.chmod(0o600)
            elif mutation == "extra":
                (root / "foreign").write_bytes(b"retain")
            else:
                pin = "sha256:" + "0" * 64
            with self.assertRaises(ValueError):
                self.module.verified(request, pin)
            with self.assertRaises(ValueError):
                self.module.retire(request, pin)
            self.assertTrue(target.exists())

    def test_missing_published_snapshot_and_retired_tombstone_never_recreate(self):
        request = self.request()
        output = self.module.materialize(request)
        original = Path(request["ledger_path"]).read_bytes()
        self.module.retire(request, output["manifest_digest"])
        self.assertFalse(Path(request["destination"]).exists())
        self.assertTrue(self.module.retire(request, output["manifest_digest"])["retired"])
        with self.assertRaises(ValueError):
            self.module.materialize(request)
        self.assertEqual(Path(request["ledger_path"]).read_bytes(), original)
        other = self.request(suffix="missing")
        other_output = self.module.materialize(other)
        Path(other["destination"]).rename(self.base / "retained-moved-snapshot")
        with self.assertRaises(ValueError):
            self.module.materialize(other)
        with self.assertRaisesRegex(ValueError, "missing published snapshot cannot be retired"):
            self.module.retire(other, other_output["manifest_digest"])
        self.assertFalse(Path(other["destination"]).exists())

    def test_prepared_exact_recovery_and_missing_bound_stage_refusal(self):
        request = self.request()
        real = self.a.write_new
        failed = False
        def interrupt(path, data, mode=0o600):
            nonlocal failed
            if ".snapshot-stage" in str(path) and not failed:
                failed = True
                raise OSError("offline fault before first blob")
            return real(path, data, mode)
        with patch.object(self.a, "write_new", side_effect=interrupt), self.assertRaises(OSError):
            self.module.materialize(request)
        stage, _, _ = self.module.sidecars(Path(request["destination"]))
        bound = self.module.identity(stage)
        output = self.module.materialize(request)
        self.assertEqual(self.module.identity(Path(request["destination"])), bound)
        self.module.verified(request, output["manifest_digest"])
        other = self.request(suffix="stage-missing")
        failed = False
        with patch.object(self.a, "write_new", side_effect=interrupt), self.assertRaises(OSError):
            self.module.materialize(other)
        stage, _, _ = self.module.sidecars(Path(other["destination"]))
        stage.rename(self.base / "retained-stage")
        with self.assertRaises(ValueError):
            self.module.materialize(other)

    def test_partial_retirement_exact_resume_and_unknown_partial_refusal(self):
        request = self.request()
        output = self.module.materialize(request)
        real = os.unlink
        calls = 0
        def interrupt(path, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("offline deletion fault")
            return real(path, *args, **kwargs)
        with patch.object(self.module.os, "unlink", side_effect=interrupt), self.assertRaises(OSError):
            self.module.retire(request, output["manifest_digest"])
        self.assertTrue(self.module.retire(request, output["manifest_digest"])["retired"])

    def test_foreign_ledger_genesis_source_request_fifo_and_operation_arguments(self):
        request = self.request()
        for key, value in (("ledger_genesis_digest", "sha256:" + "0" * 64),
                           ("accepted_commit", "0" * 40), ("authority_digest", "sha256:" + "0" * 64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.module.materialize({**request, key: value})
        fifo = self.base / "fifo"
        os.mkfifo(fifo, 0o600)
        with self.assertRaises(ValueError):
            self.module.request_record(fifo)
        with self.assertRaises(SystemExit):
            self.module.main(["materialize", "--request", str(fifo), "--role", "candidate"])
        request_path = self.base / "invalid-request.json"
        self.a.write_new(request_path, self.a.canonical({**request, "schema_version": True}))
        with self.assertRaises(ValueError):
            self.module.request_record(request_path)

    def test_foreign_intent_lock_next_and_destination_are_retained(self):
        for kind in ("intent", "lock", "next", "destination"):
            request = self.request(suffix=kind)
            destination = Path(request["destination"])
            _, intent, lock = self.module.sidecars(destination)
            if kind == "destination":
                destination.mkdir(mode=0o700)
                target = destination / "foreign"
                target.write_bytes(b"retain")
            else:
                target = intent if kind == "intent" else lock if kind == "lock" else intent.with_name(intent.name + ".next")
                target.write_bytes(b"retain")
                target.chmod(0o644 if kind == "lock" else 0o600)
            with self.assertRaises(ValueError):
                self.module.materialize(request)
            self.assertEqual(target.read_bytes(), b"retain")

    def test_two_members_same_output_are_independent(self):
        path = "tests/test-validation-tools.py"
        first_tree = self.changed_tree(path, b"member A candidate\n")
        first = self.request(366, suffix="member-a", tree=first_tree)
        first_result = self.module.materialize(first)
        second_tree = self.changed_tree(path, b"member B candidate\n")
        second = self.request(368, suffix="member-b", tree=second_tree)
        second_result = self.module.materialize(second)
        self.assertEqual(Path(self.module.resolve(first, first_result["manifest_digest"], "candidate", path)["path"]).read_bytes(), b"member A candidate\n")
        self.assertEqual(Path(self.module.resolve(second, second_result["manifest_digest"], "candidate", path)["path"]).read_bytes(), b"member B candidate\n")
        self.assertEqual(Path(self.module.resolve(first, first_result["manifest_digest"], "validation", path)["path"]).read_bytes(), Path(self.module.resolve(second, second_result["manifest_digest"], "validation", path)["path"]).read_bytes())

    def test_partial_retirement_unknown_file_retained(self):
        request = self.request()
        output = self.module.materialize(request)
        with patch.object(self.module, "remove_tree", side_effect=OSError("offline retirement boundary")), self.assertRaises(OSError):
            self.module.retire(request, output["manifest_digest"])
        foreign = Path(request["destination"]) / "foreign"
        foreign.write_bytes(b"retain")
        with self.assertRaises(ValueError):
            self.module.retire(request, output["manifest_digest"])
        self.assertEqual(foreign.read_bytes(), b"retain")

    def test_sparse_oversized_request_and_bound_symlink_refuse(self):
        oversized = self.base / "oversized-request"
        with oversized.open("wb") as stream:
            stream.truncate(self.a.MAX_FILE + 1)
        oversized.chmod(0o600)
        with self.assertRaises(ValueError):
            self.module.request_record(oversized)
        request = self.request()
        output = self.module.materialize(request)
        target = Path(request["destination"]) / "candidate" / self.plans[366][0]
        target.unlink()
        sentinel = self.base / "sentinel"
        sentinel.write_bytes(b"retain outside snapshot")
        target.symlink_to(sentinel)
        with self.assertRaises(ValueError):
            self.module.retire(request, output["manifest_digest"])
        self.assertEqual(sentinel.read_bytes(), b"retain outside snapshot")

    def test_root_and_template_distribution_match(self):
        self.assertEqual((ROOT / "scripts/project_workflow/member_snapshots.py").read_bytes(),
                         (ROOT / "template/.project-agent-workflow/scripts/member_snapshots.py").read_bytes())
        self.assertEqual((ROOT / "scripts/member-snapshots.py").read_bytes(),
                         (ROOT / "template/.project-agent-workflow/scripts/member-snapshots.py").read_bytes())
