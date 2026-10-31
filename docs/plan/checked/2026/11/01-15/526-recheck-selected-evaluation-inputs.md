# Recheck selected evaluation inputs without unrelated tree copies

status: checked
primary_invariant: The existing evaluation recheck rederives its three frozen records from current selected inputs into a fresh parent-owned artifact directory, retaining exact bytes at the recorded freeze, selected-input and rewritten-record refusals, confined reads, unchanged default resolution and no unrelated evals or agent-document tree copy.
task_types:
  - planning_docs
  - security
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing root-only resolve validates selected inputs before writes and serializes three records before adding returned output location. Existing read_regular/_walk_components/_open_confined reject symlink ancestors and nonregular selected files. Reuse them and delete duplicate mirror dependencies.","kind":"existing_mechanism"}
  - {"evidence":"Published API11bd0f succeeds before unrelated FIFO and55aec5 fails after; CLI dbe572 becomes3ddc73 traceback. Copied-code092e5d succeeds with FIFO; dd8c97 preserves exact CLI refusal; b8b38a rejects selected-task drift; c7275f succeeds on restoration; f4f4be matches three default records at equal freeze. No model/provider or product writes.","kind":"bounded_prototype"}
completion_conditions:
  - Rechecking an unchanged selected experiment succeeds despite unrelated nonregular entries in evals or agent-document subtrees, without copying those unrelated trees or writing current selected inputs. Existing run, verify and compare use this shared recheck.
  - The three frozen records remain byte-equal to fresh derivation at the recorded freeze; changed selected definitions, fixtures, instructions/profile assets or rewritten stored records refuse. Component-wise no-follow bounded acquisition and separate trusted tool-root behavior remain enforced.
  - Normal resolve retains its default artifact path, exclusive creation and same three record bytes at equal inputs and freeze; only recheck selects fresh private output. Preserve actual unrun CLI refusal, frozen historical snapshots and root-only delivery without a new output flag or schema migration.
completion_witness_map:
  - {"condition_sha256":"sha256:89a9a991c4a3d7055dce52b1b06912be286dd9be8c97d2f667531a23d27192ba","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:0afbba10e95c3008127e70eecba8c6afeecb7c5eed5fbd8e97f31ff4dad1d1f0","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:10af45c362b55625286c89be700e03f8c878d340e33e3f76c0b37196a1d40bd5","witness":"python3 tests/test-agent-eval.py"}
write_scope:
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - tests/test-agent-eval.py
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_verification.py
  - docs/plan/checked/2026/11/01-15/525-observe-explicit-review-receipt-bytes.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-agent-eval.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Actual selected-experiment recheck ignores unrelated nonregular evals and agent-document entries, remains selected-input-nonmutating and uses the existing resolver for all consumers.
  - Default resolution, exact three-record derivation, selected-source and rewritten-record refusals, confined acquisition and actual pre-execution CLI refusal remain intact in the root-only evaluator.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:4e6d73eeb0f80e58572f25963ac0ed117f843980451d67892a5405be204700e0","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:c7d93aecf404919107aa258ff6c38a857751e834b84f0856e313833298470d86","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 指定した評価入力を全体コピーなしで再照合する

## Decisions

- Closed local advisory audit5651a8... selects optional parent-owned output_directory on the existing resolver. No public CLI flag. Remove old mirror helper, constant and mirror-only import; no FIFO exception or suppression. This is not independent semantic review.
- Conservative Tier2 full manifest, ordinary risk/low ambiguity, parent-direct implementation with two acceptance items. Existing root-only evaluation is intentionally not mirrored into templates; frozen historical read-only task source stays unchanged.
- Keep existing parsers, exact three-record comparison, recorded freeze and all selected-source/holdout refusals. Private output changes placement only, never schema, input authority or validation authority.
- Use the full existing evaluation suite with a consumer-visible regression. Never snapshot a FIFO with the existing all-file snapshot helper; compare bounded selected files/records. Prove actual API/CLI, genuine native route, exact-target independent review and original own-locked lint/smoke.
- Publish checked-authoring plan before distinct implementation checkout. Main owns admission, all product writes, canonical history, genuine review, validation acceptance, exact commits, normal archive/local publication/retirement and authorized Issue readback.
- Orca orchestrator completed two parallel read-only source queries for Issues14/23. Leads remain unadopted and clipped original tool inputs are not full provenance. Completed-role terminal closed. This coupled implementation remains serial without writable helpers.
- Retain adopted7501/B2 necessity-1, known88 corrections/10 diagnoses/142 formal reviews/6 reconstructions/154 requests plus unknown consumption and eight obligations. Preserve source522 stop and source478 retained_non_runnable cyber_policy refusal; never retry, rephrase, split, reroute or substitute refused operation/payload.
- No actual model matrix, new account/provider/backend, cgroup change, billing, controller adoption, code push/PR/merge/release or comparative efficiency claim. Issue15 lifecycle/statistics/real-Go and all other remaining conditions stay open.

## Tasks

- [x] Publish validated checked-authoring plan and retire its direct task; admit separate implementation worktree before product writes.
- [x] Apply bounded existing-resolver placement, remove obsolete mirror machinery, add genuine regression and update root-only docs/changelog.
- [x] Prove actual API/CLI, genuine native route and exact-target independent clearance; pass full focused suite and original own-locked lint/smoke; accept exact matching product commit.
- [x] Complete append-only lifecycle evidence, normal archive/local publication/retirement, proven Issue child checkboxes/readback and fresh next-goal reassessment.

## Validation Notes

- Fresh17-open inventory8a6f5535 after actual525 publication6f98cb2 and exact Issue31/17 readbacks retains broader unmet work. This implements a reproduced selected-evaluation failure, not a feasibility-only plan or whole-Issue15 completion.
- Exact direct authoring task cfb7f5 prepared from published6f98cb2 and synced own environment once. Product files remain unedited; two-file disposable feasibility happened outside numbered plans.
- Audit preserves pre-probe unknowns, actual parent guard mistake and refused draft/review transition attempts8a6a2c/08efcb. Same contract reopened275403, resealed4a1890 with unchanged referents, final draft5651a8 checked153a39 and advisory-closed2fa58b. Appended runtime evidence resolves only u-prototype.
- LSP references remain unavailable after observed -32601, not retried. Bounded static callers are root CLI and shared execution recheck; frozen historical copies stay unchanged. Existing component-wise no-follow acquisition remains authoritative.
- Authoring-only original own-environment `uv run --locked scripts/lint-project-workflow.sh` exited0 (0cc192dca2f829102e5f9df5f8987fe94b149d2f732dd018dcc015fd63c117be); `uv run --locked tests/smoke.sh` exited0 (ab11186aaaf1c86e0025f6c749199f28226f565cd637d53fdeb95bceb809424f). New plan and index were staged before the first original lint (c845a153...). Expected negative-fixture stderr and generated-fixture environment warnings are retained. These are authoring checks, not product acceptance or implementation validation.
- Published authoring f80391ef973a4420d546a236900e23a923788c0a through normal manager publication3fd71d...; its own direct checkout/temporary branch are absent. Distinct implementation preparation52fce1... created and synced only its own environment. New schema8 genesis2271d14c... was admitted2c0e8a... with the canonical reviewer registry and adopted necessity-1, without a legacy epoch or old-run reset.
- The first live execution gate correctly refused before the initial route08f399.... Genuine configured native route exited0, collected40afe1..., admitted4f1d49...; the same execution gate then passed5c89c8.... No product mutation preceded that clearance. This route is not a product review or provider-resolved guarantee.
- Actual product API with the preserved unselected pipe exited0 (7dadabfda39b69af589484689e197257150c33f05f66d366082185f62f1be5af). Actual CLI45ef5b... restored the exact original unrun exit/stdout/stderr rather than a traceback. The original three record digests stayed unchanged and runs remained absent. Actual default API51efa3... reproduced all three old records byte-for-byte at equal freeze, without an explicit output override.
- Complete original `uv run --locked python3 tests/test-agent-eval.py` passed137/0 (469540aed62b97cd8efca5dc4b5ff6e16d0035ada278c24b0805187ab7fcd0c1); canonical focused admission8392a1... and five-case exact-target preflighte35097... bind2f9fdfc49e8f1810af32b31dc3d5fd8f0b3ce1420c6b1ccb4e2700dedd97d59f. Existing selected-source and rebound frozen-record refusal coverage remains; the new regression retains exact selected records, runs, cases and input nonmutation with unrelated FIFOs.
- Parent necessity assessment8d8052... and exactly one formal reservation2d8a59... preceded review. Preparation7bf9d5... correctly refused the parent-owned declaration's0664 mode; only its permissions were hardened to0600 (d4e708...), with edaddfd5... bytes unchanged. The same reserved request then preparede6dfb4... with current journal-bound original focused bytes; no standalone before original was invented and no native product-review request was sent for that formatting refusal.
- Actual genuine native review exited0 and returned `REVIEW-VERDICT: none`; collection395508... and canonical admission2fd560... bind the same five-file target, nine ordered specifications and one runtime-proven reviewer session. Parent retains the real manifest and receipt; named-profile/provider-resolved identity and complete OS confinement remain unobserved. No additional formal review or correction was counted.
- Original own-environment `uv run --locked scripts/lint-project-workflow.sh` exited0 (84355efee63a01e6ab6057489c5c9c473b9f8ff3060ced1a2ae684bea36f65d1); `uv run --locked tests/smoke.sh` exited0 (2424baaa68589706f71ffe49fa10a401f9d1dc89a394586b6148b8a69b31b5f3). Canonical original authoritative report64b4fa... retains exact commands, outputs and intervals, including expected negative-fixture stderr, generated-environment warnings and fixture backend fallback.
- Exact five-path product a94d881d03ee09c90e17239da3cbb515162b3e27 was actually committed45caf9... and accepted e4f2de...; accepted event02dc200e... binds the reviewed target. Own run has one formal review/request, zero corrections, diagnoses or reconstructions and no open hold. All historical observations, unknown consumption, eight obligations and old stops remain.
- The last task combines normal archive with operations that can only follow it. Its marker in this closing draft is provisional, not evidence of future publication, retirement, Issue writes or next-goal selection. None is waived or claimed here: parent delivery remains incomplete until actual manager receipts show the exact local source update and absent checkout/branch, exact authorized Issue readbacks reflect only proven feature/completion scope, and fresh remaining requirements select the next action. Those external receipts remain required separately from this checked artifact.
- Local feedback mode remains agent_select_local. Prepare only an ignored reviewed draft about applying the existing private authoring-input prerequisite earlier; originating template revision and attribution stay unknown, with no tracked record or external submission. Parent retains all preparation errors rather than presenting them as validation failures or completed remediation.
- Actual normal completion gate00ff5c... and unchanged complete-plan entrypoint6b7c71... exited0, then archive gated77e92... and unchanged finalize-active-plan9b437b... exited0, producing this checked path. No alternate archival, body rewrite, requirement deletion or validation waiver was used. These receipts establish normal archival, not the separately pending manager/Issue effects.
- Reviewed local feedback b98f28c6... passed check497288... and ignored draft8d963d.... `decision: record` is only the tool recommendation: no `record` operation, tracked improvement file or external submission occurred. Exact source refusal7bf9d5..., permission-only recoveryd4e708... and same-reservation preparatione6dfb4... remain retained; the native raw receipt8c9576a6... is separate from those preparation failures.
