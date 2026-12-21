# cache snapshot の1ファイル上限と実行可能ファイルの宣言

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#205](https://github.com/rectaris/temp_project/pull/205)
- 完了日: 2026-12-21
- 結果: 完了
- 記録の種別: 通常
- implementation_tier: 1

## 決めたこと

- OpenCode Go の読み取り測定で、grep 道具が使う ripgrep の実行ファイルを cache snapshot で届けられるよう、仕組み側の2点を変える。
  出典: 切り分け記録（ripgrep が取得できず grep 道具が失敗すること）と、相談役の Codex の推奨（大きさは上限の引き上げ、実行権限は環境定義への宣言）へのユーザーの承認（2026-12-21）。
- 大きさ: cache snapshot に限って、1ファイル上限を合計上限と同じ 8MiB へ上げる。
  fixture の 1MiB、合計 8MiB、64件の上限は変えない。
- 実行権限: 環境定義の cache_snapshot に executable_paths として実行を許可するパスを列挙する。
  この一覧は環境定義の digest に束縛され、凍結した記録と実行記録に残り、verify と compare で照合される。
  置くときのモードは、宣言されたファイルが 0o700、その他は 0o600。
- write_scope: `scripts/project_workflow/agent_eval_definitions.py`、`scripts/project_workflow/agent_eval_execution.py`、`scripts/project_workflow/opencode_go_backend.py`、`scripts/project_workflow/worker_backends.py`、生成側の同じ2ファイル、`tests/opencode_go_helpers.py`、`tests/test-agent-eval.py`、`evals/README.md`、この完了記録。
- acceptance: warm_snapshot の構成と ripgrep を含む snapshot で試し実行を行い、照合を通して読み取りが最後まで完了する。

## 変更の概要

- cache snapshot の1ファイル上限を、合計上限と同じ 8MiB にそろえた（MAX_CACHE_SNAPSHOT_FILE_BYTES）。
  fixture 側の上限は変えていない。
- 環境定義の cache_snapshot に executable_paths を足した。
  宣言は manifest の中身（パスとバイト列）とは別に、環境定義の digest で束縛する。
  manifest の digest は従来どおりパスとバイト列だけを束縛する。
- 置く処理は、宣言されたファイルだけを実行権限あり（0o700）で置き、それ以外は従来どおり 0o600 で置く。
  元になるファイル側と生成側の両方をそろえた。
- バックエンドの API は従来の組（パスとバイト列）も受け付け、入口で3つ組（実行可否を含む）へそろえる。
- 実行記録へ executable_paths を残し、verify と compare で凍結した環境と照合する。
- テスト用の偽サーバーのキャッシュ観測は、種ファイル全体の文字列ではなく、長さと SHA-256 の要約値を返す形へ変えた（Codex 指摘 4996477088 への対応）。
- 導入先テストの期待へ modes を足した（Codex 指摘 4996477094 への対応）。
- 追加したテスト3件を shard 割り当て表へ登録した（CI で validate-tests-tools が照合で止まった点への対応）。

## VPS での確認（2026-12-21）

- 環境: Vultr 東京、2 vCPU / 4GB、Ubuntu 24.04、OpenCode 本体 2.0.0（SHA-256 は承認済みの値と一致）、root で実行。
  複製は公式 remote から作り、登録と検査は合格、bwrap の事前確認は通過。
- snapshot: ripgrep 15.1.0（x86_64-unknown-linux-musl）の実行ファイルを evals/cache-snapshots/opencode-rg-15.1.0/opencode/bin/rg へ置いた。
  SHA-256 は ebeaf56f8a25e102e9419933423738b3a2a613a444fd749d695e15eba53f71f2 で、OpenCode が取得するものと一致する。
  snapshot の digest は sha256:c03aaf46416543b42b996a9290200f697cf579193bb9ab9871b056196b5d81cd。
- 構成と実験は複製の中にだけ作った（リポジトリへは登録していない）。
  構成 opencode-go-glm-5.3-warm と、その複製 opencode-go-glm-5.3-warm-rerun、実験 role-axes-measurement-stage0-trials-opencode-warm-vps-dev、課題は read-only-callers、繰り返し2回で合計4回。
  inline 環境は構成ファイル全体の digest を含むため、同じ environment_id を2構成で共有できない。
  そのため複製側の構成には別の environment_id を使った。
- 証明書の件: 評価の実行へ SSL_CERT_FILE として、VPS のシステム CA に Hatch の CA を合わせたファイルを渡した（起動の形の範囲。リポジトリの変更はしていない）。
- 結果: 4回すべてが最後まで完了した（backend_completed、失敗0、時間切れ0）。
  実行記録には cache_snapshot の digest と executable_paths が4回とも残った。
  verify は3回合格、1回不合格。
  不合格の1回（run-001）も実行は完了し、完了の裏付け（completion_proven）は真だったが、回答の形が採点の形と合わず、内容の採点も不合格だった。
  残りの3回は回答の digest がすべて同じで、採点も合格だった。
  compare の推奨は「証拠が足りない」（費用と人の手入れ回数が未観測のため）。
- これは、照合を通して OpenCode Go の読み取りが最後まで完了した最初の確認である。
- 記録は ~/workspace/dev/work/opencode-go-measurement/runs/role-axes-measurement/role-axes-measurement-stage0-trials-opencode-warm-vps-dev-20261221-pr205 へ戻した。
  インスタンスは削除済み（削除後の一覧0件）。
  費用は約30分で 0.03 ドル程度の見込み（0.03 ドル/時、作成 2026-12-21T02:45:45Z、削除 03:16Z 頃）。

## 残ること

- warm_snapshot の構成と実験をリポジトリへ登録する作業は、次の PR で行う（この PR には含めていない）。
