# Preserve literal timestamp help in the offline question-set CLI

status: checked
primary_invariant: Interpret percent signs only at the argparse timestamp-help boundary while preserving UTC parsing, bounded offline history, report verification and repository/credential isolation.
task_types:
  - planning_docs
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: low
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained actual3.14 full validation177bd59b exits1 with four question-set/process CLI failures before parse_args; confirmed diagnosis5be248bd and current main:642 bind raw TIMESTAMP_FORMAT to argparse help. Source521 is now accepted/published/retired4462b03; this separate fix follows ownerc7ca0ec3.","kind":"reproduced_defect"}
  - {"evidence":"TIMESTAMP_FORMAT also serves strftime:332 and strptime:337. Escape percent only in the existing help argument, not in that constant. Existing QuestionSetBuilderTest and ProcessRuntimeTest.test_actual_history_and_authority_clis_keep_credentials_and_ambient_git_out exercise actual CLI/report/verification/isolation.","kind":"existing_mechanism"}
completion_conditions:
  - On actual Python3.14, existing question-set behavior and the actual history/authority consumer pass with UTC cutoff, history/lineage, regeneration/tamper refusal and repository/credential isolation unchanged.
  - The actual build --help command succeeds on Python3.14 and displays the original literal UTC format without a traceback or doubled percent signs.
completion_witness_map:
  - {"condition_sha256":"sha256:c4475587478037888c93794fd03ad7bfa8953003d23cc4d3e9c28f510cf014d9","witness":"env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py QuestionSetBuilderTest ProcessRuntimeTest"}
  - {"condition_sha256":"sha256:ccc2ff47f2d07685df72a0348743c7c613e1b6d9e2f4ba9e76d741b124aa04f1","witness":"env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 scripts/build-plan-question-set.py build --help"}
write_scope:
  - scripts/build-plan-question-set.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - tests/validation_tools/question_set.py
  - tests/validation_tools/process_runtime.py
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - .github/workflows/ci.yml
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
focused_validation:
  - env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py QuestionSetBuilderTest ProcessRuntimeTest
  - env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 scripts/build-plan-question-set.py build --help
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The actual question-set CLI constructs and executes build/verify on Python3.14 without timestamp-help interpolation failure, preserving existing UTC cutoff grammar, bounded offline history, report regeneration/tamper refusal and repository/credential isolation; no production guard or outside-scope fixture changes.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:2f98696203160593669052c6c014ccd62e4e386be2ff68c3bce18a50b743d99d","stage":"focused","witness":"env UV_PROJECT_ENVIRONMENT=.agent-artifacts/py314 uv run --locked --no-python-downloads --python 3.14 python3 tests/test-validation-tools.py QuestionSetBuilderTest ProcessRuntimeTest"}
checked_summary_ja: 問題セットCLIのtimestamp helpを日時文法を保って修正する

## Decisions

- Escape percent signs only in argparse help; leave TIMESTAMP_FORMAT, datetime parsing/formatting, report data and verification unchanged.
- Keep the existing root-specific offline CLI root-only; introduce no generated counterpart, wrapper, new policy, retry or permanent wording test.
- Use the exact task own locked3.12 environment for both unchanged authoritative commands and a separate own locked3.14 environment for the declared focused consumer/help commands. Preserve all original3.14 failures; do not claim whole3.14 success or fold in the later shutdown fixture scope.
- Parent owns tracked writes, exact-target review/validation acceptance, lifecycle, commits and normal local publication/retirement. No remote push, account/provider change or old stopped-run replay.

## Tasks

- [x] Publish and retire checked authoring before implementation, then prepare the distinct bound plan checkout and own3.12 environment; carry prior accepted/history/unknown observations without new-run evidence credit.
- [x] Escape only the existing help argument and update CHANGELOG. Exercise the actual3.14 help surface and existing consumer regression commands before broad validation.
- [x] Complete parent preflight, necessary-review assessment and fresh exact-target independent review. Run both unchanged authoritative commands in the own3.12 locked environment; retain every failure and use existing diagnosis gates if needed.
- [x] Accept only the reviewed in-scope product, commit normally, complete/finalize, locally publish and retire the exact task checkout/branch. Reflect only evidence-scoped Issue facts, then proceed to the separate shutdown fixture goal.

## Validation Notes

- Pre-activation evidence: actual full3.14 failure177bd59b and confirmed diagnosis5be248bd are retained, not rerun for confirmation or reclassified as passes. Ownerc7ca0ec3 ordered this separate follow-up after Source521.
- Source521 accepted product99993c2d, normal closure/local publication4462b03, retirement6791a159 and actual Issue31 reflectionc87249f9 remain historical; no old route/review/validation receipt becomes current proof.
- Current known cumulative observations88corrections/11diagnoses/148formal/6reconstructions/160requests plus unknown history and eight retained obligations persist; Source478 refusal is never resent or rerouted.

- Checked authoring was normally published at266ba5a and its exact task checkout/branch retired. Its initial full-lint failure35a85e66, fresh independent diagnosis8d853072, unchanged-byte Git-index preparation80bf1b4f and later complete lint/smoke0 remain retained; authoring evidence supplies no product validation credit.
- The distinct managed implementation used normal adopted schema8 genesisb202948f, the canonical reviewer registry and a fresh real native route. The documented before-first-write execution gate passed0 before the initial two-path candidate; an earlier empty-target continuation-assessment request was refused and no correction event or counter was fabricated.
- Actual build --help on system3.14.4 and own3.12.10 displayed the original literal UTC format. Both exact declared actual3.14 focused commands passed; the selected existing consumer classes ran25 tests, preserving cutoff/history, readonly regeneration/tamper refusal and hostile ambient-Git/credential isolation.
- Exact target0a8f2eb6 received current-spec preflight and fresh native round1 clearance, REVIEW-VERDICT:none. Receipt session98d6e29c was admitted through the unchanged parent command and canonical registry; this does not attest provider/model identity or OS confinement.
- Both unchanged authoritative commands passed in the implementation task's own locked3.12 environment. The target-bound original-complete-authoritative-validation report and actual captures remain private. Normal two-file product commit06176167a497b41cf0896ef95b32b33433bac151 received the committed implementation_accepted event before lifecycle preparation.
- These closing checkboxes are provisional within the same unpublished normal completion/archive/publication transaction. The parent reports end-to-end completion only after actual local publication, exact task retirement and Issue readback; the parent goal remains open until then. No remote push or broad Issue completion is inferred.
- The original3.14 failures remain historical facts. The separately retained shutdown fixture goal still requires its own admitted scope and acceptance; this plan establishes no whole-runtime3.14 compatibility or measured productivity improvement.
