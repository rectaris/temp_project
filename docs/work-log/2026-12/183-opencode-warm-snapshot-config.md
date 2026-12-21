# OpenCode Go の warm_snapshot 構成と実験の登録

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#206](https://github.com/rectaris/temp_project/pull/206)
- 完了日: 2026-12-21
- 結果: 完了
- 記録の種別: 通常
- implementation_tier: 1

## 決めたこと

- PR #205 で入った仕組み（cache snapshot の1ファイル上限 8MiB と executable_paths）を使い、warm_snapshot の構成と実験をリポジトリへ登録する。
  出典: ユーザーが 2026-12-21 に「warm_snapshot の構成と実験の PR を進める」と承認した。
- 登録する snapshot は、PR #205 の VPS 確認で実際に使ったものと同じにする（ripgrep 15.1.0 の実行ファイル1件）。
- write_scope: `evals/cache-snapshots/opencode-rg-15.1.0/opencode/bin/rg`、`evals/configurations/opencode-go-glm-5.3-warm.json`、新しい実験3件（`evals/experiments/role-axes-measurement-stage0-trials-opencode-warm-dev.json`、`evals/experiments/role-axes-measurement-combination-opencode-warm-callers-dev.json`、`evals/experiments/role-axes-measurement-combination-opencode-warm-guarantees-dev.json`）、この完了記録。
- acceptance: 登録した構成と実験そのもので VPS の試し実行を行い、照合を通して読み取りが最後まで完了する。

## 変更の概要

- キャッシュ初期状態を登録した。
  ripgrep 15.1.0（x86_64-unknown-linux-musl）の実行ファイルを `evals/cache-snapshots/opencode-rg-15.1.0/opencode/bin/rg` へ置いた。
  実行ファイルの SHA-256 は ebeaf56f8a25e102e9419933423738b3a2a613a444fd749d695e15eba53f71f2 で、取得元のリリースと PR #205 の確認で承認された値の両方と一致する。
  snapshot の digest は sha256:c03aaf46416543b42b996a9290200f697cf579193bb9ab9871b056196b5d81cd で、PR #205 の確認で記録された値と一致する。
- 新しい構成 opencode-go-glm-5.3-warm を追加した。
  cold の構成との違いは環境だけ（cache_policy が warm_snapshot で、上記の snapshot を指し、executable_paths に opencode/bin/rg を宣言する）。
  既存の cold の構成は変更していない。
- 新しい実験を3件追加した。
  段階0の試し実行（cold と warm の2構成、課題 read-only-callers、繰り返し2回）と、読み取り（探索）の比較2件（基準 codex-terra-medium、候補 warm 構成、課題は callers と guarantees、繰り返し3回）。
  既存の実験定義は変更していない。
- evals はリポジトリ側だけの置き場所で、生成側へは含まれない（evals/README.md の記載どおり）。
  check-copier-template は合格した。

## VPS での確認（2026-12-21）

- 環境: Vultr 東京、2 vCPU / 4GB、Ubuntu 24.04、bubblewrap 0.9.0、OpenCode 本体 2.0.0（SHA-256 は承認済みの値と一致）、root で実行。
  複製は公式 remote から作り、このプルリクエストの先頭 a25d6c77 を置いた。bwrap の事前確認は通過。
  インスタンス muse-warm-config-20261221（ID 208f934e-e0e5-4102-9c0e-9a8884ba7f78、IP 139.180.202.204、作成 2026-12-21T04:11:02Z）。
- 証明書の件: 評価の実行へ SSL_CERT_FILE として、VPS のシステム CA に Hatch の CA を合わせたファイルを渡した（起動の形の範囲。リポジトリの変更はしていない）。
  これはこの VM の出口用プロキシを通る環境に固有の実行条件であり、リポジトリの構成には入れていない。
  なお、最初の試し実行4回は、この合わせたファイルへ誤った証明書が混ざっていたため upstream_unavailable で失敗した。
  証明書の指紋（SHA-256 の要約値）を実物で照合して原因を特定し、正しい CA でファイルを作り直してから再実行した。
  誤った証明書が混ざった4回分の記録は、環境の用意の誤りとして残さない。
- 実行した実験: 登録した試し実行そのもの（role-axes-measurement-stage0-trials-opencode-warm-dev、合計4回）。
- 結果: warm 構成の2回はどちらも最後まで完了した（backend_completed）。
  実行記録には cache_snapshot の digest と executable_paths が残り、登録した snapshot が使われたことが分かる。
  cold 構成の2回はどちらも tool_error で失敗した（キャッシュが空で ripgrep が無く、grep 道具が失敗する既知の形）。
- verify は4回とも不合格だった。
  warm の2回は、完了の裏付け（completion_proven）が真で、守るべき条件の違反は無かったが、回答の形が採点の形と合わず、内容の採点が不合格だった（回答の digest は2回とも同じ）。
  回答の形の不一致は、段階0や PR #205 の確認でも見られた既知の形である。
  cold の2回は実行自体が失敗しているため不合格である。
- compare は実行できた。
  cold と warm の比較は、環境だけが違う単一の軸の比較として分類された。
  推奨は出ていない（費用と人の手入れ回数が未観測のため）。
- 記録は ~/workspace/dev/work/opencode-go-measurement/runs/role-axes-measurement/role-axes-measurement-stage0-trials-opencode-warm-dev へ戻した（4回分の記録と比較の結果が読み取れることを確認）。
  インスタンスは削除済み（削除後の一覧0件）。
  費用は約15分（作成 04:11Z、削除 04:26Z 頃）で、0.03 ドル未満の見込み。

## 残ること

- 読み取り（探索）の比較2件の実行は、このプルリクエストには含めていない。
  登録した実験で実行できる状態になった。
- 回答の形が採点の形と合わない問題は、測定の設計の問題として Issue #183 側で扱う。
