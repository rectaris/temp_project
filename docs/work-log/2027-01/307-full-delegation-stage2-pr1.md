# 定義の組み替え 段階2 PR-S2-1: 開始の入口の拒否系のテスト追加

- Issue: [#307](https://github.com/rectaris/temp_project/issues/307)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

- 段階2の確認項目のうち、不足1（項目3）と不足2（項目5）への対応として、開始の入口の拒否を確かめるテストを足す。
  コードの動きは変えない。
  確認の結果、拒否されるはずのものが拒否されないことが見つかった場合は、この作業では変更せず、別途判断へ出す扱いである。
- 今回の確認では、拒否されるはずのものが通ってしまう問題は見つからなかった。
  追加したテストはすべて、想定どおり拒否されることを確かめて合格した。

## 変更の概要

- `tests/validation_tools/execution_state_core.py` の StandingDelegatedWriteTest へ、テスト7件と、準備の道具1件を足した。
  - 不足1（項目3）への対応は3件である。
    - 受け入れ記録へ試行承認 ID の項目（trial_approval_id）を足すと、受け入れ記録の確認で拒否されること。
      あわせて、開始の権利は作業の識別子と内容の要約から作られる値であり、試行承認 ID とは一致しないことを確かめた。
    - 試行承認 ID の項目を持つ受け入れ記録では、恒常の委任の開始（standing-init）が拒否され、状態のファイルが作られず、管理記録へ試行承認 ID の予約も開始した実行の記録も残らないこと。
    - 開始の命令へ試行承認 ID の引数を渡すと拒否され、状態のファイルが作られないこと。
      開始の命令には、試行承認 ID を渡す入口そのものが無い。
  - 不足2（項目5）への対応は4件である。
    - 採用コミットが無い（まだ採用されていない）necessity-3 の方針を、恒常の委任の開始へ直接渡すと拒否されること。
    - 採用コミットとして、このリポジトリの履歴に含まれないコミットを持つ方針を渡すと拒否されること。
      受け入れ記録が示す方針の要約が、示された方針と一致している場合でも拒否される。
    - 所有者に残る判断の状態が、決定済みでも未決定でもない値（not_decided）の場合は、開始が拒否されること。
    - 所有者に残る判断に状態の項目自体が無い場合は、開始が拒否されること。
  - 準備の道具 prepare_standing_with_adoption は、既存の prepare_standing の形にそろえたものである。
    方針の採用コミットの値だけを差し替えて、受け入れ記録までを用意する。
- 新しいテスト7件を、シャード割り当て表（tests/validation-tools-assignment.json）へ登録した。
  集約の入口（tests/test-validation-tools.py）は StandingDelegatedWriteTest をすでに取り込んでおり、新しいテストはその取り込みで実行される。
  割り当て表と集約の照合（tests/validation-tools-shard.py の --check-only）が合格した。

## レビュー指摘への対応（2027-01-02）

- 指摘1（完了記録の確認の範囲）への対応として、完了前に求められる確認（scripts/lint-project-workflow.sh と tests/smoke.sh と、検証ツール変更時の集約実行）を、実際に実行して結果を下の「確認の結果」へ書き直した。
- 指摘2（系譜拒否のテスト）への対応として、`test_standing_init_refuses_policy_adoption_commit_not_in_history` を直した。
  - 直す前のテストは、空のツリーを持つ無関係なコミットを採用コミットにしていた。
  その場合、系譜の確認を外しても、管理側の内容の確認で拒否されるため、テストが合格してしまう形だった。
  - 直した後のテストは、管理側コミットと同じツリーを持つ無関係なルートコミットを作る。
  内容の確認は合格し、拒否の理由は系譜の確認だけになる形にした。
  あわせて、拒否の文言（not based on the accepted predecessor）が含まれることを確かめる形にした。

## 確認の結果

- 対象を絞った確認は、すべて合格した。
  - git diff --check が合格した。
  - 変更したテストファイルの文法の確認（py_compile）が合格した。
  - 新しいテスト7件を実行し、すべて合格した（約11秒）。
  - StandingDelegatedWriteTest の全体12件（既存5件と新しい7件）を実行し、すべて合格した（約41秒）。
  - 割り当て表と集約の照合（tests/validation-tools-shard.py の --check-only）が合格した。
- lint（scripts/lint-project-workflow.sh、.venv を有効化して実行）は、静的な検査の部分が合格した。
  テストファイルの部分は、ファイルごとに実行して結果を確認した。
  - test-hooks.py（299件）、test-human-report.py（14件）、test-agent-model-profiles.py（19件）、test-copier-migration.py（32件）、test-copier-adoption.py（13件）、test-referent-contract.py（19件）、test-harness-comparison.py（113件と生成形6件）、test-harness-profiles.py（18件）、test-template-feedback.py、test-template-feedback-collection.py、test-development-direction.py、test-release-weight.py、test-stale-record-retirement.py、test-template-feedback-pipeline.py（REQUIRE_COPIER=1）は合格した。
  - tests/smoke.sh の --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - test-agent-eval.py（255件）は、不合格105件とエラー23件だった。
  原因はすべて、この実行環境では bwrap が新しいルートへ proc をマウントできないこと（Operation not permitted）である。
  変更を取り除いた土台の状態でも、同じテストが同じ理由で不合格になることを確かめた。
  この変更とは無関係な、実行環境だけの問題である。
  - test-text-hygiene.py（33件）は1件が不合格だった。
  不合格は、core.autocrlf を設定した一時リポジトリで、チェックアウトが行末を変換することを確かめるテストである。
  この環境の Git のラッパー（hatch-git）が、一時リポジトリの設定ファイルから Git 自身が書いたもの以外の項目を取り除くため、設定が効かなかった。
  実行環境だけの問題である。
  - test-verify-copier-update.py（96件）は1件が不合格だった。
  不合格は、外部の clean filter を実行せずに止めることを確かめるテストであり、filter の設定が上のラッパーに取り除かれるため、止める対象が見えなかった。
  実行環境だけの問題である。
- 集約テスト（tests/test-validation-tools.py、1089件）は、CI と同じ割り当て表で6つの shard に分け、1つずつ直列に実行した。
  この変更が触れた StandingDelegatedWriteTest の不合格は、すべての shard を通じて0件だった。
  残りの不合格とエラーは、すべて実行環境だけの問題だった。
  - shard-1（61件）: エラー2件。
  変更できない形の Git 参照の能力確認が、制限時間に当たったことによる。
  対象テストを単独で実行すると合格する。
  - shard-2（257件）: 不合格2件、エラー23件、スキップ1件。
  能力確認が制限時間に当たったこと、入力ファイルの所有者や権限の確認が実行ユーザー（root）と合わないこと、ローカルの管理状態が無いこと、OpenCode の実物と bwrap が必要なことが原因である。
  - shard-3（213件）: 不合格10件、エラー51件、スキップ2件。
  OpenCode の実物と bwrap が必要なこと、ローカルの管理状態が無いことが原因である。
  - shard-4（184件）: 不合格22件、エラー23件。
  準備の拒否が root では効かないこと、記録ファイルの device や inode の値がこの環境のファイルシステムと合わないこと、Git のドライバやフィルタの設定がラッパーに取り除かれることが原因である。
  - shard-5（187件）: 不合格2件、エラー11件、スキップ1件。
  OpenCode の実物が必要なこと、入力の所有者や権限の確認、Git のフィルタ設定がラッパーに取り除かれることが原因である。
  - shard-6（187件）: 不合格11件、エラー13件。
  Git の属性ドライバの設定がラッパーに取り除かれること、ローカルの管理状態が無いこと、OpenCode の実物が必要なことが原因である。
- tests/smoke.sh の全体実行は、parent authority の材料の時点で止まった。
  理由は、この環境のファイルシステム（overlay）では、配置の確認が「relevant attachment is stacked or shadowed」と判定することである。
  実行環境だけの問題である。
- PR の CI は、先頭 535ec541 で全18件が合格した。
  この記録と指摘2の修正を含む新しい先頭でも、CI の結果を確認する。

## この変更に含めないこと

- コードの動きの変更は無い。
  対象はテストと割り当て表と、この完了記録だけである。
- 配布側の固定対象ファイル（PR #289 で固定した10ファイル）には触っていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- マージは行わない。
  段階2の次の作業単位（PR-S2-2）は、この PR が main へ入ってから、その先頭を土台に作る。
