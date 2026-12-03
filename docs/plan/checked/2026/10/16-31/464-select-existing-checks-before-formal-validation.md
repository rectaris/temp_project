# Select existing checks and expose uncovered changes before formal validation

status: checked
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

- [x] Implement deterministic opt-in early selection and honest uncovered/full-validation reporting within both existing CLIs, preserving their normal-mode behavior and command refusals.
- [x] Connect existing state-aware preflight and mirrored normative guidance; exercise real CLI normal/negative cases, representative distribution/CLI/norm paths, unknown coverage and fresh/update consumers without rewriting historical runs.
- [x] Obtain genuine exact-final-target independent native review with the canonical reviewer registry; resolve findings through installed necessity-1 operations and pass every declared focused and unchanged authoritative command in this task worktree own locked environment.
- [x] Record all five acceptance outcomes and actual burden/late-failure observations, commit exact scope, complete/archive normally and managed-publish locally with exact task checkout and temporary branch removed; continue the next authorized startable feature.

## Validation Notes

- Authority is the current development directive and its delegated unchanged-boundary methods/necessary files/formal revision/verification/review/correction/local publication. The candidate grants itself no permission; execution-controller or production adoption remains separately reserved.
- Issue34 latest actual authenticated read is 2026-10-15T09:12:29Z, retained in the direct author task. Full decision audit and sealed advisory referent contract stay outside numbered plans. All five original acceptance texts are retained verbatim.
- Treat original454 failures as established evidence, not a request to rerun them. Preserve original454/460/462 stopped ledgers, saved candidates/stashes, accepted455 repair, #33/#32/#39/#40 unit1 accepted products and remaining40 obligations unchanged.
- Early selection/execution is diagnostic only; use maintained current-work and existing effect-facing gates first. A diagnosis_required or other hold is not permission for additional validation or correction. Diagnostic success cannot replace any declared focused/authoritative operation or clearing review.
- Use actual root, fresh-generated and disposable Copier-update consumers with exact candidate source bytes. Reuse accepted copy/update fixture mechanisms and read the whole migration guardian before any applicable v1.4.5 step. Do not modify live installed projects or weaken protected/update-conflict checks.
- The full original acceptance remains one feature; unknown correspondence is retained, not dropped. Issue35 candidate extraction and remaining40 authorization mechanisms are not new prerequisites. No new permanent tests for wording, incidental defaults, copying, forwarding or tautological timing; behavior tests cover plausible consumer-visible failures.
- Accepted product f122b675f374602ba6974d212851cc068950c16b binds the original eight-path saved candidate sha256:34159e5e8618c566157c7011e9f323d388e24f996ad1c6feb90f41990a0f17d3. The saved patch and live diff were byte-identical on resume. The existing Plan464 worktree resumed with its original owner after previous-writer exit; no replacement plan, execution ledger or reviewer registry was created. The closing lifecycle checkbox is provisional for this normal transaction; success requires managed publication and exact checkout/branch removal.
- Retained native requests v1/v2/v3 and their findings, three in-scope corrections and unknown historical consumption remain intact. Request v3 actually exited 1 with a Codex usage-limit refusal and became the matching capacity hold. On 2026-10-18 the existing Codex app-server account/rateLimits/read returned ordinaryUsageAllowed=true, primary usedPercent=1, no reached limit and no spend-control stop. Only that hold was released with authority_revalidated, bound to capacity-recovery-20261018.json under the existing external execution directory. No model turn, reset-credit consumption, purchase, login/account/backend change or permission expansion supplied recovery.
- The fresh v4 native deep_review helper had empty write scope and returned REVIEW-VERDICT: none for the entire unchanged final target. Its genuine turn-zero packet, actual tool reads and verdict passed the existing receipt gate and canonical reviewer registry. Manifest .agent-logs/issue34-final-review-464-v4/manifest.json retains transcript and hook sources; session digest sha256:7fb6b7c14ec85e9d450a4ef353f375e1e83587bff52a984cbc2743a9baf1ccd8. Named-profile execution and provider-resolved model identity remain not_observed. Totals for this execution are four actual review requests, three admitted results and three corrections; old counts are retained evidence, not reset authority.
- Acceptance 1: the actual isolated same-class reference notation violation was caught by the selected existing root checker before any broad validation; only that first diagnostic ran and exited 1. Final-source consumer evidence records 0.168 seconds for detection and 2.841 seconds for the normal diagnostic. The permanent CLI regression repeated this positive/negative behavior in the passing focused suite; no historical failed execution was resumed.
- Acceptance 2: the live --early --all --print-only --json selected normative, distribution/update and CLI caller checks with their registered source/path reasons. The ordinary --all --json operation passed separately with its original five checks. Both are additional diagnostic evidence, not substitutes for declared validation.
- Acceptance 3: unregistered normative/distribution paths and unavailable or symlinked check operands remain uncovered, with explicit non-selection where appropriate. Actual fresh/generated and updated CLI probes retain unknown changes and absent project validation, exit 2 for unresolved full validation and never invent root-only checks. The focused suite passed the corresponding conservative-coverage and symlink counterexamples.
- Acceptance 4: the original declared commands and operation/diagnosis boundaries stayed unchanged. Exact final-source fresh copy and isolated Copier update passed, including same-ref idempotence and project-owned product, skill bridge, policy and plan preservation. Existing consumer-v3/consumer-verification/verification-manifest.json reports verified/all_checks_passed; its triage owner is none and retry is never. Every recorded consumer input digest still matches the reviewed product. No live downstream project was updated.
- All declared focused commands actually passed on the final target in this task worktree through uv run --locked: python3 tests/test-validation-tools.py (239.023 seconds, output sha256:376f5de54050b94b009172d56377ac9011981653c5ac1d024f3c497c599e6dd2), python3 scripts/check-root-agent-policy.py --include-holdout (2.019 seconds), and python3 scripts/check-copier-template.py (46.430 seconds). The external focused_validation-v4.json capture binds this genesis, target, exact sequence and observed zero statuses.
- Acceptance 5: both unchanged authoritative commands actually passed on that same target: scripts/lint-project-workflow.sh (862.716 seconds, output sha256:4a7ee2fb76908e2c827e6b65747e09b49e68a478c61b2042a28ea122b033d095) and tests/smoke.sh (146.651 seconds, output sha256:2bb19b6a31ce61e70f30c25d5016a5e5199044bf1fe82b74b733f7d13442eecd). The parent-owned authoritative_validation-v4.json capture records the product operations rather than relabelling old diagnostics. No late formal failure occurred in this final run. Early diagnosis adds work, and unmatched workloads establish no comparative efficiency improvement.
- Validation used this exact task worktree's .venv, observed by validation-environment-v4.json, with TMPDIR=/var/tmp; no other checkout supplied its environment. Earlier accepted #33/#32/#39/#40 unit1 products and the remaining #40 obligations were not rebuilt or reclassified. Next owner-prioritized independent feature is Issue35; actual authenticated reads of Issues35/37/38 confirmed their retained requirements without making #40 completion a new prerequisite. No push, PR, merge, release, remote issue change, public link or routing change was performed.
