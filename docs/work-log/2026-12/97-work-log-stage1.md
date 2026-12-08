# work-log 移行 段階1: Issue テンプレートと完了記録の置き場所の導入

- Issue: [#97](https://github.com/rectaris/temp_project/issues/97)
- プルリクエスト: [#95](https://github.com/rectaris/temp_project/pull/95)（段階1の実施）、[#98](https://github.com/rectaris/temp_project/pull/98)（この記録の追加）
- 完了日: 2026-12-08
- 結果: 完了

この記録は、段階2（Issue と完了記録を現行の plan 要求と並行して試す期間）の試行1件目として、段階1の作業へ後付けで作ったものです。
段階1の実施時点では移行で使う Issue 自体が無かったため、Issue #97 も後付けで作成しました。

## 決めたこと

- 移行案の判断点A〜Dを、推奨どおりで進める（2026-12-08、ユーザーの承認）。
  A: 完了記録は Issue 単位で1件にする。作業のまとまりと記録のまとまりを一致させ、後から追いやすくするため。
  B: 小さい作業で Issue を省く線引きは、従来の Tier 0 と同じにする。既に使っている物差しであり、新しい線引きを作ると判断がぶれるため。
  C: active plan 10件は、574 を除き Issue 化して凍結する。進行中の 574 の手続きを壊さないため。
  D: 段階2の試行を挟んでから正式化（段階3）する。テンプレートの項目の過不足は、実際に使わないと分からないため。
- SPEC_WORK_LOG.md の「番号付き plan を置き換える」という効力は、即時発効ではなく、段階3で AGENTS.md と SPEC_PLAN_WORKFLOW.md を書き換えた時点で発効する将来のものとする（PR #95 のレビューでの P1 指摘への対応）。
  理由は、未変更の現行文書の plan 要求と矛盾する記述のままでは、どちらの進め方が優先するかを読んだ人が判断できないため。段階2では、Issue と完了記録を現行要求と並行して試す。

## 変更の概要

- Issue テンプレート `.github/ISSUE_TEMPLATE/work.md` を追加し、同じ内容を `template/.github/ISSUE_TEMPLATE/work.md` へそろえた。
- Copier の所有インベントリへ Issue テンプレートを登録し、所有インベントリの digest を持つ検証スクリプト2件と、インベントリ生成側の必須ファイル一覧を更新した。
- 完了記録の置き場所として `docs/work-log/index.md` と `docs/work-log/TEMPLATE.md` を追加した。
- 進め方の文書 `docs/agent/SPEC_WORK_LOG.md` を追加し、`docs/agent/spec-index.yaml` へ経路を登録した。
- CHANGELOG.md の未リリース欄へ追記した。あわせて、PR #96 のマージで生じた CHANGELOG.md の競合を、両方の項目を残して解消した。

## 検証結果

- 行った検証（コマンド）:
  - ローカル（PR #95 の作業クローン）: `python3 scripts/check-copier-template.py`、`python3 scripts/check-yaml.py .`、`python3 scripts/check-text-hygiene.py --root .`、`uv run --locked bash scripts/lint-project-workflow.sh --static-only`
  - GitHub: PR #95 の CI（最終の先頭コミット `cc50e543` の実行）
- 結果:
  - ローカルの対象チェックと静的チェックは合格した。静的チェックの最後にあるローカル Git フック有効化の確認だけが、実行環境の `core.hooksPath` が `/dev/null` に固定されている影響で止まったが、リポジトリの内容とは無関係で、CI では設計上スキップされることを確認した。
  - PR #95 の CI は全ジョブ合格した。レビューは、P1 指摘1件へ対応した後に再レビューが行われ、指摘なしで完了し、ボットの 👍 が最終の先頭コミットへ付いた。
- CI: https://github.com/rectaris/temp_project/actions/runs/48022440170
- 行っていない検証と、その理由: ローカルの全体 lint（テスト込み）は1回実行し、`tests/test-hooks.py` で今回の変更と無関係の領域のエラー2件が出た。切り分けは PR #95 の CI（全ジョブ合格）に委ねた。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: Issue 作成画面に「作業」テンプレートが増える。生成先プロジェクトへ Issue テンプレートが Copier の所有物として配られる。`docs/work-log/` と SPEC_WORK_LOG.md は root の開発記録用で、製品の動作には影響しない。
- 戻す方法: PR #95 のマージコミット `7504f9b5` を revert する。あわせて、この記録と Issue #97 は履歴として残し、戻した理由を Issue #97 へコメントする。

## 残件

- 段階2の残りの試行（次の作業を新しい形で回すこと）。フォローアップの Issue は未作成で、試行する作業が決まった時点で作る。
- 段階3（AGENTS.md と SPEC_PLAN_WORKFLOW.md の書き換えと、PR 本文の確認の CI 化）。段階2の試行結果を見てから進める。
- active plan の Issue 化（判断点C）。574 は受け入れ手続きが終わるまで対象外。
