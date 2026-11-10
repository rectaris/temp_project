# Reject failed context producers in existing smoke lifecycle checks

status: checked
primary_invariant: Existing smoke must require successful context production and all original field assertions; POSIX behavior, full validation authority, generated product and external-effect boundaries remain unchanged.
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
  - {"evidence":"Accepted dev74c4375 smoke385-387 pipes the9-line context selector into quiet grep. Owned4-case actual runs show producer37 with valid fields but all3 exact consumers0; normal/missing/no-output controls distinguish behavior. Source identities unchanged; proof sha256:1cb22c11a62f657c10eb2f50fedacc8c4b2133a0c2acc71e9b839236126ea0dd. Original BrokenPipe cause remains unknown.","kind":"existing_mechanism"}
  - {"evidence":"Use one small existing-style shell assertion in tests/smoke.sh: acquire complete context once, explicitly propagate nonzero producer status, then use the same three regexes with full-input grep. Call it from normal lifecycle smoke and one failure-after-valid-output regression in the same existing script; no module, installed code, new test file or registration is needed.","kind":"mechanical_transformation"}
  - {"evidence":"The existing tests/smoke.sh exercises actual generated context and lifecycle consumers; it already contains named assertion/fail-closed fixture functions. Keep that entrypoint as focused and both original scripts/lint-project-workflow.sh and tests/smoke.sh as mandatory, with normal exact-target native review and publication. Original BrokenPipe cause and general efficiency remain unknown.","kind":"existing_mechanism"}
completion_conditions:
  - The existing smoke context assertion acquires context once and propagates nonzero producer status even after valid expected output; the permanent failure-after-output regression calls that actual assertion and refuses a false success.
  - All three existing field regexes and normal generated lifecycle checks remain effective under POSIX shell, while buffered output is fully consumed without quiet-grep early closure; the complete original smoke entrypoint passes.
completion_witness_map:
  - {"condition_sha256":"sha256:c14acce47f03228cd73717d523b1bd9034cb0c157d11c8a71bf6c7cbb085a1cd","witness":"tests/smoke.sh"}
  - {"condition_sha256":"sha256:a1be7ce46bad6978520d8d044f064730a08d612a3fe70a2316968c5ff801d8d9","witness":"tests/smoke.sh"}
write_scope:
  - tests/smoke.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
  - docs/plan/checked/2026/11/01-15/555-separate-parsed-execution-report-assembly.md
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
  - tests/smoke.sh
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Require the existing POSIX smoke context check to read once, preserve every field assertion and reject producer failure even after valid output. Verify a real failure-after-output regression, normal/missing/large-output behavior, unchanged lint/smoke and exact-target independent review; accept/publish/retire locally without claiming the original BrokenPipe cause or general savings.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:e66557ea344a041541a852cb2dfc59d3d1a7029e5e5a1415d82c2648ed563d68","stage":"focused","witness":"tests/smoke.sh"}
checked_summary_ja: smokeのcontext出力を一度だけ取得し、正しい出力があっても出力元の失敗を見逃さない。

## Decisions

- Tier1, ordinary risk/ambiguity, one indivisible acceptance item and exactly tests/smoke.sh plus CHANGELOG.md. Correct an existing required producer-success guarantee without changing validation authority, declared full commands, security, external effects or accepted source requirements; no restructuring or parallel group.
- Keep one small existing-style assertion in the root smoke script. Acquire the actual context selector output once, return its nonzero status explicitly even when the assertion is used in a conditional, then preserve each of the three current regex checks. Consume the buffered context with non-quiet grep and no stderr suppression, pipefail, new shell dependency or unrelated pipeline changes.
- Use the same assertion for actual generated lifecycle context and one permanent owned valid-output/exit37 producer-failure regression in this existing script. Test failure propagation, not copied source text, wiring, mock echoes or a new test-only production option. Complement with owned normal, missing-field, no-output and large-output behavior/invocation observations.
- Root tests/smoke.sh has no installed product counterpart. Keep template/runtime modules, inventories, Copier update implementation, policy and every other test unchanged. Add only a bounded changelog entry after actual changed-path smoke; do not invent forbidden imports, a framework or general efficiency claims.
- The original555 smoke exited0/fallback and emitted a BrokenPipe traceback. Preserve that raw observation and unknown exact cause; the new owned counterexample establishes status masking only. Do not replay that original full smoke or any stopped native operation, relabel exit0 as a failed ledger event, or repair555 retrospectively.
- Maintained current-work restores accepted555 and select_next_authorized_requirement. Use fresh serial parent-direct admission under unchanged adopted necessity-1 and the same canonical reviewer registry. Preserve all original425/542/521/478 holds, candidates, source bytes, findings, counters and unknowns; this lifecycle-context test fix neither resends nor substitutes their refused operations.
- Main owns authoring, edits, evidence, normal receipt admission, validation acceptance, product/lifecycle commits, archive and local managed publication. Use only the original configured subscription context for fresh native route/review; no writable helper, account/provider/configuration/credential/payment/permission change or controller adoption.
- Prepare authoring and implementation as separate exact managed task identities with owner-id omp-issue-development-20261107. Stage only the unchanged rendered plan/index input pair before authoring full validation so fixture Git inputs are complete; reserve the plan under the existing shared lock and implement only its published active bytes.
- After exact reviewed/validated product acceptance, complete/archive normally, commit lifecycle metadata and managed-publish to bound local dev with own checkout/branch retirement. Report success after publication/retirement and fresh-gated supported Issue reflection. No push, PR, release, deployment, full-Issue closure without evidence or new GUI tabs.

## Tasks

- [x] Implement only the existing smoke context consumer assertion with one acquisition, explicit producer failure propagation and the same field regexes; reuse it in normal lifecycle smoke and one meaningful same-script failure-after-valid-output regression.
- [x] Exercise actual owned normal, failed-after-output, missing/no-output and large-output cases with original source preservation and observed invocation counts; after actual smoke update only the scoped changelog.
- [x] Run parent preflight, fresh exact-target native independent clearing review and every unchanged declared focused/authoritative command with real captures; preserve any actual failure under its existing diagnosis gates.
- [x] Commit only the exact reviewed and validated product and record normal parent acceptance plus genuine evidence for the subsequent parent-owned completion, archival, publication and Issue reflection.

## Validation Notes

- 製品は`193996b49077036936679d1205a36de1746cbf9d`。
  変更は`tests/smoke.sh`と`CHANGELOG.md`の2ファイルだけで、元の3行のpipelineを同じassertionへの1呼出しへ置き換えた。
  assertionはstdout全体を一度だけ取得し、出力元の非0を明示的に返してから元の3正規表現を検査する。
  通常の生成lifecycleと、正しい出力の後に37で終わる恒久回帰確認が同じassertionを使う。
- 所有fixtureの実行8ケースで、正常と1MiBの出力は0、必要な各fieldの欠落と空の正常出力は1、正しい出力後の失敗は37、出力なしの失敗は2となった。
  条件式から呼び出した場合も終了値を保持し、各ケースの実際の出力元起動は1回だった。
  根拠は`sha256:b04f9d3e4ac013f19b572fc3f4fc95e2476c63f1adbff19e9193d4abda96e625`。
  元の失敗する消費方式の反例は保持し、555の元smokeや停止したnative操作は再送していない。
- 変更した実smoke入口を実行して終了0を確認してから、変更履歴を追加した。
  既存のearly診断3コマンドも終了0で、選択器の未確認2pathと元の正式検証を残した。
  これらを正式なfocused・authoritativeのreceiptへ流用していない。
- 正確な最終差分の新規read-only native独立レビューは`none`で、親が既存collectの返す正式コマンドから受領した。
  元のELF・account・provider経路を使い、継承turnは0、sessionは`sha256:c7c4ccbae77b35a9ab08ecc418d78acfe4899ffbaa0ea147e6a63c01dd76a523`。
  rawとnormalizedの全4 assistant message、実行された読取りコマンドとmanifestを確認した。
  指定profileはSol/high/read-onlyであり、named-profile実行とprovider側の確定modelは`not_observed`を保持する。

| Stage | 元の宣言コマンド | 終了値 | 実プロセス時間（秒） |
| --- | --- | --- | --- |
| focused | `tests/smoke.sh` | 0 | 141.377 |
| authoritative | `scripts/lint-project-workflow.sh` | 0 | 2185.120 |
| authoritative | `tests/smoke.sh` | 0 | 141.700 |

- 全検証は当該taskの`uv run --locked`で実行した。
  lintにはhooks299件、validation-tools772件、Copier verifier85件の成功が含まれる。
  focusedのcaptureは`sha256:e0afacf11eec9da889f0431d05bfdd8a46119aef3279fce70b5aecfdbba19b9d`で、元のmandatory両コマンドの出力も保存し、正規の履歴へ登録した。
  smokeはfallbackで、venv等の警告は保持し、無警告の実行とは扱わない。
- 最終targetは`sha256:40a3349d778be2871bba63bb4fd17ab6fbec6e4d1457d7b6adee2a579452e38f`で、全検証後もplan・仕様・boundary・scopeとともに同じだった。
  親は上の製品commitを通常の`implementation_accepted`へ登録した。
  正規event8は`sha256:3cd04ba274b869999de16ca4cf4c329bd3fa5a4760532e57097ea1818c763e9d`。
  製品受入れと、後続の完了・保管・管理されたローカル公開・退役・Issue反映は別操作として扱う。
- 元555のBrokenPipeの正確な原因、一般的な効率・人の時間・費用・保守効果は未確認のまま保持する。
  template製品、他の試験、宣言済み検証、controller採用、既存停止、権限と外部作用は変更していない。
  push、PR、release、追加のGUI tabは行っていない。
- 最初の完了gateの呼出しは、親が`check`に非対応の`--implementation-mode`を渡したため、argparse段階で終了2となった。
  原出力`sha256:99bbf08077dcf99b20671285ee846c4022dc69839ba76c991f63a7ce07dde5f8`を保持し、実際の`check --help`で対応する引数を確認した。
  製品やauthoritative検証の失敗には読み替えず、code・台帳・保証を変更して非対応flagを通していない。
