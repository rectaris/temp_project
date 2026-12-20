# OpenCode Go 駆動側の API 呼び出しを実際のサーバーの形に合わせる

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#199](https://github.com/rectaris/temp_project/pull/199)
- 完了日: 2026-12-20
- 結果: 完了
- 記録の種別: 通常
- implementation_tier: 1

## 決めたこと

- OpenCode Go の読み取りの再実行（選択肢 (a)）で特定した原因への対処として、駆動側の API 呼び出しを実際の OpenCode 2.0.0 の API に合わせる修正を行う。
  出典: ユーザーの承認（2026-12-20 15:51、修正 PR を進める）と、切り分けの記録（Issue #183 のコメント https://github.com/rectaris/temp_project/issues/183#issuecomment-7882155206）。
- primary_invariant: 駆動側が使うネイティブ API の呼び出しは、導入済みの OpenCode 2.0.0 のサーバーが実際に提供する経路と形に一致する。
  テスト用の偽サーバーは実際の形に一致し、偽サーバーだけで合格する状態を作らない。
- write_scope: `scripts/project_workflow/opencode_go_backend.py`、生成側の `template/.project-agent-workflow/scripts/opencode_go_backend.py`、`tests/opencode_go_helpers.py`、この完了記録。
- acceptance: 修正した複製で段階0の試し実行（opencode-go-glm-5.3）が、前の失敗地点（最初の API 呼び出し）を越えて進む。
- focused_validation: 変更ファイルの `py_compile` と `git diff --check`、`python3 scripts/check-copier-template.py`、対象テスト（`OpenCodeGoConfigurationTests` と読み取り解決・入力・証拠のテスト）、VPS での試し実行、PR の CI。

## 変更の概要

- 駆動側が使う呼び出し6件を、実際のサーバーの OpenAPI の定義と実物の応答で照合した。
  食い違いは2点だけだった。
  - 最初の確認: `GET /api/info`（実際のサーバーに無い）から `GET /api/health` へ変え、`healthy` が真であることとバージョンの一致を確認する形にした。
  - セッションの待機: `/api/experimental/session/{id}/wait`（実際のサーバーに無い）から `/api/session/{id}/wait` へ変えた。
  - 残りの4件（`GET /api/event`、`POST /api/session`、`POST /api/session/{id}/prompt`、`GET /api/session/{id}/message`）は、経路、要求と応答の形、ページ送りの扱いまで実物と一致していた。
- `tests/opencode_go_helpers.py` の偽サーバーを実際の形の経路に合わせた。
  回帰テストを足した。
  偽サーバーの経路の形を固定するテストと、駆動側が必要とする経路が無いサーバーでは実行が `error_event` の1回の拒否で止まることのテスト（2通り）。

## 検証結果

- 行った検証:
  - 実際の OpenCode 2.0.0 のサーバーを直接起動し、OpenAPI の定義（`/openapi.json`）と実物の応答（セッション作成、プロンプト投入、待機、メッセージ一覧、イベントの流れ）で照合した。
  - `git diff --check`、変更したファイルの `py_compile`、`python3 scripts/check-copier-template.py` は合格。
    新しい複製では作業ファイルのモードが記録と違うために一度止まったが、記録どおりのモードへ戻すと合格した。内容の変更ではない。
  - 対象テスト（この VM）: `OpenCodeGoConfigurationTests` 7件と、読み取り解決・入力・証拠のテスト19件が合格。
  - サンドボックスを使う対象テストは、この VM では bwrap が使えない環境の事情（`bwrap: Can't mount proc on /newroot/proc: Operation not permitted`）で実行できなかった。
    変更前の複製でも同じテストが同じ形で失敗することを確認済みで、この変更が原因ではない。
    合否は CI と VPS での実物確認で確かめる。
  - VPS での実物確認の結果は、PR #199 のコメントに記録する。
