# Separate initial-copy and update repository validation

status: checked
primary_invariant: An ordinary Copier update can never skip Git and committed-ownership validation as an initial copy; only an explicit initial-copy operation may accept observed Git absence, with no fabricated historical-intent proof and all existing non-destructive checks retained.
task_types:
  - template_workflow
  - security
  - planning_docs
  - read_only_delegation
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Retained469 early command: alignment0, update1/innerGit128. Prior actual root/flat probes show /var/tmp absence0, mount-backed /tmp1, and empty corrupt.git false acceptance0. Genuine native diagnosis confirms classifier defect. No unchanged before-probe rerun; exact old shell caller remains untraced.","kind":"reproduced_defect"}
  - {"evidence":"Canonical146d0f4 has two independent absence exemptions; before-update is already strict. Native Sol A01a158b8-f964-7281-943c-1fe7ef72e7de found no High/Medium issue in explicit copy/update context and single classification. A separate prohibited nested B route was interrupted/rejected, not a second accepted review.","kind":"existing_mechanism"}
  - {"evidence":"Parent traced four nonGit calls in copier-update.sh348/353/361/368. Existing library/installed consumers initialize and commit Git first. Normal after migrations/wrappers/verifier use default. Checker3240/3277 enforces validator parity and protected legacy default suffix. Only initial-copy calls change.","kind":"existing_mechanism"}
  - {"evidence":"Existing migration tests provide real private Git/ownership/profile cases. Shell parser has no initial_copy-specific token matcher. Alignment and original early --all provide delivery/update witnesses. Both guides exist; no new registry, CLI path, account or backend is required.","kind":"existing_mechanism"}
completion_conditions:
  - Default CLI/library validation and before-update require the actual exact-root Git worktree and refuse missing, malformed, bare/non-worktree, enclosing or unknown repository inspection rather than granting an initial-copy exemption. Initial-copy and before-update flags are mutually exclusive.
  - Only explicit copy accepts complete known C-locale absence with128/empty stdout and no reserved.git entry at the canonical destination/ancestors. Markers or uncertainty refuse; plain/mounted-temp copies work without global discovery changes, arbitrary product-name bans or erased-history proof.
  - One repository classification governs each validation flow. Once Git is established, committed ownership must be read and later disappearance/error refuses, never a second absence skip. Existing clean-start, unmerged/conflict/rejection/deletion, project-owned/profile and external-policy behavior remains enforced; no atomic-filesystem guarantee is asserted.
  - The real unchanged alignment checker accepts identical root/flat validator bytes, existing source/generated registrations and ownership digest, and the protected byte-identical legacy default-call suffix. These named predicates alone are credited to this witness.
  - The full existing parser regression suite passes on its supplied synthetic shell-contract bytes, retaining its tested grammar, guardian and preservation predicates. It neither reads nor executes the current update producer; no actual caller cutover or update acceptance is inferred.
  - The retained early all-change operation runs the actual producer successfully. All four copy calls use one fixed explicit-mode path whose positives prove valid copy-policy reachability and negatives vary policy data on that same path. Fresh/update consumers preserve product/config/policy/history without installed repairs; old failure and untraced site remain.
completion_witness_map:
  - {"condition_sha256":"sha256:6537e8408418ec87392bd4842a7c7daf1c5f35e4300ac61f807310a06fba596f","witness":"python3 tests/test-copier-migration.py"}
  - {"condition_sha256":"sha256:c234bcc82c50bb3fd1352dfe4f05299dd320b8b2283f95c88523c2cd76a82768","witness":"python3 tests/test-copier-migration.py"}
  - {"condition_sha256":"sha256:24a8b12b7cc128802121fb076abe08fdc1dff440c9adcae12c4846bae818831a","witness":"python3 tests/test-copier-migration.py"}
  - {"condition_sha256":"sha256:61724416805f9a83817f97a1be02bcb2cada322661c4ffc0f166551d523b60f7","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:ece93cea5b36c3f4691fa4bae34838749f82f110a73380bd699d01fcfe7484ba","witness":"python3 tests/test-copier-fixture-validator.py"}
  - {"condition_sha256":"sha256:fa1b6e9614b2d05d9d9598f3ee07369e31bb6b2ad6bd0d2dd5da7069b7d04404","witness":"python3 scripts/validate-changes.py --early --all --json"}
write_scope:
  - scripts/validate-copier-update.py
  - template/.project-agent-workflow/scripts/validate-copier-update.py
  - tests/test-copier-migration.py
  - tests/copier-update.sh
  - references/template-development.md
  - template/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md
  - docs/agent/audits/2026-10-19-process-boundaries.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/plan/checked/2026/10/16-31/471-isolate-authority-and-question-history-git-readers.md
  - docs/plan/checked/2026/10/16-31/472-bundle-offline-feature-fixture-runtime.md
  - docs/plan/checked/2026/10/16-31/473-enforce-native-authority-delivery-alignment.md
  - scripts/check-copier-template.py
  - scripts/validate-changes.py
  - copier.yml
  - tests/validation_tools/process_runtime.py
  - tests/test-copier-fixture-validator.py
  - .codex/skills/verify-copier-update/scripts/verify-copier-update.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-copier-migration.py
  - python3 scripts/check-copier-template.py
  - python3 tests/test-copier-fixture-validator.py
  - python3 scripts/validate-changes.py --early --all --json
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 通常の更新はGit必須にし、初回コピーだけ明示flagで区別する。既知のmount境界のコピーを受理し、壊れた.git、予期しないGit失敗、既存repoへのコピー指定を拒否する。一度Gitを確認した後の消失でownership検証を省略しない。
  - 新規生成と通常の使い捨て更新で現在のconsumerと製品・設定・policy・計画履歴の保持を確認し、修正後に元のearly全変更診断と実Copier更新childの成功を観測する。過去の正確なshell位置を推測で確定せず、正式lint/smokeも省略しない。
  - 既存alignment checkerが強制するroot/template validatorの同一bytes、必要な登録、ownership digestと保護されたlegacy suffixの条件を満たす。この機械検証へ案内の意味、外部台帳、未知の消費や採用pinの保持まで帰属させない。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:eb4e3cfaa135ee901aef3a43ccb2e0427893ae5d160c237f444451e291cbcb8c","stage":"focused","witness":"python3 tests/test-copier-migration.py"}
  - {"acceptance_sha256":"sha256:9a5a4b9e122e3dad379039f681337e2fbb4cdf43247e29c73b6c2a8b087bcb2f","stage":"focused","witness":"python3 scripts/validate-changes.py --early --all --json"}
  - {"acceptance_sha256":"sha256:14301e96351d375b10cf2294d67c28e1bab284952b66e77c85ac1498e4a0864a","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
checked_summary_ja: Copierの初回コピーと更新の検証を分ける。

## Decisions

- Parent-direct Tier2 implementation under the owner-approved pinned-control caller-maintenance procedure715-738; source146d0f4. Preserve original accepted467 pointer/ledger/journal/registry, all failures/findings/observed and unknown consumption and pin60761972217e4aa8686213d2fa00bef02d474fe6. No replacement ledger, synthetic receipt, successor, budget reset or operational adoption.
- Make default validation require an exact-root Git worktree; preserve before-update strict clean-root behavior. Add explicit mutually exclusive initial-copy mode for known fresh-copy validation. This is a deliberate documented default contract change with complete known caller cutover, not a compatibility alias or claim that every old implicit noGit call remains valid.
- Use one discovery classification per validate flow. Default update never exempts absence; once Git is established, require committed ownership without another absence exemption. A later query failure refuses. Preserve existing ownership/profile, unmerged/conflict/rejection/deletion and external-policy semantics; no atomic snapshot promise.
- Only explicit copy may accept exact128/empty stdout/complete recognized C-locale absence with no-follow reserved.git inspection at canonical destination and all canonical ancestors. Any marker type or uncertain inspection refuses, including across mounts.
- This detects explicit.git markers and recognized repositories only, not every bare layout beyond ambient Git discovery or erased historical intent. Do not ban arbitrary HEAD/objects/refs product names or change global discovery settings.
- Migrate the four known nonGit shell calls; keep ordinary Git-library/installed consumers, after migrations, update wrappers, verifier and protected v1.4.1 resume suffix unchanged. Root guide and generated adoption specification intentionally occupy different existing paths and carry the same tool-contract meaning. Existing registrations/alignment suffice.
- Before any v1.4.5 before/after step read the whole normative guardian rule in references/orchestration.md154; preserve live capability/socket/commit/attempt binding and all recovery/replay refusals. Execute actual update only in declared private fixtures, never another project.
- Obtain exact-final genuine native independent source clearance and run actual root/flat normal/refusal CLI fixtures. Then all declared focused witnesses and unchanged own-task uv-locked lint/smoke are mandatory. The original early --all operation is the real stopped-update recheck after correction; do not run a duplicate standalone all-scenario update just to add another green marker.
- Early success is not authoritative success.
- Git executable/env/capture, remaining worktree/writer callers, startup/import/hooks/distribution, all producers, optional services and final pinned closure remain required N/U. This scoped classifier/context unit does not complete them or clear the observed smoke BrokenPipe.
- Keep observed helper refusals/retries and prohibited nested design route; accept only independently verified usable source evidence, not blanket conformance/provider-resolved identity/OS proof. No retries of stopped helper operations or model/backend substitution.
- After actual acceptance commit only scoped product, use unchanged supported completion/archive and managed local publication, and observe task/branch absence. No push, PR/Issue/remote merge/payment/login/account/permission/home configuration/other-project/pin change.
- Use one local fixed-mode initial-copy validation function for all four shell sites. Its real positive calls prove the copy context reaches valid policy; negative calls use the identical mode/destination with only policy data changed. Do not pin diagnostic wording or let default missing-Git failure stand in for the intended policy rejection.
- Credit each focused witness only with its enforced predicates. Full parser tests cover supplied synthetic bytes, not current producer execution; the actual early update witnesses caller cutover. Guide semantics and original record/unknown/pin preservation remain mandatory parent source-review and before/after evidence obligations, not alignment-checker claims.

## Tasks

- [x] Implement one strict-update/explicit-copy classification in both validators and remove late absence skip. Migrate all four initial-copy shell sites through one fixed-mode local path shared by real positive/negative policy checks; leave ordinary update and protected suffix bytes intact.
- [x] Add real consumer-visible root/flat mode/topology/error/ownership-transition regressions in the existing migration domain. Preserve all actual ownership/profile safety tests; remove only the incidental module-data equality echo rather than repin it. Exercise declared private CLI fixtures without actual credentials or before-probe replay.
- [x] Update existing root/generated guides, audit and changelog with exact contract and retained obligations. Independently review guide meaning and parent protected-artifact preservation evidence; do not credit alignment with them. Obtain exact-final native clearance, then every focused and unchanged own-task authoritative check.
- [x] Accept and commit the exact independently cleared scoped product with actual witness records. Preserve required subsequent ordinary completion, archival, local managed publication and observed task/branch retirement as separate lifecycle obligations, without preclaiming future effects.

## Validation Notes

### Authoring checkpoint retained below

- Authoring continues from canonical146d0f4 after accepted471 productdf8df54/archive146d0f4, accepted4721a08f2b/archive3471b26 and4737a8777e/archive8b79b58. Their task worktrees/branches are removed; original471 autostash/raw preimages and all evidence are retained, not reset.
- The five-path filesystem-intent heuristic proposal was never admitted or implemented. Its arbitrary damaged-bare premise was rejected before numbering. Current accepted method distinguishes concrete copy/update purpose and removes inconsistent sequential absence; no owner requirement or source acceptance item was deleted.
- Revised native design root01a158b8-5655-70c3-aad6-87b0d89f3a43 provided usable A01a158b8-f964-7281-943c-1fe7ef72e7de gpt-5.6-sol/high/read-only/never with no High/Medium findings. B spawned prohibited fork-all nested reviewer01a158ba-467d-74d2-be0e-e31940548ea6; root actually interrupted nested and B, final status interrupted.
- Retain actual extra model activity; reject both route conclusions and any two-compliant-reviewer claim. No replacement or fallback; parent inspected known callers directly.
- Original early failure is diagnostic, not authoritative validation: alignment0 then update1/innerGit128. Root/flat bounded probes establish classifier failure but not old shell attribution. New actual early recheck remains pending legitimate implementation and clearance; no failure waiver or unchanged rerun.
- Original outer transcript/hook sources remain unavailable; native originals and bounded CLI/capture evidence are retained locally. Decision audit and exact source/provenance are in the direct authoring task artifact tree, then the implementation task notes. Source reviews report configured runtime models, not provider-resolved weights or OS conformance.
- Parent read the whole normative v1.4.5 guardian rule directly at references/orchestration.md153-154 before admitting any actual update witness; future stage callers must follow it, not this summary. No guardian capability, attempt record or execution history was modified.
- Final authoring source assessment of patch6a7b1164 found two Medium witness-attribution defects, no High. Parent verified parser disclaimer and alignment predicates; same474 revision retains8paths/6conditions/3AC and all owner obligations while binding actual producer to real early execution. Previous draft validation is not final revised-byte acceptance.

### Actual parent-owned implementation acceptance

- Published admission43d92b319b0b433943770572813c1594c3d7e795 preceded implementation in its own managed474checkout, owner boundary-parent-native-20261020. Parent-direct maintenance follows715-738; no new execution ledger, controller, synthetic receipt, historical reset or operational adoption.
- Accepted product b70fed245b4c45a244015bec88b4e3add2ebe440 changes exactly the8declared product paths. Final reviewed/validated staged patch sha256:1b9c765a4bafcd4fd4899271c8a63053cf8f5483beccb665d8d8e8e78403a078 matched before the normal product commit. All6completion conditions and3acceptance mappings remain unchanged.
- Actual root/flat CLI smoke covered both /var/tmp device66311 and mounted /tmp device38: strict noGit1, explicit copy0, corrupt reserved marker1, committed update0 and copy-against-repository1. Separate real Git metadata-disappearance fixtures returned acceptance with old source and rejected with candidate.18private cases completed; temporary scripts/trees removed.
- uv run --locked python3 tests/test-copier-migration.py:51cases OK. Covers explicit/exclusive modes, worktree/bare/enclosing layouts, marker directory/broken link/FIFO, canonical ancestors, uncertain inspection, complete versus malformed raw frames, clean start, valid path whitespace and later metadata loss. Two constant-equality echoes removed; actual profile behavior remains.
- uv run --locked python3 scripts/check-copier-template.py passed actual validator parity, existing registrations/ownership digest and protected legacy suffix predicates. No unchanged wrapper or ordinary after-migration call was edited. Root/generated guide meaning was independently reviewed, not attributed to this checker.
- uv run --locked python3 tests/test-copier-fixture-validator.py:563cases OK. Its supplied synthetic shell-contract scope does not establish current producer execution.
- uv run --locked python3 scripts/validate-changes.py --early --all --json completed after legitimate correction and source clearance. All8selected commands returned0, including alignment and actual tests/copier-update.sh --require-copier in199.767seconds, followed by validation-tools and syntax/diff/Ruff checks. Actual current producer/fresh/disposable-update/preservation assertions reached the successful end without installed repair.
- The original469early failure and exact old shell position unknown remain. No unchanged all-scenario replay or duplicate standalone update was used. Captured early_diagnostics_only, still_required formal commands and6uncovered paths remain; later formal evidence is separate.
- Full code/source v2 review root01a15925-03c3-7be2-9725-1f02d70c6b1e used actual native change_reviewer children01a15925-6bf9-75b1-bdca-a4cbb1cd029b and01a15925-b95a-7ea0-8615-017389a24081. No High/Medium; main inspected original fork-none/no-override spawns, runtime settings, source requests/results and terminal reports.
- Final v3 review root01a15942-bee9-7c11-a393-f5c4be147e06 used actual native children01a15943-3621-7993-be81-59d8e5f06885 and01a15943-933a-7dc0-a9a9-425f7afcea6d. No High/Medium. Only audit/changelog factual blocks changed from v2; main compared the other6diffblocks byte-for-byte and bound the exact full v3 target.
- Both review pairs actually report gpt-5.6-sol/high/read-only/never with fork_turns none. Complete same-file paging recovered truncated displays; no actual refused read or nested agent occurred in inspected review logs. Source opinions, configured runtime and observed requests do not prove provider weights or OS enforcement. Prior prohibited/refused research routes remain rejected and retained, never a clearance substitute.
- Own-task uv run --locked scripts/lint-project-workflow.sh and uv run --locked tests/smoke.sh both completed successfully,604validation-tool cases OK and final smoke success. Actual bg_24 wall1161.39seconds, raw sha256:4fb66220795676c3cc6715c24988678536ac98f5c0ec27d1a2d233d046af6e93. Private generated-fixture environment warnings are retained.
- One real generated lint-plan-docs.py747 BrokenPipe remained despite shell0. It is an unresolved producer obligation, not a repaired failure, suppressed exception or reason to claim the wider audit complete.
- Original467accepted sourcea3a3ec1, pointer/ledger/journal/registry/history and unknown consumption are retained. Actual policy bytes sha256:30a95d0316b48593110b43da281bf0cad824ed54a4bd0156f966b6f6b1ed9302, pin60761972217e4aa8686213d2fa00bef02d474fe6 and unknown_historical_consumption true match the retained policy. No policy/permission/home/account or adoption change was made to force a gate.
- Actual captures, native requests/original provenance, scope bindings, parent acceptance and preservation observations are local under .agent-artifacts/copier-context-474/, subsequently managed-retired evidence. Main outer raw transcript/hook sources remain unavailable; delivered tool observations are labeled as observations, not fabricated raw logs or receipts.
- Normal complete/finalize, lifecycle review, archive commit, local managed publish and observed worktree/temporary-branch retirement remain mandatory next effects, not preclaimed here. Git transport/writers, other children, startup/hooks/distribution, all producers, optional CLI configuration and pinned closure remain required whole-audit work.
