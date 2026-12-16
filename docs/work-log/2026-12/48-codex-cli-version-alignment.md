# Codex 構成の CLI 版記録を実物へそろえる（Issue #48、構成記録の整合段階）

- Issue: [#48](https://github.com/rectaris/temp_project/issues/48)
- プルリクエスト: [#157](https://github.com/rectaris/temp_project/pull/157)
- 完了日: 2026-12-16
- 結果: 完了（この段階の範囲）
- 記録の種別: 通常

## 決めたこと

- 構成を付け替えない方針を緩和し、「モデルと effort が同じ間は、CLI の版だけの変化では構成を別にしない。モデルや effort が変わるときは別 ID の構成にする」とした（所有者決定、2026-12-16）。
  理由は、Codex CLI は毎日自動更新されるため版で構成を分けるとずれが再発すること、古い版へ戻す測定は現在の環境の比較という Issue #48 の目的に合わないこと、CLI の版は構成の同一性より実行時点の環境記録であることである。
- この方針により、`codex-current` と `codex-current-replica` の版記録は両方そろえて更新する。
  片方だけの更新は、2構成の dimensions が等しいことを確かめる対象テストが失敗するため行わない（前段階で実証済み）。

## 変更の概要

- `evals/configurations/codex-current.json` と `evals/configurations/codex-current-replica.json` の `runtime.cli_version` を、実物 Codex CLI の実測値 `codex-cli 0.178.0` へそろえた（従来は両方とも `codex-cli 0.157.1`）。
- `evals/README.md` の該当箇所を新方針へ書き換えた。
  版だけの変化では両構成をそろえて更新し、モデルや effort の変更時は別 ID の構成にする、と読める形にした。
  過去の計画文書（計画560など）は履歴のため書き換えていない。
- OpenCode 側の構成は変更していない。
  実測 `opencode v2.0.0` と記録 `2.0.0` が一致しているためである。

## 検証結果

- 行った検証（コマンド）:
  - `git diff --check`
  - `python3 -m unittest tests.test-agent-eval.ResolveTest.test_protocol_is_accepted_by_the_comparison_parser`（前段階で片方だけの変更時に失敗した対象テスト）
  - `python3 -m unittest tests.test-agent-eval.ResolveTest`（24件）
  - `python3 scripts/agent-eval.py resolve evals/experiments/opencode-go-read-only-dev.json`
  - `python3 scripts/agent-eval.py resolve evals/experiments/codex-reviewer-trace-dev.json`
  - 変更後の検索による確認（`configuration_digest` の固定値が無いこと、対象範囲に `0.157.1` の残りが無いこと）
- 結果: 上記のローカル検証は全て合格した。
- CI: フルスイートはプルリクエストの CI に委任している。
- 行っていない検証と、その理由: ローカルでのフルスイート実行と、実験の実実行は行っていない。
  対象を絞った検証をローカルで行い全体は CI で確認する進め方のためであり、実験の実実行は Issue #48 の次の段階の範囲である。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 評価の構成記録と、その説明文書のみ。
  実行コードへの影響はない。
  構成の digest は宣言内容から算出されるため、この変更で `codex-current` 系構成の digest は変わる。
- 戻す方法: マージ前であれば、このプルリクエストを閉じることで取り下げられる。
  マージ後に問題が見つかった場合は、修正のプルリクエストで版記録を戻す。

## 残件

- Issue #48 の第1回測定（段階2）は未実施。
  runner の proxy 対応など、残る前提の解消後に行う。
