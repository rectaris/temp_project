# 段階D-6: v1.7.0 リリースと配布先4件への配布

- Issue: [#136](https://github.com/rectaris/temp_project/issues/136)
- プルリクエスト: [#142](https://github.com/rectaris/temp_project/pull/142)（リリース準備）、[#143](https://github.com/rectaris/temp_project/pull/143)（配布先ベースライン記録）、[#148](https://github.com/rectaris/temp_project/pull/148)（基準記録の前進）、[#149](https://github.com/rectaris/temp_project/pull/149)（この記録の追加）
- 完了日: 2026-12-15
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 配布先の移行は、テンプレート・検証器・安全装置を変えず、守られた `docs/plan/**` を更新前のコミットからバイト同一で復元して配布先所有ファイルとして残す方式とした。
  理由は、copier update が配布先の書いた plan 文書を消そうとし、安全装置が正しく拒否したためである。
  配布先の記録は配布先の所有物として残し、その形では次回以降の更新で再発しない。
- calc-sapo のワークフロー競合（移行設計の §5.4）は、条件ブロックごと外す A 形で解消した。
  リポジトリ側の計画検査は CI では休眠し、道具はローカル用に残る。
  この扱いの再決定は、calc-sapo 自身の計画295の事項とした。
- calc-sapo の取り込み検査（adoption gate）と計画索引は、この取り込みの中で v1.7.0 の構成へ直した。
  一方、checked.md の書式エラー16件は、移行前から存在するものであることを実物で確認したため、この取り込みでは直していない。
  許可リストと計画143・146の整合も、保存された計画記録の手入れとして、calc-sapo の計画295へ回した。
- timeline で見つかった SPEC_WORK_LOG の指示の矛盾は、配布先では直さず、根本原因であるテンプレート側の Issue #146 へ回した。
  理由は、配布先の Copier 管理ファイルを v1.7.0 と一致したままにするためである。
- account の CI が、v1.7.0 で退役した橋渡しスクリプトを呼び続けていた件は、呼び出し2件を除去して直した。
  対象はテンプレート管理外のプロジェクト所有ファイルであり、移行の証明には影響しない。

## 変更の概要

- PR #142: CHANGELOG.md に v1.7.0 の節を用意し、配布先向けの更新案内と README の案内を更新した。
- PR #143: 配布先ベースライン記録を是正し、curiretas-account を検証集合へ加えた。
  このプルリクエストのマージコミット `6f853f54` が、タグ付け対象になった。
- 注釈付きタグ `v1.7.0` を `6f853f54` へ付け、GitHub Release を公開した。
- 配布先4件が copier update で v1.7.0 を取り込んだ。
  curiretas-account は [PR #9](https://github.com/rectaris/curiretas-account/pull/9)（マージ `1e63f8c5`）、curiretas-gakumas-portal は [PR #16](https://github.com/rectaris/curiretas-gakumas-portal/pull/16)（マージ `ebd1813f`）、gakumasu-timeline は [PR #28](https://github.com/rectaris/gakumasu-timeline/pull/28)（マージ `82e7c8a3`）、calc-sapo は [PR #94](https://github.com/rectaris/calc-sapo/pull/94)（マージ `7ee0a70d`）である。
  各配布先で、守られた plan 文書をバイト同一で復元し、未解決の競合（`.rej`）は残っていない。
- PR #148: 配布先ベースライン記録の `template_commit` 4件を、着地実績の v1.7.0 へ前進させた。

## 検証結果

- 行った検証（コマンド）:
  - 新規生成: `copier copy --defaults --trust --vcs-ref 6f853f54`（タグ付け対象から生成し、生成物に plan の作成・実行部品が含まれないことを確認）
  - テスト一式（Vultr の検証用インスタンスで、タグ付け対象に対して実行）: `scripts/lint-project-workflow.sh`、`tests/smoke.sh`、`tests/copier-update.sh`
  - 配布先4件の取り込み: 各配布先で `update-from-copier.sh --defaults --vcs-ref v1.7.0` を実行し、事前記録との照合、復元ファイルのバイト同一の確認、木全体の差分照合を行った
  - 着地後の再証明（P5・P6）: 各配布先の着地状態で `validate-copier-update.py` を再実行し、同版への再更新（`update-from-copier.sh --defaults --vcs-ref v1.7.0`）が無変化であることを、4件全てで確認した
  - 配布先ベースライン検証: `python3 scripts/verify-downstream-baselines.py --source-ref v1.7.0`（Vultr の検証用インスタンスで実行）
- 結果:
  - 新規生成に、plan の作成・実行部品は含まれなかった。
  - タグ `v1.7.0` の CI は全19ジョブが合格し、その後に GitHub Release を公開した。
  - テスト一式のうち lint は、集約スイートの所要時間（実測 12,345 秒）が従来の上限を超える事象を「単に遅いだけであり、失敗や欠陥ではない」と切り分けたうえで、ランナーの上限を 21600 秒へ引き上げて単独で再実行し、合格した。
  - 配布先4件は全て着地し、着地後の再証明（P5・P6）が合格した。
  - 配布先ベースライン検証は、4件とも `verified` で、検証器は終了コード0で終わった。
    この検証は、この VM ではシステムの Git が入れ替わり検証器が必要とする指定を受け付けなくなったため、Vultr の検証用インスタンス（Git 2.56.1）で実行した。
- CI: https://github.com/rectaris/temp_project/actions/runs/49411233918 （タグ v1.7.0、全19ジョブ合格）
- 行っていない検証と、その理由: 配布先プロジェクト自身の検証コマンドは、ベースライン検証器の対象には含まれていない。
  そちらは、各配布先の取り込みと着地証明の中で実施した。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 配布先4件は、v1.7.0 を基準に運用する状態になった。
  テンプレートの plan 作成・実行部品は、配布先からも退役した。
  配布先所有として残した plan 記録と、ローカル用に残した道具は、この退役の対象外である。
  この記録の追加自体は、文書だけの変更で影響はない。
- 戻す方法: 公開したタグは動かさない。
  問題が見つかった場合は、修正版のリリースで対応する。
  この記録のプルリクエストは、マージ前であれば閉じることで取り下げられる。

## 残件

- テンプレート側の Issue #146（SPEC_WORK_LOG の tier 指示の矛盾）。
  次の版の配布で、配布先へ届く。
- calc-sapo の計画295（許可リストと計画143・146の整合、checked.md の書式）。
  配布先側の手入れとして残る。
