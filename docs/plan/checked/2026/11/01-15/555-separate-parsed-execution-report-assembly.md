# Separate parsed execution-report assembly from CLI ownership

status: checked
primary_invariant: Only execution-row assembly ownership changes; original parsing, I/O, CLI metadata/refusals/privacy/bounds, delivered behavior and advisory authority stay unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Accepted dev eb077ad9989d032d377ca046b53050d1f4293c08 Root/shared traces each0 call Main _execution_run_report4 times, code_names get/update/append only; whole JSON equals508f294331732f2a9e7f69889eab4778d2679cf0333af5381792f885f42c7424 and original8 full identities stay unchanged. Numberless choice evidence c737ac21d00f753669728ad984bc93d564eb6263855c4755faabd7036294a000.","kind":"existing_mechanism"}
  - {"evidence":"Main1560-1614 contains the existing pure assembly body; its only visible repository call is Main1667. Existing execution_journal_observations already consumes the same parsed projections and is imported before this call. Keep Main error/validator/constants ownership; no callbacks, new import, module, parser, reader or schema are needed.","kind":"mechanical_transformation"}
  - {"evidence":"Existing source inventory358/361, generated639/642 and update inventory98/99 declare both shared files; update loop143-184 admits/copies/stages them. Root wrapper forwards unchanged argv. Existing hook behavior suite, paired-template checker and actual fresh/all-update CLI cases provide unchanged validation routes; runtime completeness is not inferred.","kind":"existing_mechanism"}
completion_conditions:
  - All existing legacy/schema8 default and opt-in JSON/text metadata, byte correspondence, unknown/null/empty handling, refusals, partial-journal behavior and privacy/bounds/declared-only authority remain unchanged after the assembly move.
  - Fresh and all supported Copier-updated consumers execute the unchanged summary behavior and preserve project-owned product, policy, configuration, plan history and validation using the existing registered source files.
  - Existing template required-file, logging-contract and update-source checks pass for the same registered shared modules and logging documents; the cutover introduces no new module, source registration or CLI entrypoint.
completion_witness_map:
  - {"condition_sha256":"sha256:6f51e26d1ab6e729de564468ae9932e1aab3592133618c3548b3c980f7da8a7d","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:5a7e9039eef4d6102f37177a00556321e050b6b92291cff97d5e581bb5573002","witness":"tests/copier-update.sh --require-copier"}
  - {"condition_sha256":"sha256:b2bbe3f03af6d38be4839c1677ece94bd161c14c68e79882365a4a71c3f30e74","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - template/.project-agent-workflow/scripts/execution_journal_observations.py
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/545-separate-shared-observation-input-responsibilities.md
  - docs/plan/checked/2026/11/01-15/554-observe-declared-command-references.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_REFERENT_FIRST.md
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Move only parsed execution-row assembly into existing journal observations without aliases; retain Main validation/I/O and default/opt-in output, refusals, privacy and authority. Verify root/shared/fresh/update behavior, code owners, source preservation and paired docs; pass exact-target independent review and all checks, then normally publish/retire locally without whole-Issue or benefit claims.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:ff4e177436f1bc34215ed1da4fb7d4a6711c47f24f100caf6b0d2ae671bba937","stage":"focused","witness":"python3 tests/test-hooks.py"}
checked_summary_ja: 解析済み実行情報から出力行を作る処理だけを移し、既存の読取りと検証を保つ。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance item and five exact product paths. Keep safety, validation authority, external effects and accepted source/input guarantees unchanged; no restructuring, parallel group or review-budget reset.
- Move only the existing _execution_run_report body to build_execution_run in already imported execution_journal_observations.py; migrate the sole known Main call and remove the old definition without aliases. Retain Main schema8/legacy parsing, original SummaryError, validators, constants, role selection, opaque digests and CLI rendering.
- Add no module, import, callback plumbing, reader, parser, schema or controller call. Preserve observation_inputs ownership and every distinct positional leaf-only versus raw/journal anchored acquisition contract; do not standardize their different decoding, bounds, partial-input or exception behavior.
- Keep Root argv forwarding, source/generated inventories, current update overlay and permanent tests unchanged. Verify actual before/after Root/shared JSON/text/status/refusals, original8 identities and runtime code owners; run existing behavior/alignment/full fresh-update suites, not permanent wiring/copy/source assertions.
- After actual smoke, update paired logging responsibilities, module explanation and changelog. The existing journal module also assembles parsed legacy/schema8 execution rows. Template checks establish only their named file/contract/registration predicates, not full paired logging equality; parent and independent exact-diff review check the new prose. Add no dependency prohibition, complete-graph, whole-Issue or maintenance-benefit claim.
- Maintained current-work restores accepted554 and select_next_authorized_requirement. Use fresh serial parent-direct admission under adopted necessity-1 and the same canonical reviewer registry; preserve all original425/542/521/478 holds, sources, findings, counts and unknowns. Never normalize or replay the refused originals.
- Main owns authoring, edits, actual evidence, native independent receipt admission, validation acceptance, commits, archive and local publication. Use the original configured subscription context for a fresh native route/review only; no writable helper, provider/account/configuration/credential/payment/permission change or controller adoption.
- Prepare/publish authoring and implementation as separate exact task identities with owner-id omp-issue-development-20261107 throughout. Implement only the published plan, accept only its exact reviewed product commit and retire its own checkout/branch after normal local dev publication; no push/PR/release/deployment.
- Reflect only accepted bounded Issue16 progress after publication and retirement through fresh original/version/actor/exact-target public gates, then reassess remaining Issues. Preserve original unmet completion criteria and unknown benefit/history; close only an Issue whose actual full conditions are met. Close only owned finished GUI tabs; none are needed for this serial task.

## Tasks

- [x] Move only parsed execution-row assembly into the existing observations module, migrate the known Main caller without compatibility code, and retain all original parser/error/reader/CLI contracts.
- [x] Exercise actual before/after Root/shared normal and refusal cases, JSON/text bytes, source identities and code owners; after smoke update paired ownership guidance, module explanation and changelog without widening the five product paths.
- [x] Run parent preflight and a fresh exact-target native independent clearing review using original context/registry, then every unchanged declared focused and authoritative command with genuine captures; preserve any failure for its existing diagnosis gates.
- [x] Accept and commit only the exact reviewed/validated product; complete/archive normally, commit lifecycle metadata, managed-publish locally with the original owner and retire the own checkout/branch; reflect only supported Issue progress through separate fresh public gates.

## Validation Notes

- 元の55行は、定義名だけを正規化したModule ASTが移動後と一致した。
  digestは`sha256:1b03a263a4109aa777224780e8dfd8d2dafa0ceb3a5e6a386eae350624d7b30b`。
  受入済み別ソースの観測器で2ファイルをデータとして調べ、import記録と空のpotential-runtime-load記録の一致も確認した。
  完全な動的依存や原本の真正性の保証にはしない。
- Root／共有CLIの56ケースで変更前後のstdout・stderr・終了値が一致し、Root／共有間も一致した。
  正常28件、拒否・部分結果28件を区別し、旧形式、既定・任意表示、原本対応、未知・空、重複、同一操作の矛盾、不正JSONとsymlinkを確認した。
  その後の同じ呼出しの改行だけの整形は、最終ソースによる元4状態・4journalの両入口実行でも確認した。
- 最終の両入口は終了0で、元8入力のJSON全体は`sha256:508f294331732f2a9e7f69889eab4778d2679cf0333af5381792f885f42c7424`のままだった。
  各入口で新しい観測側builderが4回呼ばれ、元の状態・projection検査はMainで各4回呼ばれた。
  別cwdのshadow moduleを使わず、同一processの既存module cacheを保つ追加4実行も同じ出力で終了0だった。
  元8入力のbytes・inode・mode等と、凍結した旧548の状態・journalを保持した。
- 実動作確認後に両logging仕様、module説明と変更履歴を更新し、既存journal moduleが解析済み旧形式の行も組み立てる責務を明記した。
  親と独立レビューが新しい記述を確認し、既存template checkerを仕様全文の意味的一致の証明には使っていない。
- 既存の早期検査7件はすべて終了0で、未カバー表示を残した。
  正確な5製品pathの差分`sha256:c42a89e6b0b30c9d5f9723414ae52f246aa172dba3551fdb81fa606da7b3efff`を新しいnative sessionが読取り専用でレビューし、指摘なしだった。
  元のcontextとregistryを使い、継承0のreceipt、9仕様、manifestと最終差分を正規に照合・登録した。
  2件のbackend errorと1件の読取りprocess生成失敗は保存し、失敗した仕様範囲の取得成功も確認した。
- 元のfocused3コマンドは順序を変えずすべて終了0だった。
  hooks全299件、Root・新規生成・対応7更新先の実Copier検証とtemplate静的検査を含む。
  正規captureは`sha256:b78886c283cd5a14f3e94b2ac369e7175298b4c2daacdebf2ea8bcc0febf38da`。
- 元の必須lintは2190.624秒で終了0、hooks299件・validation-tools772件・verifier85件を通過した。
  元のsmokeは138.003秒、`backend=fallback`で終了0だった。
  smoke中の生成先lint-plan-docsのprint-contextでBrokenPipeError表示があり、原出力67–74行を保持した。
  警告のない実行とは扱わず、正確な原因の確定、表示抑制、確認用再実行や対象外の検証修正は行っていない。
  正規captureは`sha256:95d6e3d6f84ce8bd77b884e1e879d579e41583270d6fa1f5b12e150584d2c8d1`。
- 親は同じ5pathだけの製品`424fd18255979a56795c1eb7595fe7b9dc49a2d2`をcommitし、元の外部ledgerで正規に受け入れた。
  この履歴の保管と反映は既存の完了・archive・managed-publish経路と元のowner-idで行い、公開・退役後のIssue反映は別の新しいpublic gateを使う。
  新module、import、alias、reader、parser、loader、controller採用、provider・権限変更、pushやGUI tab追加はない。
  全Issueの完了、保守負担の改善、未知の履歴や元の停止の解除は示さない。
