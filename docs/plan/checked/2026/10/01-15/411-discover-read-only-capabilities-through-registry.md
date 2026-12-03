# Discover read-only capabilities through the registry in skills, routing and Copier distribution

status: checked
implementation_mode: parent_direct
standing_continuation_authorization: 4回目のレビューまでの続行を承認する
replan_sources:
  - docs/plan/active/406-discover-read-only-capabilities-through-registry.md
replan_contract: docs/plan/replanned/contracts/406-discover-read-only-capability-registry-copier-preservation.json
successor_plans:
  - docs/plan/active/411-discover-read-only-capabilities-through-registry.md
inherited_acceptance_digests:
  - sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c
  - sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0
  - sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426
  - sha256:0f2aa0b08b8ce5b5075270f29fd79217bd0cfce1885217c44dac8f8953941adb
  - sha256:66465497df1b019a9452678898554cfb155cf7c0a1093d5737df21431e302e8f
integration_source_ids:
  - 406
primary_invariant: Root and generated installations discover read-only delegation through one provider-neutral skill and capability-based routing guidance, with a pre-write Copier bridge collision boundary, while default resolution, Codex routing, Sol review and every existing validation stay unchanged.
predecessor_plans:
  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md
  - docs/plan/checked/2026/10/01-15/405-seed-disabled-opencode-go-backend-configuration.md
  - docs/plan/checked/2026/10/01-15/401-adopt-pre-review-stopped-standing-quotation.md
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
  - {"kind":"existing_mechanism","evidence":"Checked plan 107 shipped natural-japanese with root and managed skill copies, generated bridges, ownership digest parity, reusable-skill checks and generated bridge assertions."}
  - {"kind":"existing_mechanism","evidence":"Checked plan 401 added adopt_stopped_standing_authorization for this exact 406 pre-review scope-drift stop, so schema-4 reconstruction can preserve the standing quotation without reopening the stopped ledger."}
  - {"kind":"existing_mechanism","evidence":"Copier already supports _skip_if_exists for project-owned root files; adding the exact generated bridge path gives the missing pre-write collision boundary while managed skill bodies remain updateable."}
completion_conditions:
  - Root and generated installations discover the capability-delegate skill through their bridges, and the skill tells the parent when to request a read-only capability, how to resolve it, how to invoke a native Codex profile result or read a process backend evidence artifact, and how to reject unsupported or failed dispatch.
  - Root and generated AGENTS instructions, spec-index routes and orchestration guidance route read-only helper requests by capability name, name no provider as a routing concept, and leave Codex routing and the Sol review role unchanged.
  - The helper cases of plan 404 and the configuration refusals of plan 405 pass together; with the seeded configuration every read-only capability resolves to its unchanged native Codex profile without a process, and an enabled repository_exploration implementation dispatches through the process path.
  - Versioned update sources include every managed file of plans 404 to 406; copy installs them, update preserves a pre-existing project-owned capability-delegate bridge before validators run, and neither path replaces project-owned policy or configuration bytes.
  - The ownership record, its digest in both validate-copier-update.py copies, the inventory and the mechanically rewritten counterparts stay aligned under the template checker.
completion_witness_map:
  - {"condition_sha256":"sha256:fd76caa984ea991928880f97371ed2bf688a53801ec4d1f2213870341be3ba5a","witness":"python3 scripts/check-root-agent-policy.py"}
  - {"condition_sha256":"sha256:2189c61f2a99d022c032c90f7407ae8c0fb40ab2914384d456328b82f422857e","witness":"python3 scripts/check-root-agent-policy.py"}
  - {"condition_sha256":"sha256:e2b307d20449b0e1e92180e3f31341088ece616bcae9360c29cbd9ddedaa97c3","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:cd8dfd6a9aa0d9a009b91e8d530b915d729d285bbe7ec52ab29c2a51ba5afa2f","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:3d0a51d802661121e14313008519306ae589a709e7a6dcef30513ec011ac2cb5","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - .codex/skills/capability-delegate/SKILL.md
  - .codex/skills/capability-delegate/agents/openai.yaml
  - .codex/skills/capability-delegate/references/worker-contract.md
  - .agents/skills/capability-delegate/SKILL.md
  - copier.yml
  - template/.project-agent-workflow/skills/capability-delegate/SKILL.md
  - template/.project-agent-workflow/skills/capability-delegate/agents/openai.yaml
  - template/.project-agent-workflow/skills/capability-delegate/references/worker-contract.md
  - template/.agents/skills/capability-delegate/SKILL.md
  - AGENTS.md
  - template/AGENTS.md.jinja
  - template/.project-agent-workflow/AGENTS.md.jinja
  - docs/agent/spec-index.yaml
  - template/.project-agent-workflow/docs/agent/spec-index.yaml.jinja
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - template/.project-agent-workflow/ownership.yaml
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - scripts/check-root-agent-policy.py
  - tests/assert-generated-semantics.py
  - tests/test-sandboxed-plan-worker.py
  - tests/smoke.sh
  - tests/copier-update.sh
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - docs/plan/checked/2026/09/01-15/107-complete-natural-japanese-copilot.md
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
  - docs/plan/checked/2026/10/01-15/401-adopt-pre-review-stopped-standing-quotation.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-root-agent-policy.py
  - python3 scripts/check-copier-template.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The orchestrator can invoke the shipped helper command with an exact Go model, bounded task and explicit repository input paths and receive an answer while retaining every adoption and validation decision.
  - A real isolated fixture proves source/ref/index bytes stay unchanged and the helper cannot obtain host credentials, run repository code, expand input paths through symlinks, load external plugins/MCP/skills or use a different provider.
  - The result records the requested backend/model and directly observed runtime identity separately, never upgrades a request to provider-execution evidence, and reports bounded failures including 429, timeout, error events and incomplete output.
  - Versioned Copier update sources include the new managed files and copy/update fixtures install them without replacing existing project-owned policy or configuration bytes.
  - The root/generated artifact inventory and mechanically rewritten counterparts for this plan stay aligned under the existing template checker.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:6a93344caf98fde95f6920a3db153727b5203c0bc6f8700503494d5c2c64b59c","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:2c6b904e8013fa92f54ad13d9707d3d2ad62ba0d96eca963e72e395529132af0","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:518cd64e6d0416977a47728c0c8c65705c78b4d993a7b86279942f16329a2426","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"acceptance_sha256":"sha256:0f2aa0b08b8ce5b5075270f29fd79217bd0cfce1885217c44dac8f8953941adb","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
  - {"acceptance_sha256":"sha256:66465497df1b019a9452678898554cfb155cf7c0a1093d5737df21431e302e8f","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - docs/plan/checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md
checked_summary_ja: 読み取り専用の委任を、能力の名前で要求する形でスキル、案内、Copier の配布に組み込む。

## Decisions

- Continue parent-direct from stopped source 406 only through this schema-4 successor; do not reopen the terminal source ledger or remove its standing continuation quotation.
- Keep the provider-neutral capability-delegate skill and route by capability name only; provider names remain backend configuration details.
- Add only the missing pre-write Copier collision boundary for `.agents/skills/capability-delegate/SKILL.md` through `copier.yml` `_skip_if_exists`; managed skill bodies and generated workflow files remain updateable.
- Keep the native `.codex/agents` profiles as the default implementation of each read-only capability, and keep Sol reserved for independent review.
- Keep Orca as transport metadata only; capability or backend selection grants Orca no review, validation, apply, publication or lifecycle authority.

## Tasks

- [x] Verify checked predecessors 389, 405 and 401, the credential-isolation gate 359, the source-406 lineage adoption, and unchanged native read-only resolution before product edits.
- [x] Add the capability-delegate skill, its worker-contract reference, UI metadata and the root and generated bridges.
- [x] Add the capability-based routing entry to root and generated AGENTS instructions, spec-index and orchestration guidance, and their checker markers.
- [x] Register the bridge in ownership.yaml, update the ownership digest in both validate-copier-update.py copies, extend skill parity and generated bridge assertions and smoke coverage.
- [x] Add the pre-write Copier preservation rule for a project-owned capability-delegate bridge and prove update preserves that bridge without weakening fixture grammar.
- [x] Run the combined helper and configuration cases, and exercise both the native-profile resolution under the seeded configuration and process dispatch under an enabled implementation.
- [x] Extend tests/fixtures/orchestration/copier-update-source-inventory.txt and tests/copier-update.sh so the versioned update source contains every managed file this plan adds, reading the whole v1.4.5 migration guardian rule in references/orchestration.md before running the update suite.
- [x] Obtain independent review of the exact in-scope patch and security cases, resolve findings within the existing budget, run focused checks, then the unchanged authoritative suites once, and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Reconstructed from stopped source 406 after checked plan 401 supplied the narrowly bounded stopped-standing-authorization adoption route. The owner instruction in this conversation is 「@docs/plan/active/406-discover-read-only-capabilities-through-registry.md について、作業が中断されたので、最後まで実装作業をせよ。」; it authorizes continuing implementation through this successor, not reopening the source ledger or changing the preserved acceptance items.
- Source 406 remains terminal `replan_required` for `scope_drift`; its rejected candidate and ledger evidence remain private outside the repository. This successor adds `copier.yml` solely for the pre-write bridge collision boundary that source 406 identified as outside its write scope.
- Product implementation commit 1165c3d8c76f0e957c874fe2910b7997dd1a8df3 adds the provider-neutral capability-delegate skill, root/generated bridges, capability-based routing guidance, ownership/inventory/checker coverage and the `_skip_if_exists` pre-write preservation rule for a project-owned capability-delegate bridge.
- Focused evidence passed: `python3 scripts/check-root-agent-policy.py`, `python3 scripts/check-copier-template.py`, `python3 tests/test-sandboxed-plan-worker.py` (322 tests), `PATH="$PWD/.venv/bin:$PATH" tests/copier-update.sh --require-copier`, and native resolution smoke `python3 scripts/run-read-only-worker.py repository_exploration --task 'Inspect the admitted policy without changing it.' --model glm-5.3 --input docs/agent/SPEC_SECURITY.md --backend-config docs/agent/opencode-go.json` returned `read_only_resolution` with `backend: codex`, `profiles: [repo_explorer]` and `process_started: false`.
- Before the Copier update suite, the full v1.4.5 validation-witness migration guardian rule in `references/orchestration.md` was read. The focused Copier suite passed with the preserved-bridge fixture updating managed files while preserving the pre-existing project-owned `.agents/skills/capability-delegate/SKILL.md` bytes.
- Independent read-only review `ReviewPacket plan-411 capability-delegate registry routing copier preservation` returned `REVIEW-VERDICT: none`; evidence summary confirmed the skip-if-existing preservation boundary, ownership digest parity, capability-only routing, native resolution and unchanged Sol/Orca authority boundaries.
- Authoritative validation passed once for the accepted patch through the task worktree's locked environment: `PATH="$PWD/.venv/bin:$PATH" scripts/lint-project-workflow.sh` and `PATH="$PWD/.venv/bin:$PATH" tests/smoke.sh`. No High, Medium or Low review findings remain.
