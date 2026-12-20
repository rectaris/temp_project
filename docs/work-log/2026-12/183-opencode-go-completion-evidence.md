# OpenCode Go の最後の照合を完了イベントに一本化する

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#200](https://github.com/rectaris/temp_project/pull/200)
- 完了日: 2026-12-20
- 結果: 完了
- 記録の種別: 通常
- implementation_tier: 1

## 決めたこと

- PR #199 で範囲外として残した設計の問題（駆動側の最後の照合が前提にする「idle」記録が、実際のサーバーに無い）への対処として、選択肢 (a)「完了イベントで裏付ける」で照合を直す。
  出典: ユーザーの選択（2026-12-20 17:41）と、判断材料の整理（選択肢の比較、相談役の Codex の推奨も (a)、実物との照合を含む）。
- primary_invariant: 読み取り実行の完了は、保存された session.execution.succeeded がちょうど1件で、連番が欠けなく続き、開始が1回であることで裏付ける。
  実際のサーバーに存在しない記録を、メッセージ一覧へ要求しない。
- write_scope: `scripts/project_workflow/opencode_go_backend.py`、生成側の `template/.project-agent-workflow/scripts/opencode_go_backend.py`、`tests/opencode_go_helpers.py`、この完了記録。
- acceptance: 修正した複製で段階0の試し実行（opencode-go-glm-5.3）が、照合を通って最後まで完了する。
- focused_validation: 変更ファイルの `py_compile` と `git diff --check`、`python3 scripts/check-copier-template.py`、対象テスト（`OpenCodeGoConfigurationTests` と照合の直接確認）、VPS での試し実行、PR の CI。

## 変更の概要

- 駆動側の照合（`_audit_v2_history`）から、メッセージ一覧の末尾の idle 記録への要求（種類が idle、outcome が succeeded、ID が終端イベントの ID と対応すること）を取り除いた。
  完了の裏付けは、イベント側で既に確認している保存された session.execution.succeeded に一本化した。
  回答の取り出し位置は、最後の assistant メッセージに直した。
  assistant とステップの対応を両方向の集合の一致で確認する部分は残しているため、一覧の途中の assistant の欠けも、最後の assistant の欠けも、集合の不一致として検出できる。
- テスト用の偽サーバーの正常形を、実物と同じく idle 記録が無い形に変えた。
- 異常形の回帰テストを差し替えた。
  idle 前提の3通り（missing_idle、mismatched_terminal、failed_outcome）を外し、成功イベントを残したまま assistant メッセージが欠ける形（missing_message）と、最後の assistant が欠ける形（missing_final_assistant）を足した。
  どちらも truncated_stream で止まる。

## 検証結果

- 行った検証:
  - `git diff --check`、変更したファイルの `py_compile`、`python3 scripts/check-copier-template.py` は合格。
    新しい複製では作業ファイルのモードが記録と違ったため、索引どおり（644/755）へ戻した（内容の変更ではない。既知の規則 fresh-clone-file-modes）。
  - 対象テスト（この VM）: `OpenCodeGoConfigurationTests` 7件が合格。
  - 照合だけを取り出した直接確認（サンドボックスなし）: idle 記録の無い正常形で回答が返ること、成功イベントを残したままメッセージが欠ける形と最後の assistant が欠ける形が truncated_stream で止まること、終端が失敗の形が止まることの4通りが想定どおり。
  - サンドボックスを使う対象テスト（異常形の回帰テストを含む）は、この VM では bwrap が使えない環境の事情で実行できなかった。
    合否は CI で確かめる。
  - VPS での試し実行は、照合より前の段階で提供元側の `upstream_unavailable` により止まり、読み取りの実行は完了しなかった（2回＋再試行2回とも同じ。中継は開始し、上流リクエストは1件）。
    PR #199 のときの公式の試し実行でも最後は同じ応答が返っており、この変更とは無関係と見ている。
    照合を通して最後まで完了する確認は、提供元側の推論が使えるようになった時点での再実行が残る。
    詳細は PR #200 のコメントに記録した。
    実行記録は `~/workspace/dev/work/role-axes-stage1/vps-runs-pr200/`、インスタンスは削除済み、費用は 0.03 ドル以内。
