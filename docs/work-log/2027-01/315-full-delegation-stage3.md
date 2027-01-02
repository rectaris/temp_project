# 定義の組み替え 段階3: 旧制度の状態の確定

- Issue: [#315](https://github.com/rectaris/temp_project/issues/315)
- PR: [#316](https://github.com/rectaris/temp_project/pull/316)
- 完了日: 2027-01-02
- 記録の種別: 通常

## 決めたこと

- 段階3（旧制度の状態の確定）について、設計文書9章の3点を、実物の再確認の結果をもって確定する。
  - 始まっている schema 8 と schema 9 の実行は無いため、旧来の規則に従って完了させる対象も、明示して終結させる対象も無い。
  - 使われていない試行の承認は無いため、失効させる対象は無い。
  消費済みの承認の履歴は保存する。
  - まだ行っていない試行について、行ったことにあたる記録は作らない。
- テスト用の材料の管理記録にある閉じられていない予約 `trial-approval-1` は、実際のプロジェクトの承認ではないため、段階0の確定どおり、失効の対象に含めない。
- コードの動きは変えない。
この記録だけを追加する。

## 再確認の範囲と結果

段階0の確定文書（4章）で 2026-12-31 に確認した範囲を、段階3の開始前に再確認した（2027-01-02）。
確認した範囲は次のとおりである。

- 管理記録のフォルダ `/home/hatch/.project-agent-workflow-control/v1/` のうち、リポジトリ `rectaris/temp_project`（repository_id `1262934678`）に対応する記録と、その履歴の単位。
- 状態の置き場所 `/root/.local/state/project-agent-workflow/`（current-executions、parent-worktrees、session-groups）。
- 作業フォルダ内の実行の状態ファイル。
- リポジトリの `main` の計画の一覧（docs/plan/plan.md）と、試行の受け入れ記録（docs/agent/delegated-write-trials/）。

結果は次のとおりである。

- 管理記録では、現在の試行（current_trial）は無く、実行（executions）と予約（reservations）はどちらも空である。
始まっている schema 8 と schema 9 の実行は無い。
- 計画の一覧は「No active development items.」であり、番号つき計画（schema 8）の始まっている実行は無い。
- 状態の置き場所では、current-executions にロックファイルだけがあり、実行の状態ファイルは無い。
parent-worktrees と session-groups にファイルは無い。
- 作業フォルダで見つかる実行の状態ファイルは、試行 Issue #225 のもの（stage5-trial/trial.state）だけである。
- 唯一の試行の実行 `trial-issue225-run1`（schema 9、出来事5件）は、管理記録の履歴の中で閉じられた状態（closed が true）で残っている。
承認 `trial-approval-issue225` の予約も閉じられた状態で残っており、承認は消費済みで、消費は戻っていない。
- リポジトリの試行の受け入れ記録は #225 の1件だけである。
発行された試行承認は `trial-approval-issue225` の1件だけであり、使われていない試行承認は無い。
恒常の委任の受け入れ記録は無い（置き場所のフォルダ自体が無い）。
- 管理記録のフォルダ全体では、リポジトリ名が `necessity/fixture` と `fixture/trial-repo` のテスト用の材料の記録が多数ある。
その一部に閉じられていない予約 `trial-approval-1` が残っているが、状態の置き場所は `/tmp` 配下であり、実際のプロジェクトの承認ではない。

## 変更の概要

- 完了記録（このファイル）だけを追加した。
コード、テスト、文書の他の場所は変更していない。
配布側の固定対象ファイル（Issue #288 で固定した10ファイル）には触れていない。

## 確認の結果

- check-copier-template.py が合格した。
- git diff --check が合格した。
- scripts/lint-project-workflow.sh を、この作業ツリーの .venv を有効化して実行した。
静的な検査の部分は合格した。
テストファイルの部分は、test-agent-eval.py の時点でスクリプトが止まったため、残りをファイルごとに実行して確認した。
  - test-agent-eval.py（255件）は、不合格105件とエラー23件とスキップ2件だった。
  原因はすべて、この VM では bwrap が新しいルートへ proc をマウントできないことであり、段階2の PR-S2-1 から PR-S2-3 で記録した実行環境だけの問題と同じである（件数も一致する）。
  この変更は記録だけであり、関係するテストは含まない。
  - test-text-hygiene.py（33件）は1件が不合格だった。
  core.autocrlf を設定した一時リポジトリでチェックアウトが行末を変換することを確かめるテストであり、この環境の Git のラッパーが一時リポジトリの設定を取り除くため変換が起きなかった。
  実行環境だけの問題であり、段階2で記録したものと同じである。
  - test-verify-copier-update.py（96件）は1件が不合格だった。
  外部の clean filter を止めるテストであり、filter の設定が Git のラッパーに取り除かれるためである。
  実行環境だけの問題であり、段階2で記録したものと同じである。
  - それ以外のテストファイル（test-hooks.py、test-human-report.py、test-agent-model-profiles.py、test-copier-migration.py、test-copier-adoption.py、test-referent-contract.py、test-harness-comparison.py（生成形を含む）、test-harness-profiles.py、test-template-feedback.py、test-template-feedback-collection.py、test-development-direction.py、test-release-weight.py、test-stale-record-retirement.py、test-template-feedback-pipeline.py（REQUIRE_COPIER=1））は合格した。
  - tests/smoke.sh の --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - 集約テスト（tests/test-validation-tools.py）は、この VM では実行していない。
  全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- tests/smoke.sh の全体実行は、parent authority の材料の時点で止まった。
配置の確認が、この環境のファイルシステム（overlay）では「relevant attachment is stacked or shadowed」と判定するためであり、段階2の PR-S2-1 と PR-S2-3 で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 6895f0fa である（この記録への確認結果の追記より前の状態）。
- PR の CI は、先頭 6895f0fa で全件完了し、不合格は無かった（validate-tests 系は、記録だけの変更としてスキップされた）。
CI の実行: https://github.com/rectaris/temp_project/actions/runs/53244828023
