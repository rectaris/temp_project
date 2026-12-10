# v1.6.0 リリース

- Issue: [#128](https://github.com/rectaris/temp_project/issues/128)
- プルリクエスト: [#129](https://github.com/rectaris/temp_project/pull/129)（リリース準備）、[#130](https://github.com/rectaris/temp_project/pull/130)（配布先ベースライン記録の修正）、[#132](https://github.com/rectaris/temp_project/pull/132)（この記録の追加）
- 完了日: 2026-12-10
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 版は v1.6.0（マイナー）とした。
  理由は、v1.5.0 以降の変更が、生成プロジェクトへ手作業の移行を強制しない後方互換な追加（作業記録の移行の正式化、配布先の段階AからC、CI 短縮の段階1と2、Issue #91、#103、#117、#121 の修正など）だからである。
- タグ付け対象は、当初の候補ではなく PR #130 のマージコミット `06efafc2` とした。
  理由は、配布先ベースラインの記録が実態（main 基準）と食い違っていることが検証の途中で分かり、その修正（PR #130）を main へ入れてからでないと、ベースライン確認をタグ付け対象に対して行えなかったためである。
- lint の最後にある複製側のフック設定の確認が未設定で止まる点は、公開を止める理由にしなかった。
  理由は、実質的な検証項目は全て Vultr の検証用ホストで合格しており、その確認は CI では対象外になる、複製ごとの設定の確認だからである。
- gakumasu-timeline の `SECRET_PATTERNS` 未定義の修正（gakumasu-timeline PR #17）は、無関係な CI の失敗2件がある状態でマージした。
  理由は、2件とも変更内容とは無関係であることを実物で確かめたためである。
  後始末は、gakumasu-timeline の Issue #19（Playwright のインストールで CI が失敗し続ける件）と Issue #20（CodeQL の警告3件の切り分け）として残した。

## 変更の概要

- PR #129: CHANGELOG.md の「未リリース」を「2026-12-10 v1.6.0」として確定し、新しい空の「未リリース」を上に置いた。README.md の安定版の案内3か所を v1.5.0 から v1.6.0 へ更新した。
- PR #130: `docs/downstream-baselines.yaml` の基準記録を実態へ直した（基準の参照を dev から main へ3件、テンプレートのコミット記録を main の実測値へ3件）。
- 注釈付きタグ `v1.6.0` を `06efafc2` へ付け、GitHub Release を公開した。

## 検証結果

- 行った検証（コマンド）:
  - 候補 `1110b86b`（この VM）: `python3 scripts/check-copier-template.py`、`git diff --check`、`python3 tests/test-hooks.py`（300件）、ピン留め版 actionlint、最小互換テスト（Python 3.11）、Copier の生成と v1.5.0 から候補への更新の実地確認（`.rej` は0件）
  - 候補 `1110b86b`（Vultr の検証用ホスト）: `tests/smoke.sh`、`tests/copier-update.sh`、`scripts/lint-project-workflow.sh` の中身のテスト一式
  - 配布先ベースライン確認: `scripts/verify-downstream-baselines.py --source-ref 06efafc2`（対象はタグ付け対象そのもの）
  - タグの CI: GitHub Actions の実行結果の確認
- 結果:
  - この VM で合格した項目は上記のとおりである。
    この VM では、bubblewrap が `/proc` をマウントできないため lint の中身の一部（agent-eval）が実行できず、smoke と copier-update も権限まわりのフィクスチャの拒否で止まった。
    この3件は Vultr の検証用ホストで回し直し、smoke と copier-update は合格し、lint は中身のテストが全て合格した（最後のフック設定の確認だけが、複製側の設定不足で終了コード1になった）。
  - 配布先ベースラインは、対象の3件（curiretas-gakumas-portal、gakumasu-timeline、supportcard-status）全てが確認済みになった。
    gakumasu-timeline は、当初は未定義の名前（`SECRET_PATTERNS`）の指摘で拒否されたが、先行する不整合の修正（gakumasu-timeline PR #17 のマージ）後に確認済みになった。
  - タグ `v1.6.0` の CI は全25ジョブが合格し、その後に GitHub Release を公開した。
    Issue #128 は完了として閉じた。
- CI: https://github.com/rectaris/temp_project/actions/runs/48520931823 （タグ v1.6.0、全25ジョブ合格）
- 行っていない検証と、その理由: 配布先プロジェクト自身の検証コマンドは、ベースライン確認の対象に含まれていない。
  そちらは、配布先への取り込みの試行（段階5以降）で確かめる。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 配布先が次に Copier の更新を取り込むときの基準が v1.6.0 になる。
  この記録の追加自体は、文書だけの変更で影響はない。
- 戻す方法: 公開したタグは動かさない。
  問題が見つかった場合は、修正版のリリースで対応する。
  この記録のプルリクエストは、マージ前であれば閉じることで取り下げられる。

## 残件

- 段階5以降: 配布先への取り込みの試行。
  最初は curiretas-gakumas-portal で行い、その配布先の移行 Issue の残りも進める。
- 作業記録の移行の段階4の点検は、2027-01-09 に予定している。
- 配布先側の後始末: gakumasu-timeline の Issue #19 と Issue #20（上記の「決めたこと」を参照）。
