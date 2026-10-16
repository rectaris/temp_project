# Select existing checks and expose uncovered changes before formal validation

status: in_progress
primary_invariant: Early change-aware diagnostics deterministically select existing admitted checks with reasons and retain unknown coverage as full-validation obligations; they never authorize acceptance, bypass a stop, replace declared validation or change adopted execution authority.
task_types:
  - planning_docs
  - template_workflow
  - read_only_delegation
  - security
  - skill_authoring
  - task_worktrees
  - external_services
  - referent_first
  - japanese_prose
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Both validate-changes.py implementations already collect changed paths, deduplicate fixed structured commands, admit commands before execution and provide print-only/JSON results. Preserve their intentional root/generated syntax, normalization and security differences.","kind":"existing_mechanism"}
  - {"evidence":"Root check-root-agent-policy.py --include-holdout already enforces preflight reference prose and routing; check-copier-template.py and copier-update.sh cover installed ownership/protection and update consumers; existing validation-tools registrations cover this CLI and its generated counterpart.","kind":"existing_mechanism"}
  - {"evidence":"At published 79cb0cfc16da12bf2fd2f0de3578f075264f7aed the actual validate-changes.py --early --all --print-only --json exits 2. The prior accepted463 real all-change output selected syntax/lint/TOML only for its reference/distribution changes; original454 failure is not replayed.","kind":"reproduced_defect"}
  - {"evidence":"Existing extract_validation_commands, parse_validation_commands and canonical active-index readers can retain declared full validation without executing it as an early acceptance gate. Unknown project checks remain explicitly unresolved, never invented or treated as no checks.","kind":"existing_mechanism"}
completion_conditions:
  - An explicit --early operation on both existing change-aware CLIs selects existing admitted checks with source/path reasons, retains unknown coverage and does not change normal selection or command admission.
  - A new isolated same-class preflight notation violation is detected through the selected existing narrow checker before full formal validation, without weakening its rule or resuming historical failed runs.
  - The existing preflight reference and normative guidance actually invoke the existing diagnostic CLI after maintained state/operation checks and before broad validation; no new controller, registry or acceptance evidence format is added.
  - The behavior and guidance are distributed consistently to new and updated consumers; root-only checks are never invented for generated projects, and unresolved corresponding project validation stays required.
completion_witness_map:
  - {"condition_sha256":"sha256:0f26debbbf7ec3c9b39c0e86d25b908e3a34118c87f7bf721b896e25053603ff","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:acba6fb1e43612e952e3115bbd10793466a8c284a4aa326a5263f92199630ba7","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:22848d82f0b3067c46bebd5e51217e18d101857595721d331e2c7bd7d42e2f37","witness":"python3 scripts/check-root-agent-policy.py --include-holdout"}
  - {"condition_sha256":"sha256:8b6e52c9d10cd211f38d2b451cf194dec633406be699e93e9e2b2fa719943925","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/validate-changes.py
  - template/.project-agent-workflow/scripts/validate-changes.py
  - tests/validation_tools/changes.py
  - .codex/skills/decision-audit/references/implementation-preflight.md
  - template/.project-agent-workflow/skills/decision-audit/references/implementation-preflight.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - template/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/plan_validation_commands.py
  - template/.project-agent-workflow/scripts/plan_validation_commands.py
  - tests/validation_tools/support.py
  - docs/plan/checked/2026/10/16-31/463-centralize-owner-return-conditions-with-complete-routing-scope.md
  - docs/plan/checked/2026/10/16-31/460-connect-skills-to-adopted-current-work.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_SKILL_AUTHORING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
  - .codex/skills/natural-japanese/SKILL.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-root-agent-policy.py --include-holdout
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 今回と同じreferenceの記法違反を、既存の狭い検査で正式な全検証より前に検出できる。
  - 配布・CLI・規範文書の代表的な変更で、選ばれる既存検査と理由を示せる。
  - 対応が不明な変更を検査不要とせず、既存の保守的な全体確認へ残す。
  - 元の必須検証と失敗時の診断・受入境界を維持する。
  - 検出時点、遅い検証失敗と追加確認の負担を観測し、選択機能の完成だけで効率改善を断定しない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:62fdc093e61d266824458c631774b1817f973f24a0d10961e42dd308eddc898c","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:ce52584173d2142d2de3e8385b5fd3a39f89bf71239c07c332de0c3760289c4f","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:2cf5e4878faa19c0fcbf3dda4187e4cc83a5d0c2d8fe3d9602ab4d657d383feb","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:0c72544771e766224bb32e7184473d307d7c3679a9e4a736b8cebf9f4ec7c707","authoritative_only_reason":"Only the unchanged consumer suite establishes retained copy/update and project-owned validation behavior; focused selector/routing checks establish only their named predicates.","stage":"authoritative","witness":"tests/smoke.sh"}
  - {"acceptance_sha256":"sha256:830975a6e49d014c5ece6b496b4b4d9144421082e03a29cdd365138c61a0bcb6","authoritative_only_reason":"Actual declared authoritative operation records establish whether late failures remain; focused CLI probes alone cannot establish the late validation outcome or empirical efficiency.","stage":"authoritative","witness":"scripts/lint-project-workflow.sh"}
checked_summary_ja: 変更先に応じた既存検査と未対応を正式検証の前に示す

## Decisions

- Add an explicit --early option to the existing CLI, reusing actual changed paths and fixed admitted structured commands, existing JSON/print-only/results and deduplication. Preserve default mode, root/generated intentional differences, command allowlist and adopted executable closure; do not declare --early as a new formal validation command.
- Extend only existing selection correspondence, not a new registry. Use existing root normative/routing checks for preflight references, existing Copier ownership/protection/update checks for distribution, and established validation-tools caller registration for this CLI. Keep unproven caller correspondence uncovered rather than claiming a filename or syntax check proves runtime behavior.
- Expose selected command/path reasons, source registrations and unresolved coverage in existing results. Read current declared validation with existing extract/admission helpers; retain full checks separately from diagnostic execution. Missing project validation is explicitly unresolved, not an invented fallback or no-check success. No early result records formal validation, grants acceptance or permits effects against diagnosis/stop gates.
- Connect the operation in the existing state-aware preflight reference and its routed normative guidance, preserving accepted owner-return source paragraphs and plain Markdown prose. Existing skill triggers/UI purpose remain unchanged because this is an additional step within the same preflight workflow, not a new trigger or input class.
- Measure actual command outcomes, detection stage and elapsed diagnostic burden in ordinary results/evidence. Report whether actual subsequent focused/mandatory operations failed, but do not infer efficiency improvement from feature completion or compare unmatched workloads.
- Implement Tier2 serial parent-direct under adopted necessity-1 and controller60761972217e4aa8686213d2fa00bef02d474fe6. Preserve policy56c86465dd40110f0075ec9618ab1a66f2ac6684, historical stops/candidates/unknown consumption, native Markdown/UI exclusions and owner-reserved execution/production adoption. No push, PR, merge, release, credentials or payment change.

## Tasks

- [ ] Implement deterministic opt-in early selection and honest uncovered/full-validation reporting within both existing CLIs, preserving their normal-mode behavior and command refusals.
- [ ] Connect existing state-aware preflight and mirrored normative guidance; exercise real CLI normal/negative cases, representative distribution/CLI/norm paths, unknown coverage and fresh/update consumers without rewriting historical runs.
- [ ] Obtain genuine exact-final-target independent native review with the canonical reviewer registry; resolve findings through installed necessity-1 operations and pass every declared focused and unchanged authoritative command in this task worktree own locked environment.
- [ ] Record all five acceptance outcomes and actual burden/late-failure observations, commit exact scope, complete/archive normally and managed-publish locally with exact task checkout and temporary branch removed; continue the next authorized startable feature.

## Validation Notes

- Authority is the current development directive and its delegated unchanged-boundary methods/necessary files/formal revision/verification/review/correction/local publication. The candidate grants itself no permission; execution-controller or production adoption remains separately reserved.
- Issue34 latest actual authenticated read is 2026-10-15T09:12:29Z, retained in the direct author task. Full decision audit and sealed advisory referent contract stay outside numbered plans. All five original acceptance texts are retained verbatim.
- Treat original454 failures as established evidence, not a request to rerun them. Preserve original454/460/462 stopped ledgers, saved candidates/stashes, accepted455 repair, #33/#32/#39/#40 unit1 accepted products and remaining40 obligations unchanged.
- Early selection/execution is diagnostic only; use maintained current-work and existing effect-facing gates first. A diagnosis_required or other hold is not permission for additional validation or correction. Diagnostic success cannot replace any declared focused/authoritative operation or clearing review.
- Use actual root, fresh-generated and disposable Copier-update consumers with exact candidate source bytes. Reuse accepted copy/update fixture mechanisms and read the whole migration guardian before any applicable v1.4.5 step. Do not modify live installed projects or weaken protected/update-conflict checks.
- The full original acceptance remains one feature; unknown correspondence is retained, not dropped. Issue35 candidate extraction and remaining40 authorization mechanisms are not new prerequisites. No new permanent tests for wording, incidental defaults, copying, forwarding or tautological timing; behavior tests cover plausible consumer-visible failures.
